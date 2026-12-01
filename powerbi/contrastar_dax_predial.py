"""Contrasta resultados DAX con cálculos independientes del perfil Bronze."""
import csv
import json
from decimal import Decimal
from pathlib import Path
from statistics import median
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'calidad/powerbi_predial'


def main():
    data=list(csv.DictReader((ROOT/'calidad/indicadores/propuesta_predial_2022/Perfiles.csv').open(encoding='utf-8-sig')))
    native=json.loads((OUT/'ResultadosDAX.json').read_text(encoding='utf-8-sig'))
    values=native['medidas'];checks=[]
    def number(row,k):return Decimal(row[k]) if row[k]!='' else None
    def eligible(i):return [r for r in data if r[f'Elegible{i:02}']=='True']
    def check(name,a,b):
        assert (a is None and b is None) or (a is not None and b is not None and abs(Decimal(str(a))-Decimal(str(b)))<Decimal('0.000001')),(name,a,b)
        checks.append({'prueba':name,'dax':a,'independiente':str(b) if b is not None else None})
    names={1:'I01 Brecha ejecución y cobro',2:'I02 PIM sobre emisión',3:'I03 Recaudado por afecto',4:'I04 PIM por afecto',
           5:'I05 Diferencia relativa entre fuentes',7:'I07 Ordinaria por caja',8:'I08 Saldo sobre caja',9:'I09 Recuperación anterior por caja'}
    for i in range(1,17):check(f'Cobertura I{i:02}',values[f'n indicador {i:02}'],len(eligible(i)))
    for i,name in names.items():check(name,values[name],median(number(r,f'I{i:02}') for r in eligible(i)))
    check('Universo',values['Universo municipal'],len(data))
    check('Cobertura I14',values['I14 Cobertura utilizable'],Decimal(100)*len(eligible(14))/len(data))
    web_base=eligible(6);cut=median(number(r,'CobroEmisionInicial') for r in web_base)
    for group in native['gruposWeb']:
        flag='1' if group['DimGestionMunicipal[GrupoWeb]']=='Con pago web' else '0'
        rows=[r for r in web_base if r['PagoWeb']==flag]
        successes=[r for r in rows if number(r,'Ejecucion')>=100 and number(r,'CobroEmisionInicial')>=cut]
        check('Web n '+flag,group['[n]'],len(rows))
        check('Web cumplimiento '+flag,group['[I06]'],Decimal(100)*len(successes)/len(rows))
    b=eligible(15);cut=median(number(r,'CobroEmisionInicial') for r in b)
    review=[r for r in b if number(r,'Ejecucion')<100 and number(r,'CobroEmisionInicial')<cut]
    requests=[r for r in review if r['AsistenciaTributaria']=='1']
    check('A revisar',values['n municipios a revisar'],len(review))
    check('Solicitan',values['n a revisar con solicitud'],len(requests))
    check('I15',values['I15 Solicitan asistencia'],Decimal(100)*len(requests)/len(review))
    assert {r['DimGestionMunicipal[UBIGEO]'] for r in native['priorizar']}=={r['UBIGEO'] for r in requests}
    def percentile(xs,q):
        xs=sorted(xs);index=Decimal(len(xs)-1)*q;lo=int(index);hi=min(lo+1,len(xs)-1)
        return xs[lo]+(xs[hi]-xs[lo])*(index-lo)
    def difference(a,b,k):
        return median(number(r,k) for r in a)-median(number(r,k) for r in b) if len(a)>=10 and len(b)>=10 else None
    for level,expected in native['tramos'].items():
        for i in [10,11,12]:
            rows=eligible(i);lo=percentile([number(r,'Caja') for r in rows],Decimal(1)/3);hi=percentile([number(r,'Caja') for r in rows],Decimal(2)/3)
            if level=='Baja':rows=[r for r in rows if number(r,'Caja')<=lo]
            if level=='Media':rows=[r for r in rows if lo<number(r,'Caja')<=hi]
            if level=='Alta':rows=[r for r in rows if number(r,'Caja')>hi]
            check(level+' n'+str(i),expected[f'[n{i}]'],len(rows))
            if i==10:
                a=[r for r in rows if r['AreaCoactiva'] in ['1','2']];b=[r for r in rows if r['AreaCoactiva']=='3'];field='I10'
            elif i==11:
                cut=median(number(r,'Carga') for r in rows)
                a=[r for r in rows if number(r,'Carga')>cut];b=[r for r in rows if number(r,'Carga')<=cut];field='CobroEmisionInicial'
            else:
                a=[r for r in rows if number(r,'Conectividad')==100];b=[r for r in rows if number(r,'Conectividad')<100];field='CobroEmisionInicial'
            check(level+' I'+str(i),expected[f'[I{i}]'],difference(a,b,field))
    rows=eligible(16);cut=median(number(r,'PesoPersonal') for r in rows)
    a=[r for r in rows if number(r,'PesoPersonal')>cut];b=[r for r in rows if number(r,'PesoPersonal')<=cut]
    check('I16',values['I16 Brecha PesoPersonal'],difference(a,b,'CobroEmisionInicial'))
    cov=native['coberturaConFiltroWeb']
    check('Universo protegido de filtro web',cov['[Universo]'],len(data))
    check('Elegibles protegidos de filtro web',cov['[Elegibles]'],len(eligible(14)))
    for key in ['Anillos comparativos SVG','Mosaico cobertura SVG','Comparación web SVG',
                'Carga comparada SVG','Conectividad comparada SVG','Peso personal comparado SVG']:
        image=values[key];assert image.startswith('data:image/svg+xml;utf8,')
        svg=unquote(image.split(',',1)[1]);(OUT/(key.replace(' ','_')+'.svg')).write_text(svg,encoding='utf-8')
    result={'estado':'CORRECTO','comparaciones':len(checks),'pruebas':checks,'priorizados':len(requests)}
    (OUT/'ContrasteIndependienteDAX.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['estado','comparaciones','priorizados']},ensure_ascii=False))


if __name__=='__main__':main()
