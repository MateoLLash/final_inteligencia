"""Referencia independiente de capacidades RENAMU, mediante csv y Decimal."""
import csv
from collections import Counter
import json
import argparse
from pathlib import Path
from validar_propuesta_predial import num, total, ratio, option, conditional_count, flagged

ROOT=Path(__file__).resolve().parents[2]


def main(run='2026-12-02'):
    catalog=json.loads((ROOT/'medallion/ejecuciones'/run/'catalogo_esquemas.json').read_text())
    sources=json.loads((ROOT/'calidad/renamu_multianual/FuentesRenamu.json').read_text())['fuentes']
    records=[];quality=[]
    for year,source in sorted(sources.items()):
        issues=Counter()
        if isinstance(source,list):
            from renamu_antiguo import leer_python
            rows=list(leer_python(catalog,source,int(year)))
        else:
            info=catalog[source]
            with (ROOT/info['bronze']).open(encoding='cp1252' if int(year)==2021 else 'utf-8-sig',newline='') as f:
                rows=list(csv.DictReader(f,delimiter=info['separador']))
        if rows:
            processors=list(range(1,10))+([10] if 'P13A_10' in rows[0] else [])
            reader=rows
            for r in reader:
                staff=num(r['P32_2_T']);man=num(r['P32_2_H']);woman=num(r['P32_2_M'])
                valid=r['VFI_P32'].strip()=='1' and r['P32'].strip()=='1' and staff is not None and staff>=0 and staff==int(staff) and man is not None and woman is not None and staff==man+woman
                staff=staff if valid else None;declared=flagged(r,'VFI_P19','P19M_T')
                conflict=staff is not None and declared is not None and staff>declared
                total_staff=None if conflict else declared
                if int(year)<=2020:
                    values=[flagged(r,'VFI_P13',f'P13A_{i}') for i in processors]
                    pcs=total([x if x is not None and x>=0 and x==int(x) else None for x in values])
                else:pcs=total([conditional_count(r,'VFI_P13',f'P13_{i}',f'P13A_{i}') for i in processors])
                internet=conditional_count(r,'VFI_P14','P14','P14A_1');connection=ratio(internet,pcs)
                if connection is not None and not 0<=connection<=100:connection=None
                area=int(r['P33A']) if r['VFI_P33'].strip()=='1' and r['P33A'].strip() in ['1','2','3'] else None
                if r['VFI_P33'].strip()!='1' and r['P33A'].strip() in ['1','2','3']:issues['BANDERA_NO_INFORMO_CON_RESPUESTA_AREA']+=1
                if r['VFI_P32'].strip()!='1' and r['P32'].strip() in ['1','2']:issues['BANDERA_NO_INFORMO_CON_RESPUESTA_PERSONAL']+=1
                records.append({'AnoReferencia':int(year),'UBIGEO':r['Ubigeo'].strip().zfill(6),
                    'SistemaRentas':option(r,'VFI_P17','P17_7',7),'PagoWeb':option(r,'VFI_P31','P31_3',3),
                    'AsistenciaTributaria':option(r,'VFI_P22','P22_AT2',2),'AreaCoactiva':area,
                    'Canales':total([option(r,'VFI_P31',f'P31_{i}',i) for i in range(1,5)]),
                    'CanalBilleteraDigital':option(r,'VFI_P31','P31_6',6) if 'P31_6' in r else None,
                    'PersonalTributario':staff,'PersonalTotal':total_staff,'ConflictoPersonal':conflict,
                    'ComputadorasOperativas':pcs,'ComputadorasInternet':internet,'Conectividad':connection,
                    'PesoPersonal':ratio(staff,total_staff)})
            quality.append({'ano':int(year),'procesadores_incluidos':processors,'observaciones':dict(issues)})
    out=ROOT/'calidad/renamu_multianual'
    with (out/'Renamu_referencia.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    (out/'ObservacionesRenamu.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Referencia RENAMU:',len(records),'observaciones;',len(sources),'años.')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',default='2026-12-02');main(parser.parse_args().run)
