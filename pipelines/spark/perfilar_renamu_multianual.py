"""Referencia independiente de capacidades RENAMU, mediante csv y Decimal."""
import csv
from collections import Counter
import json
from pathlib import Path
from validar_propuesta_predial import num, total, ratio, option, conditional_count, flagged

ROOT=Path('/workspace')


def main():
    catalog=json.loads((ROOT/'medallion/ejecuciones/2026-12-01/catalogo_esquemas.json').read_text())
    sources=json.loads((ROOT/'calidad/renamu_multianual/FuentesRenamu.json').read_text())['fuentes']
    records=[];quality=[]
    for year,source in sorted(sources.items()):
        info=catalog[source];issues=Counter()
        with (ROOT/info['bronze']).open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f,delimiter=info['separador']);processors=list(range(1,10))+([10] if 'P13A_10' in reader.fieldnames else [])
            for r in reader:
                staff=num(r['P32_2_T']);man=num(r['P32_2_H']);woman=num(r['P32_2_M'])
                valid=r['VFI_P32'].strip()=='1' and r['P32'].strip()=='1' and staff is not None and staff>=0 and staff==int(staff) and man is not None and woman is not None and staff==man+woman
                staff=staff if valid else None;declared=flagged(r,'VFI_P19','P19M_T')
                conflict=staff is not None and declared is not None and staff>declared
                total_staff=None if conflict else declared
                pcs=total([conditional_count(r,'VFI_P13',f'P13_{i}',f'P13A_{i}') for i in processors])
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
    print('Referencia RENAMU:',len(records),'observaciones; cinco años.')


if __name__=='__main__':main()
