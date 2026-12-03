"""Equivalencias RENAMU 2019/2020 verificadas contra diccionarios INEI.

2019: C02 equipos/sistemas, C03 personal/asistencia, C05 canales, C06 AT.
2020: mismos módulos; equipos sin indicadores padre; área en tres casillas.
2021: base única, compatible con el esquema 2022, codificación Windows-1252.
"""
import csv
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[2]


def registrar(item,catalog,registry):
    year=item['ano'];folder=ROOT/'entradas/RENAMU'/str(year)
    if year not in [2019,2020,2021]:
        raise ValueError('La equivalencia de esta edición todavía no está validada: '+str(year))
    files=sorted((folder/'contenido').rglob('*.csv'))
    if not files:
        files=[ROOT/r['Bronze'] for r in registry if r.get('Ano')==year and r['Fuente'].startswith('RENAMU/')]
    if not files:raise FileNotFoundError(f'Faltan originales RENAMU {year}')
    evidence=[];logical_names={}
    for file in files:
        raw=file.read_bytes();sha=hashlib.sha256(raw).hexdigest()
        target=ROOT/'medallion/bronze/RENAMU'/sha[:16]/file.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copy2(file,target)
        assert hashlib.sha256(target.read_bytes()).hexdigest()==sha
        with file.open(encoding='cp1252',newline='') as stream:
            reader=csv.reader(stream,delimiter=';');header=next(reader);rows=sum(1 for _ in reader)
        logical=f'RENAMU/{year}/{file.name}';logical_names[file.name]=logical
        record={'Fuente':logical,'Bronze':target.relative_to(ROOT).as_posix(),'SHA256':sha,
                'Bytes':len(raw),'Ano':year,'Filas':rows,'Pagina':item['pagina'],
                'URL':item['zip']['url'],'DiccionarioURL':item['diccionario']['url'],'Tipo':'ORIGINAL','Estado':'OK'}
        catalog[logical]={'columnas':header,'separador':';','encoding':'windows-1252','bronze':record['Bronze']}
        previous=next((r for r in registry if r['Fuente']==logical),None)
        if previous:assert previous['SHA256']==sha
        else:registry.append(record)
        evidence.append(record)
    doc=ROOT/'documentacion/fuentes'/f'Diccionario_RENAMU_{year}_INEI.pdf'
    if not doc.exists():shutil.copy2(folder/f'Diccionario_RENAMU_{year}.pdf',doc)
    sources=([logical_names[k] for k in ['C02.csv','C03.csv','C05.csv','C06.csv']]
             if year<=2020 else next(iter(logical_names.values())))
    return sources,evidence


def leer_spark(c,sources,year):
    from pyspark.sql import functions as F
    base=None
    common={'idmunici','ccdd','ccpp','ccdi','Departamento','Provincia','Distrito','Tipomuni','Ubigeo','_ingest_ts'}
    for i,logical in enumerate(sources):
        frame=c.read(logical)
        frame=frame.withColumn('Ubigeo',F.concat(*[F.lpad(F.trim(k),2,'0') for k in ['ccdd','ccpp','ccdi']]))
        c.unique(frame,['Ubigeo'],f'RENAMU_{year}_MODULO_{i}')
        frame=frame.withColumnRenamed('_source_file',f'_archivo_{i}')
        if base is None:base=frame
        else:
            c.check(f'MODULOS_IGUAL_UNIVERSO_{year}_{i}',base.select('Ubigeo').exceptAll(frame.select('Ubigeo')).count()==0 and frame.select('Ubigeo').exceptAll(base.select('Ubigeo')).count()==0)
            frame=frame.select('Ubigeo',*[x for x in frame.columns if x not in common])
            base=base.join(frame,'Ubigeo','left')
    # Selección simultánea: evita que renombrar P14A_1 destruya su significado original.
    required=['Ubigeo','Departamento','Provincia','Distrito','Tipomuni','VFI_P32','P32','P32_2_T','P32_2_M','P32_2_H',
              'VFI_P22','P22_AT2','P22_AT3','VFI_P31']+[f'P31_{i}' for i in range(1,5)]+['VFI_P33','P33_1','P33_2','P33_3']
    mapping={k:k for k in required}
    mapping.update({'VFI_P17':'VFI_P18' if year==2019 else 'VFI_P17','P17_7':'P18_7' if year==2019 else 'P17_7',
                    'VFI_P19':'VFI_P20' if year==2019 else 'VFI_P19','P19M_T':'P20M_T' if year==2019 else 'P19M_T',
                    'VFI_P13':'VFI_P14' if year==2019 else 'VFI_P13','VFI_P14':'VFI_P15' if year==2019 else 'VFI_P14',
                    'P14':'P15' if year==2019 else 'P14','P14A_1':'P15A_1' if year==2019 else 'P14A_1'})
    mapping.update({f'P13A_{i}':f'P14A_{i}' if year==2019 else f'P13A_{i}' for i in range(1,10)})
    df=base.select(*[F.col(source).alias(target) for target,source in mapping.items()],
                   F.concat_ws(' | ',*[F.col(f'_archivo_{i}') for i in range(len(sources))]).alias('_source_file'),'_ingest_ts')
    active=[F.trim(F.col(f'P33_{i}'))==str(i) for i in range(1,4)]
    valid=(sum([F.when(a,1).otherwise(0) for a in active])==1)
    valid=valid & (F.trim('VFI_P33')=='1')
    for i in range(1,4):valid=valid & F.trim(F.col(f'P33_{i}')).isin('', '0', str(i))
    return df.withColumn('P33A',F.when(valid,F.when(active[0],'1').when(active[1],'2').otherwise('3')))


def leer_python(catalog,sources,year):
    """Cruce CSV independiente para contrastar el join y las conversiones Spark."""
    merged={}
    for i,source in enumerate(sources):
        info=catalog[source]
        with (ROOT/info['bronze']).open(encoding='cp1252',newline='') as stream:
            rows=list(csv.DictReader(stream,delimiter=';'))
        by_key={''.join(r[k].strip().zfill(2) for k in ['ccdd','ccpp','ccdi']):r for r in rows}
        assert len(rows)==len(by_key),'Clave modular duplicada'
        if i==0:merged=by_key
        else:
            assert set(merged)==set(by_key),'Universos modulares diferentes'
            for key,r in by_key.items():
                for k,v in r.items():
                    if k not in ['idmunici','ccdd','ccpp','ccdi','Departamento','Provincia','Distrito','Tipomuni']:merged[key][k]=v
    for key,r in merged.items():
        old=r.copy();r['Ubigeo']=key
        if year==2019:
            for target,source in [('VFI_P17','VFI_P18'),('P17_7','P18_7'),('VFI_P19','VFI_P20'),('P19M_T','P20M_T'),
                                  ('VFI_P13','VFI_P14'),('VFI_P14','VFI_P15'),('P14','P15'),('P14A_1','P15A_1')]:r[target]=old[source]
            for n in range(1,10):r[f'P13A_{n}']=old[f'P14A_{n}']
        active=[n for n in range(1,4) if old[f'P33_{n}'].strip()==str(n)]
        valid=old['VFI_P33'].strip()=='1' and len(active)==1 and all(old[f'P33_{n}'].strip() in ['', '0',str(n)] for n in range(1,4))
        r['P33A']=str(active[0]) if valid else ''
        yield r
