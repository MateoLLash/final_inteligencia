"""Registra nuevos originales y perfila SISMEPRE sin inferir tipos de los CSV."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import shutil
import time
from conceptos import role

ROOT = Path(__file__).resolve().parents[2]
FIELDS = {
    'EMISION': {'MON_EMISIONPREDIAL_AFECTO':'Emision','NUM_EMISIONPREDIAL_AFECTO':'Afectos'},
    'RECAUDACION': {'MON_RECAUDACTUAL_ORDIN':'ActualOrdinaria','MON_RECAUDACTUAL_COAC':'ActualCoactiva',
                    'MON_RECAUDANTER_ORDI':'AnteriorOrdinaria','MON_RECAUDANTER_COAC':'AnteriorCoactiva'},
    'SALDOS': {'MON_SALDOPREDIAL_ORD':'SaldoOrdinario','MON_SALDOPREDIAL_COAC':'SaldoCoactivo'},
}


def numeric(value):
    try:
        n=Decimal((value or '').strip())
        return n if n.is_finite() else None
    except InvalidOperation:return None


def preparar(run):
    stage=ROOT/'medallion/ejecuciones'/run;stage.mkdir(parents=True,exist_ok=True)
    quality=ROOT/'calidad/renamu_multianual';quality.mkdir(parents=True,exist_ok=True)
    catalog=json.loads((ROOT/'medallion/ejecuciones/2026-11-17/catalogo_esquemas.json').read_text(encoding='utf-8-sig'))
    registry=json.loads((ROOT/'pipelines/spark/fuentes.json').read_text(encoding='utf-8-sig'))
    downloads=json.loads((quality/'Descargas.json').read_text(encoding='utf-8'))
    sources={2022:'RENAMU/Base_RENAMU_2022_f.csv'};evidence=[]
    for item in downloads:
        if item['ano']<2022:
            from renamu_antiguo import registrar
            src,records=registrar(item,catalog,registry)
            sources[item['ano']]=src;evidence.extend(records)
            continue
        start=time.monotonic();year=item['ano'];folder=ROOT/'entradas/RENAMU'/str(year)
        files=list((folder/'contenido').rglob('*.csv'))
        if not files:
            files=[ROOT/r['Bronze'] for r in registry if r.get('Ano')==year and r['Fuente'].startswith('RENAMU/')]
        if len(files)!=1 or not files[0].exists():
            raise FileNotFoundError(f'Falta RENAMU {year}: descarga el paquete adicional o ejecuta descargar_renamu_multianual.py.')
        path=files[0];data=path.read_bytes();sha=hashlib.sha256(data).hexdigest()
        target=ROOT/'medallion/bronze/RENAMU'/sha[:16]/path.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copy2(path,target)
        assert hashlib.sha256(target.read_bytes()).hexdigest()==sha
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f,delimiter=';');header=next(reader);count=sum(1 for _ in reader)
        logical='RENAMU/'+path.name;sources[year]=logical
        rel=target.relative_to(ROOT).as_posix()
        catalog[logical]={'columnas':header,'separador':';','encoding':'UTF-8','bronze':rel}
        record={'Fuente':logical,'Bronze':rel,'SHA256':sha,'Bytes':len(data),'Ano':year,'Filas':count,
                'Pagina':item['pagina'],'URL':item['zip']['url'],'DiccionarioURL':item['diccionario']['url'],
                'CargaUTC':datetime.now(timezone.utc).isoformat(),'Segundos':round(time.monotonic()-start,3),'Estado':'OK','Tipo':'ORIGINAL'}
        evidence.append(record)
        previous=next((r for r in registry if r['Fuente']==logical),None)
        if previous:assert previous['SHA256']==sha,'Cambió una fuente registrada; conservar y registrar una versión nueva.'
        else:registry.append(record)
        doc=ROOT/'documentacion/fuentes'/f'Diccionario_RENAMU_{year}_INEI.pdf'
        if not doc.exists():shutil.copy2(folder/f'Diccionario_RENAMU_{year}.pdf',doc)
    (ROOT/'pipelines/spark/fuentes.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2),encoding='utf-8')
    (stage/'catalogo_esquemas.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
    (stage/'manifest_renamu.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'medallion/bronze/manifiestos'/f'{run}_renamu.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    (quality/'FuentesRenamu.json').write_text(json.dumps({'fuentes':sources,'nuevas':evidence},ensure_ascii=False,indent=2),encoding='utf-8')
    return stage,sources,catalog


def perfilar_sismepre(stage,catalog):
    def rows(logical):
        with (ROOT/catalog[logical]['bronze']).open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
    forms={(r['ANO_APLICACION'],r['PERIODO'],r['FORMULARIO_ID']):r['TITULO'] for r in rows('SISMEPRE/rentas_formulario.csv')}
    groups=defaultdict(set)
    for r in rows('SISMEPRE/rentas_esat_estadistica_atm.csv'):
        title=forms.get((r['ANO_APLICACION'],r['PERIODO'],r['FORMULARIO_ID']),'');kind=role(title)
        if kind not in FIELDS or 'ARBITRIOS' in title.upper():continue
        year=int(r['ANO_ESTADISTICA']);month=int(r['MES_ESTADISTICA'])
        if 2017<=year<=2026:groups[(year,kind)].add((int(r['ANO_APLICACION']),int(r['PERIODO']),month))
    cuts={}
    for (year,kind),options in groups.items():
        annual=[r for r in options if r[2]==13]
        available=annual or ([r for r in options if 1<=r[2]<=12] if kind=='RECAUDACION' else [])
        if not available:continue
        app=max(x[0] for x in available);available=[x for x in available if x[0]==app]
        period=max(x[1] for x in available) if annual else None
        cuts[(year,kind)]={'Ano':year,'Rol':kind,'Aplicacion':app,'Periodo':period,'Modo':'ANUAL' if annual else 'MENSUAL',
                           'MesCorte':12 if annual else max(x[2] for x in available)}
    selected={}
    for r in rows('SISMEPRE/rentas_esat_estadistica_atm.csv'):
        title=forms.get((r['ANO_APLICACION'],r['PERIODO'],r['FORMULARIO_ID']),'');kind=role(title)
        year=int(r['ANO_ESTADISTICA']);cut=cuts.get((year,kind))
        if not cut or 'ARBITRIOS' in title.upper() or int(r['ANO_APLICACION'])!=cut['Aplicacion']:continue
        month=int(r['MES_ESTADISTICA']);period=int(r['PERIODO'])
        if cut['Modo']=='ANUAL':
            if month!=13 or period!=cut['Periodo']:continue
        elif not 1<=month<=cut['MesCorte']:continue
        ubigeo=r['UBIGEO'].strip().zfill(6);key=(year,kind,ubigeo,month)
        values={dest:numeric(r[src]) for src,dest in FIELDS[kind].items()}
        item={'periodo':period,'values':values,'titulo':title}
        if key not in selected or period>selected[key]['periodo']:selected[key]=item
        elif period==selected[key]['periodo'] and values!=selected[key]['values']:
            raise ValueError('Dos valores distintos para el mismo corte: '+str(key))
    monthly=defaultdict(list)
    for (year,kind,ubigeo,month),value in selected.items():monthly[(year,ubigeo,kind)].append((month,value))
    result={};coverage=[]
    for (year,ubigeo,kind),records in monthly.items():
        cut=cuts[(year,kind)];annual=cut['Modo']=='ANUAL'
        complete=annual or {m for m,_ in records}==set(range(1,cut['MesCorte']+1))
        row=result.setdefault((year,ubigeo),{'Ano':year,'UBIGEO':ubigeo})
        for name in FIELDS[kind].values():
            values=[r['values'][name] for _,r in records]
            row[name]=sum(values) if complete and all(v is not None for v in values) else None
        if row.get('Afectos') is not None and row['Afectos']!=int(row['Afectos']):row['Afectos']=None
        row['Aplicacion'+kind]=cut['Aplicacion'];row['Periodo'+kind]=max(r['periodo'] for _,r in records)
        row['MesCorte'+kind]=cut['MesCorte'];row['Meses'+kind]=12 if annual else len(records)
        row['Completo'+kind]=complete
        row['Definicion'+kind]=' | '.join(sorted({r['titulo'] for _,r in records}))
    fields=['Ano','UBIGEO']+[v for mapping in FIELDS.values() for v in mapping.values()]
    for kind in FIELDS:fields += ['Aplicacion'+kind,'Periodo'+kind,'MesCorte'+kind,'Meses'+kind,'Completo'+kind,'Definicion'+kind]
    quality=ROOT/'calidad/renamu_multianual'
    with (quality/'Sismepre_referencia.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(result.values())
    (quality/'Cortes.json').write_text(json.dumps(list(cuts.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    (stage/'cortes_multianuales.json').write_text(json.dumps(list(cuts.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    print('Cortes y referencias SISMEPRE:',len(result),'municipalidad-año',flush=True)
    return cuts


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True);args=parser.parse_args()
    stage,sources,catalog=preparar(args.run);perfilar_sismepre(stage,catalog)
