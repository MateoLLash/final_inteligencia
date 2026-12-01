"""Modelo PBIP multianual: los nombres de tablas reflejan su origen Gold."""
import json
import re


def construir_modelo(b):
    root=b['ROOT'];table=b['table'];column=b['column'];uid=b['uid'];m_types=b['m_types']
    # Catálogo generado al publicar los Parquet: nombres y tipos explícitos.
    catalog=json.loads((root/'calidad/renamu_multianual/CatalogoGold.json').read_text(encoding='utf-8'))
    dim_types=b['DIM_BASE'];fact_types=b['FACT_TYPES']
    fields=lambda types:'{'+', '.join('"'+k+'"' for k in types)+'}'
    dim_m='''let
  Base = Table.SelectColumns(LeerGold("DimGestionMunicipal"), FIELDS),
  Tipos = Table.TransformColumnTypes(Base, TYPES),
  Sistema = Table.AddColumn(Tipos, "GrupoSistema", each if [SistemaRentas] = null then "Sin respuesta" else if [SistemaRentas] = 1 then "Con sistema" else "Sin sistema", type text),
  Web = Table.AddColumn(Sistema, "GrupoWeb", each if [PagoWeb] = null then "Sin respuesta" else if [PagoWeb] = 1 then "Con pago web" else "Sin pago web", type text),
  Area = Table.AddColumn(Web, "GrupoArea", each if [AreaCoactiva] = null then "Sin respuesta" else if [AreaCoactiva] = 3 then "Sin área" else "Con área", type text),
  Asistencia = Table.AddColumn(Area, "GrupoAsistencia", each if [AsistenciaTributaria] = null then "Sin respuesta" else if [AsistenciaTributaria] = 1 then "Solicita asistencia" else "No solicita", type text),
  Canales = Table.AddColumn(Asistencia, "CanalesPago", each if [Canales] = null then "Sin respuesta" else Text.From([Canales]) & " de 4 canales comunes", type text),
  Tipo = Table.AddColumn(Canales, "TipoMunicipalNombre", each if [TipoMunicipal] = "1" then "Provincial" else if [TipoMunicipal] = "2" then "Distrital" else if [TipoMunicipal] = "3" then "Centro poblado" else "Sin identificar", type text)
in Tipo'''.replace('FIELDS',fields(dim_types)).replace('TYPES',m_types(dim_types))
    fact_m='let Base = Table.SelectColumns(LeerGold("FactPredialIntegrado"), '+fields(fact_types)+'), Tipos = Table.TransformColumnTypes(Base, '+m_types(fact_types)+') in Tipos'
    tables=[table('DimGestionMunicipal',[column(k,v) for k,v in dim_types.items()]+[column(k) for k in b['DIM_NEW']],dim_m),
            table('FactPredialIntegrado',[column(k,v) for k,v in fact_types.items()],fact_m)]
    tables[0]['description']='Dimensión municipal por ejercicio: RENAMU 2022–2026 y universo financiero sin capacidades imputadas para años anteriores. PK ClaveMunicipioAno.'
    tables[1]['description']='Hecho por municipalidad y año. Caja alineada al corte de SISMEPRE; PIM reportado disponible. No se reutilizan capacidades de otro año.'
    for c in tables[1]['columns']:
        c['displayFolder']='Control de calidad' if c['name'].startswith(('Elegible','Revisar')) else ('Periodo y cortes' if c['name'].startswith('MesCorte') or c['name'] in ['Ano','EsParcial','DefinicionRECAUDACION'] else 'Datos de Gold')
    for name,field,values in [('GrupoCarga','Grupo',['Baja','Alta']),('GrupoPeso','Grupo',['Baja','Alta']),
        ('TramoEjecucion','Tramo',['Por debajo del PIM','Alcanza el PIM']),('ViaCobro','Via',['Ordinaria','Coactiva']),('TramoRecaudacion','Nivel',['Todos','Baja','Media','Alta'])]:
        expression='let Datos = #table(type table ['+field+' = text], {'+', '.join('{"'+v+'"}' for v in values)+'}) in Datos'
        tables.append(table(name,[column(field)],expression,hidden=True))
    b['build_measures']();b['agregar_figuras'](b['measure'])
    b['measure']('Año seleccionado','SELECTEDVALUE(DimAno[Ano], 2022)','0','Periodo y cortes','Si no se selecciona un único año, la referencia inicial es 2022.')
    b['measure']('Hay datos de cartera','IF(COALESCE([n indicador 08],0)+COALESCE([n indicador 09],0)+COALESCE([n indicador 10],0)>0,1)','0','Control de calidad')
    b['measure']('Cobertura I01 e I02','"n I01: " & FORMAT([n indicador 01],"#,0") & " · I02: " & FORMAT([n indicador 02],"#,0")','@','Periodo y cortes')
    b['measure']('Nota de periodo','''VAR A = [Año seleccionado]
VAR MC = MAX(FactPredialIntegrado[MesCorteCaja])
VAR MP = MAX(FactPredialIntegrado[MesCortePresupuesto])
RETURN IF(A=2026, "2026 PARCIAL · Caja SIAF/SIS hasta mes " & FORMAT(MC,"0") & "; PIM reportado mes " & FORMAT(MP,"0") & ". SIS: insoluto; sin saldos 2026.",
IF(A=2025,"2025 · Caja anual; SIS mezcla insoluto+reajuste e insoluto. Comparar según definición reportada.",
IF(A=2017,"2017 · Hay emisión y afectos SISMEPRE; no hay recaudación SIS compatible para I01. Sin RENAMU imputado.",
IF(A<2022, FORMAT(A,"0") & " · SIAF + SISMEPRE; sin capacidades RENAMU imputadas. Categoría CSV de referencia.",FORMAT(A,"0") & " · SIAF + SISMEPRE + RENAMU del mismo año. Personal al 31/03."))))''','@','Periodo y cortes')
    from lectura_exposicion import agregar_medidas
    agregar_medidas(b, tables)
    for m in b['MEASURES']:
        if m['name']!='Año seleccionado':
            # El filtro directo del hecho conserva el ejercicio aun dentro de ALLSELECTED.
            m['expression']='VAR __Ejercicio = [Año seleccionado] RETURN CALCULATE('+m['expression']+', KEEPFILTERS(TREATAS({__Ejercicio}, FactPredialIntegrado[Ano])), KEEPFILTERS(TREATAS({__Ejercicio}, DimGestionMunicipal[Ano])))'
        if m.get('dataCategory')=='ImageUrl':
            expr=re.sub(r'#[0-9A-Fa-f]{6}',lambda v:'rgb('+','.join(str(int(v[0][i:i+2],16)) for i in (1,3,5))+')',m['expression'])
            encoded='S'
            for char,escaped in [('%','%25'),('#','%23'),('&','%26'),('<','%3C'),('>','%3E'),(' ','%20')]:encoded=f'SUBSTITUTE({encoded},"{char}","{escaped}")'
            m['expression']=expr.replace('SUBSTITUTE(S,"#","%23")',encoded)
    tables[1]['measures']=b['MEASURES']
    for name,schema in catalog.items():
        if name in ['DimGestionMunicipal','FactPredialIntegrado']:continue
        types={};arrays=[]
        for f in schema['fields']:
            typ=f['type']
            if isinstance(typ,dict):
                if typ['type']!='array':raise ValueError('Tipo anidado no previsto: '+name+'/'+f['name'])
                arrays.append(f['name']);kind='string'
            elif typ.startswith('decimal'):kind='decimal'
            else:kind={'string':'string','integer':'int64','long':'int64','short':'int64','boolean':'boolean','double':'double','float':'double','date':'dateTime','timestamp':'dateTime'}[typ]
            types[f['name']]=kind
        expression='let Base = LeerGold("'+name+'"),\n'
        if arrays:
            expression+=' Listas = Table.TransformColumns(Base, {'+', '.join('{"'+a+'", each if _ = null then null else Text.Combine(List.Transform(_, Text.From), "; "), type text}' for a in arrays)+'}),\n'
        expression+=' Tipos = Table.TransformColumnTypes('+('Listas' if arrays else 'Base')+', '+m_types(types)+') in Tipos'
        t=table(name,[column(k,v) for k,v in types.items()],expression)
        t['description']='Importación directa de Gold/'+name+'. Las tablas con 2022 conservan la instantánea validada de ese ejercicio.'
        tables.append(t)
    base=json.loads((root/'powerbi/InformeMunicipal/Municipalidades.SemanticModel/model.bim').read_text(encoding='utf-8'))
    relationships=[{**r,'crossFilteringBehavior':'oneDirection'} for r in base['model']['relationships']]
    def relate(source,col,target,key):
        relationships.append({'name':uid('/'.join([source,col,target,key])),'fromTable':source,'fromColumn':col,'toTable':target,'toColumn':key,'crossFilteringBehavior':'oneDirection'})
    relate('FactPredialIntegrado','ClaveMunicipioAno','DimGestionMunicipal','ClaveMunicipioAno')
    relate('DimGestionMunicipal','Ano','DimAno','Ano')
    relate('DimGestionMunicipal','UBIGEO','DimMunicipalidad','UBIGEO')
    relate('DimGestion2022','UBIGEO','DimMunicipalidad','UBIGEO')
    relate('FactPredialIntegrado2022','UBIGEO','DimGestion2022','UBIGEO')
    relate('FactPredialIntegrado2022','Ano','DimAno','Ano')
    for name in ['FactSiafPredial','FactSismeprePredial','FactSiafPredial2022','FactSismeprePredial2022']:
        relate(name,'UBIGEO','DimMunicipalidad','UBIGEO');relate(name,'Ano','DimAno','Ano')
    relate('ingreso_categoria_anio','anio','DimAno','Ano')
    for t in tables:
        for c in t['columns']:c['lineageTag']=uid(t['name']+'/'+c['name'])
    model={'name':'PredialMunicipalMultianual','compatibilityLevel':base['compatibilityLevel'],'model':{
        'culture':'es-PE','sourceQueryCulture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3',
        'dataAccessOptions':{'legacyRedirects':True,'returnErrorValuesAsNull':True},
        'expressions':[{'name':'FolderGold','kind':'m','expression':'"'+str(root/'medallion/gold')+'" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]','lineageTag':uid('FolderGold')},
                       {'name':'LeerGold','kind':'m','expression':b['M_READ'],'lineageTag':uid('LeerGold')}],
        'tables':tables,'relationships':relationships,'annotations':[{'name':'PBI_QueryOrder','value':json.dumps([t['name'] for t in tables])}]}}
    b['save'](b['MODEL']/'model.bim',model);b['save'](b['MODEL']/'definition.pbism',{'version':'4.2','settings':{'qnaEnabled':False}})
    return model
