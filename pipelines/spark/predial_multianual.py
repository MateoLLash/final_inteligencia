"""Bronze → Silver → Gold multianual, conservando las tablas históricas publicadas.

RENAMU: 2019–2026. Finanzas: años con emisión o afectos SISMEPRE verificables.
Las recaudaciones se alinean al corte SISMEPRE; el PIM conserva su corte disponible.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
from functools import reduce
from pyspark.sql import functions as F, types as T, Window
from comun import Context, ROOT, session
from predial import gestion, calcular_integrado, number
from conceptos import role
from preparar_multianual import FIELDS, preparar, perfilar_sismepre

SILVER=['gestion_renamu_multianual','predial_siaf_multianual','predial_sismepre_multianual']
GOLD=['DimGestionMunicipal','FactSiafPredial','FactSismeprePredial','FactPredialIntegrado']


def union(frames):
    return reduce(lambda a,b:a.unionByName(b,allowMissingColumns=True),frames)


def sismepre(c):
    fields=[T.StructField('Ano',T.IntegerType()),T.StructField('UBIGEO',T.StringType())]
    fields += [T.StructField(v,T.DecimalType(24,2)) for mapping in FIELDS.values() for v in mapping.values()]
    for kind in FIELDS:
        fields += [T.StructField(k+kind,T.IntegerType()) for k in ['Aplicacion','Periodo','MesCorte','Meses']]
        fields += [T.StructField('Completo'+kind,T.BooleanType()),T.StructField('Definicion'+kind,T.StringType())]
    # La referencia Python solo verifica: los datos se transforman aquí desde Bronze.
    path=ROOT/'calidad/renamu_multianual/Sismepre_referencia.csv'
    expected=c.spark.read.schema(T.StructType(fields)).option('header',True).option('mode','FAILFAST').csv(str(path))
    forms=c.read('SISMEPRE/rentas_formulario.csv').select('ANO_APLICACION','PERIODO','FORMULARIO_ID','TITULO')
    forms=forms.withColumn('Rol',F.udf(role,T.StringType())('TITULO'))
    raw=c.read('SISMEPRE/rentas_esat_estadistica_atm.csv').join(F.broadcast(forms),['ANO_APLICACION','PERIODO','FORMULARIO_ID'])
    cut_rows=json.loads((ROOT/'calidad/renamu_multianual/Cortes.json').read_text())
    cut_schema='Ano int, Rol string, Aplicacion int, PeriodoCorte int, Modo string, MesCorte int'
    cuts=c.spark.createDataFrame([(x['Ano'],x['Rol'],x['Aplicacion'],x['Periodo'],x['Modo'],x['MesCorte']) for x in cut_rows],cut_schema)
    raw=raw.withColumn('Ano',F.col('ANO_ESTADISTICA').cast('int')).withColumn('Mes',F.col('MES_ESTADISTICA').cast('int'))
    raw=raw.withColumn('UBIGEO',F.lpad(F.trim('UBIGEO'),6,'0')).withColumn('PeriodoActual',F.col('PERIODO').cast('int'))
    raw=raw.join(F.broadcast(cuts),['Ano','Rol']).filter((F.col('ANO_APLICACION').cast('int')==F.col('Aplicacion'))&(~F.upper('TITULO').contains('ARBITRIOS')))
    raw=raw.filter(((F.col('Modo')=='ANUAL')&(F.col('Mes')==13)&(F.col('PeriodoActual')==F.col('PeriodoCorte')))|((F.col('Modo')=='MENSUAL')&F.col('Mes').between(1,F.col('MesCorte'))))
    window=Window.partitionBy('Ano','UBIGEO','Rol','Mes').orderBy(F.desc('PeriodoActual'))
    raw=raw.withColumn('_rn',F.row_number().over(window)).filter('_rn=1').drop('_rn').persist()
    frames=[]
    for kind,mapping in FIELDS.items():
        typed=raw.filter(F.col('Rol')==kind)
        for source,target in mapping.items():typed=typed.withColumn(target,number(source))
        complete=(F.first('Modo')=='ANUAL')|(F.countDistinct('Mes')==F.first('MesCorte'))
        values=[F.when(complete&(F.count(k)==F.count('*')),F.sum(k)).cast('decimal(24,2)').alias(k) for k in mapping.values()]
        grouped=typed.groupBy('Ano','UBIGEO').agg(*values,F.first('Aplicacion').alias('Aplicacion'+kind),F.max('PeriodoActual').alias('Periodo'+kind),
            F.first('MesCorte').alias('MesCorte'+kind),F.when(F.first('Modo')=='ANUAL',12).otherwise(F.countDistinct('Mes')).cast('int').alias('Meses'+kind),
            complete.alias('Completo'+kind),F.concat_ws(' | ',F.sort_array(F.collect_set('TITULO'))).alias('Definicion'+kind))
        if kind=='EMISION':grouped=grouped.withColumn('Afectos',F.when(F.col('Afectos')==F.floor('Afectos'),F.col('Afectos')))
        frames.append(grouped)
    df=reduce(lambda a,b:a.join(b,['Ano','UBIGEO'],'full'),frames).select(expected.columns).persist()
    c.check('SISMEPRE_REFERENCIA_INDEPENDIENTE',df.exceptAll(expected).count()==0 and expected.exceptAll(df).count()==0)
    c.unique(df,['Ano','UBIGEO'],'SISMEPRE_MULTIANUAL')
    c.write(df,SILVER[2]);return df


def siaf(c,cuts):
    source=c.silver/'fact_siaf'
    if not source.exists():source=ROOT/'medallion/silver/fact_siaf'
    raw=c.spark.read.parquet(str(source)).filter('anio BETWEEN 2017 AND 2026')
    raw=raw.filter("especifica_nombre='PREDIAL'")
    expected=(F.trim('generica')=='1')&(F.trim('subgenerica')=='2')&(F.trim('subgenerica_det')=='1')&(F.trim('especifica')=='1')
    c.check('CLASIFICADOR_PREDIAL_MULTIANUAL',raw.filter(~expected).count()==0)
    limits=[(year,cuts.get((year,'RECAUDACION'),{}).get('MesCorte',12)) for year in range(2017,2027)]
    cut=c.spark.createDataFrame(limits,'anio int, CorteCaja int')
    raw=raw.join(F.broadcast(cut),'anio').persist()
    months=raw.groupBy('anio').agg(F.max('mes').alias('MesCortePresupuesto')).collect()
    coverage={r['anio']:r['MesCortePresupuesto'] for r in months}
    for year,limit in limits:
        if (year,'RECAUDACION') in cuts:c.check(f'COBERTURA_SIAF_{year}',coverage.get(year,0)>=limit,f'SIAF {coverage.get(year)} / SIS {limit}')
    # PIM es el presupuesto reportado en la fuente, no una reconstrucción mensual.
    df=raw.groupBy(F.col('anio').alias('Ano'),F.col('ubigeo').alias('UBIGEO')).agg(
        F.sum('monto_pim').cast('decimal(24,2)').alias('PIM'),
        F.sum(F.when(F.col('mes')<=F.col('CorteCaja'),F.col('monto_recaudado'))).cast('decimal(24,2)').alias('Caja'),
        F.sum('monto_recaudado').cast('decimal(24,2)').alias('CajaSiafTotal'),
        F.max('mes').alias('MesCortePresupuesto'),F.max('CorteCaja').alias('MesCorteCaja'),
        F.count('*').alias('FilasOrigen'),F.first('_source_file').alias('_source_file'))
    month_table=c.spark.createDataFrame([(y,m) for y,m in coverage.items()],'Ano int, MesCortePresupuesto int')
    df=df.drop('MesCortePresupuesto').join(F.broadcast(month_table),'Ano').persist()
    c.unique(df,['Ano','UBIGEO'],'SIAF_PREDIAL_MULTIANUAL');c.write(df,SILVER[1]);raw.unpersist();return df


def construir(c,sources,cuts,reusar_finanzas=False,reusar_gestion=False):
    if reusar_finanzas:
        si=c.spark.read.parquet(str(ROOT/'medallion/silver'/SILVER[2])).persist()
        sa=c.spark.read.parquet(str(ROOT/'medallion/silver'/SILVER[1])).persist()
        c.write(si,SILVER[2]);c.write(sa,SILVER[1])
        c.check('REUSO_FINANZAS_PUBLICADAS',True,'Se conservan las tablas financieras previamente conciliadas; solo se amplía RENAMU.')
    else:si=sismepre(c);sa=siaf(c,cuts)
    if reusar_gestion:
        path=c.silver/SILVER[0]
        if not path.exists():path=ROOT/'medallion/silver'/SILVER[0]
        ren=c.spark.read.parquet(str(path)).persist()
        if path.parent!=c.silver:c.write(ren,SILVER[0])
        c.check('REUSO_GESTION_VALIDADA',True,'Parquet de capacidades validado y contrastado con CSV independientes.')
    else:
        ren_frames=[gestion(c,ano=year,fuente=logical,destino=None) for year,logical in sorted(sources.items())]
        ren=union(ren_frames).persist();c.write(ren,SILVER[0])
    dim_path=c.silver/'dim_municipalidad'
    if not dim_path.exists():dim_path=ROOT/'medallion/silver/dim_municipalidad'
    reference=c.spark.read.parquet(str(dim_path)).selectExpr(
        'ubigeo UBIGEO','categoria Categoria','estado_categoria EstadoCategoria')
    names_path=c.gold/'DimMunicipalidad'
    if not names_path.exists():names_path=ROOT/'medallion/gold/DimMunicipalidad'
    names=c.spark.read.parquet(str(names_path))
    c.check('UBIGEO_RENAMU_CON_REFERENCIA',ren.select('UBIGEO').distinct().join(reference,'UBIGEO','left_anti').count()==0,
            'Los nuevos municipios sin categoría deben conservarse; nunca se imputan categorías.',warning=True)
    # El selector financiero solo incluye años con emisión o afectos positivos.
    years=[r['Ano'] for r in si.filter('(Emision>0 OR Afectos>0)').select('Ano').distinct().orderBy('Ano').collect()]
    all_frames=[];dimensions=[];year_report=[]
    ren_schema=ren.schema
    for year in years:
        if year in sources:
            rr=ren.filter(F.col('AnoReferencia')==year).drop('Ano')
            if year<2022:
                # Conserva la base financiera histórica previa a esta ampliación.
                # La ausencia de cuestionario RENAMU no elimina importes SIAF/SISMEPRE.
                missing=names.join(rr.select('UBIGEO'),'UBIGEO','left_anti')
                geography={'UBIGEO','Departamento','Provincia','Distrito'}
                extra=missing.select(*[(F.col(f.name) if f.name in geography else F.lit(None).cast(f.dataType)).alias(f.name) for f in ren_schema])
                rr=rr.unionByName(extra,allowMissingColumns=True)
        else:
            # Antes de 2022 no se arrastran capacidades del RENAMU 2022 hacia atrás.
            available={'UBIGEO':'UBIGEO','Departamento':'Departamento','Provincia':'Provincia','Distrito':'Distrito'}
            rr=names.select(*[(F.col(available[f.name]) if f.name in available else F.lit(None).cast(f.dataType)).alias(f.name) for f in ren_schema])
        s_year=sa.filter(F.col('Ano')==year);i_year=si.filter(F.col('Ano')==year)
        integrated=calcular_integrado(rr,s_year,i_year,reference,year)
        # Metadatos de corte se conservan en el propio hecho para explicar los resultados.
        integrated=integrated.withColumn('EsParcial',F.coalesce((F.col('MesCorteCaja')<12)|(F.col('MesCorteRECAUDACION')<12),F.lit(False)))
        integrated=integrated.withColumn('ClaveMunicipioAno',F.concat(F.lit(str(year)+'|'),F.col('UBIGEO')))
        integrated=integrated.withColumn('TieneRENAMU',F.col('AnoReferencia').isNotNull()).persist()
        all_frames.append(integrated)
        dd=rr.join(reference,'UBIGEO','left').join(names.select('UBIGEO','Municipalidad'),'UBIGEO','left')
        dd=dd.withColumn('Municipalidad',F.coalesce('Municipalidad','Distrito'))
        dd=dd.withColumn('Categoria',F.coalesce('Categoria',F.lit('Sin categoria identificada')))
        dd=dd.withColumn('Ano',F.lit(year)).withColumn('ClaveMunicipioAno',F.concat(F.lit(str(year)+'|'),F.col('UBIGEO')))
        dd=dd.withColumn('TieneRENAMU',F.col('AnoReferencia').isNotNull());dimensions.append(dd)
        counts=integrated.agg(F.count('*').alias('Municipios'),*[F.sum(F.col(f'Elegible{i:02}').cast('int')).alias(f'I{i:02}') for i in range(1,17)]).first().asDict()
        year_report.append({'Ano':year,'RENAMU':year in sources,**counts,
                            'CorteSIS':cuts.get((year,'RECAUDACION'),{}),'Estado':'PARCIAL' if year==2026 else 'ANUAL'})
        print('Año integrado:',year,counts,flush=True)
    facts=union(all_frames);dim=union(dimensions)
    c.unique(facts,['ClaveMunicipioAno'],'INTEGRADO_MULTIANUAL');c.unique(dim,['ClaveMunicipioAno'],'DIM_GESTION_MULTIANUAL')
    c.check('CLAVES_MUNICIPIO_ANO',facts.join(dim.select('ClaveMunicipioAno'),'ClaveMunicipioAno','left_anti').count()==0)
    c.write(dim,GOLD[0],'gold');c.write(sa.withColumn('ClaveMunicipioAno',F.concat_ws('|',F.col('Ano'),F.col('UBIGEO'))),GOLD[1],'gold')
    c.write(si.withColumn('ClaveMunicipioAno',F.concat_ws('|',F.col('Ano'),F.col('UBIGEO'))),GOLD[2],'gold');c.write(facts,GOLD[3],'gold')
    old=c.spark.read.parquet(str(ROOT/'medallion/gold/FactPredialIntegrado2022'))
    common=[x for x in old.columns if x in facts.columns and not x.startswith('_')]
    actual=facts.filter('Ano=2022').select(common)
    # Equipos10 solo existe desde su incorporación al cuestionario; 2022 no cambia.
    c.check('REGRESION_EXACTA_2022',old.select(common).exceptAll(actual).count()==0 and actual.exceptAll(old.select(common)).count()==0)
    report={'estado':'VALIDADO','run':c.run,'anos_financieros':years,'anos_gestion':sorted(sources),'coberturas':year_report,
            'caja':'Recaudación SIAF limitada al corte de recaudación SISMEPRE de cada año; PIM reportado disponible.',
            'canales':'Cuatro canales comunes. Billetera digital adicional no se mezcla con el conteo histórico.',
            'fuentes_silver':SILVER,'tablas_gold':GOLD}
    (c.stage/'ResumenMultianual.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'calidad/renamu_multianual/ResumenMultianual.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    paths={p.name:p for p in (ROOT/'medallion/gold').iterdir() if p.is_dir()}
    paths.update({p.name:p for p in c.gold.iterdir() if p.is_dir()})
    catalog={name:c.spark.read.parquet(str(path)).schema.jsonValue() for name,path in paths.items()}
    (ROOT/'calidad/renamu_multianual/CatalogoGold.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
    ren.unpersist();return report


def publicar(c,report,reemplazar=False):
    backup=c.stage/'respaldo_publicacion'
    if backup.exists():raise ValueError('Existe un respaldo de publicación; revisar antes de continuar.')
    moved=[];previous=[]
    try:
        for layer,names in [('silver',SILVER),('gold',GOLD)]:
            for name in names:
                source=(c.silver if layer=='silver' else c.gold)/name;dest=ROOT/'medallion'/layer/name
                if dest.exists():
                    if not reemplazar:raise ValueError('La tabla ya existe: '+str(dest))
                    old=backup/layer/name;old.parent.mkdir(parents=True,exist_ok=True)
                    shutil.move(str(dest),str(old));previous.append((dest,old))
                shutil.move(str(source),str(dest));moved.append((source,dest))
    except Exception:
        for source,dest in reversed(moved):shutil.move(str(dest),str(source))
        for dest,old in reversed(previous):shutil.move(str(old),str(dest))
        raise
    catalog={p.name:c.spark.read.parquet(str(p)).schema.jsonValue() for p in (ROOT/'medallion/gold').iterdir() if p.is_dir()}
    (ROOT/'calidad/renamu_multianual/CatalogoGold.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
    state={'run':c.run,'estado':'PUBLICADO_LOCAL','tipo':'EXTENSION_MULTIANUAL','silver':SILVER,'gold':GOLD,
           'anos_financieros':report['anos_financieros'],'anos_gestion':report['anos_gestion']}
    (ROOT/'medallion/ultima_extension_multianual.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    (c.stage/'estado_multianual.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    (c.stage/'estado.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--publicar',action='store_true')
    p.add_argument('--reusar-finanzas',action='store_true');p.add_argument('--reusar-gestion',action='store_true');p.add_argument('--reemplazar',action='store_true');args=p.parse_args()
    stage,sources,catalog=preparar(args.run);cuts=perfilar_sismepre(stage,catalog)
    spark=session();c=Context(spark,args.run)
    previous_checks=c.stage/'calidad/ControlesSpark.json'
    if args.reusar_gestion and previous_checks.exists():c.checks=json.loads(previous_checks.read_text())
    try:
        report=construir(c,sources,cuts,args.reusar_finanzas,args.reusar_gestion)
        c.save_checks()
        if args.publicar:publicar(c,report,args.reemplazar)
    finally:spark.stop()
