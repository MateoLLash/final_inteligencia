"""Comprueba que los filtros anuales y los terciles DAX no mezclen ejercicios."""
import json
import math
from decimal import Decimal
from pathlib import Path
from statistics import median
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path.home()/'.cache/codex-analysis/duckdb'))
import duckdb


def main():
    out=ROOT/'calidad/renamu_multianual';native=json.loads((out/'DAX_por_ano.json').read_text(encoding='utf-8-sig'))
    db=duckdb.connect();q=db.execute('SELECT * FROM read_parquet(?)',[str(ROOT/'medallion/gold/FactPredialIntegrado/*.parquet')]);cols=[x[0] for x in q.description];data=[dict(zip(cols,r)) for r in q.fetchall()]
    checks=[]
    def check(label,a,b,count=False):
        if count:a=a or 0
        if a is None or b is None:assert a is None and b is None,(label,a,b)
        else:assert math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-7),(label,a,b)
        checks.append(label)
    def med(rows,field):
        v=[float(r[field]) for r in rows if r[field] is not None];return median(v) if v else None
    def percentile(v,p):
        v=sorted(Decimal(str(x)) for x in v);at=Decimal(len(v)-1)*p;l=int(at);u=min(l+1,len(v)-1)
        return v[l]+(v[u]-v[l])*(at-l)
    def difference(a,b,field):
        return med(a,field)-med(b,field) if len(a)>=10 and len(b)>=10 else None
    for year in range(2017,2027):
        rows=[r for r in data if r['Ano']==year];actual=native[str(year)];metrics=actual['metricas']
        check((year,'año'),metrics['[Ano]'],year)
        check((year,'universo'),metrics['[Universo]'],len(rows),True)
        for i in range(1,17):check((year,'n'+str(i)),metrics[f'[n{i:02}]'],sum(r[f'Elegible{i:02}'] for r in rows),True)
        for i in range(1,5):check((year,'mediana'+str(i)),metrics[f'[I{i:02}]'],med([r for r in rows if r[f'Elegible{i:02}']],f'I{i:02}'))
        eligible14=sum(r['Elegible14'] for r in rows)
        coverage=100*eligible14/len(rows) if eligible14 else None
        check((year,'cobertura'),metrics['[I14]'],coverage)
        check((year,'cobertura protegida'),actual['coberturaConWeb']['[I14]'],coverage)
        check((year,'universo protegido'),actual['coberturaConWeb']['[Universo]'],len(rows),True)
        base=[r for r in rows if r['Elegible15']];threshold=med(base,'CobroEmisionInicial')
        expected={r['UBIGEO'] for r in base if r['Ejecucion']<100 and r['CobroEmisionInicial']<threshold and r['AsistenciaTributaria']==1} if threshold is not None else set()
        priorities=actual['priorizar'] or [];priorities=priorities if isinstance(priorities,list) else [priorities]
        obtained={r['DimGestionMunicipal[UBIGEO]'] for r in priorities}
        assert obtained==expected,(year,'priorización',len(obtained),len(expected));checks.append((year,'conjunto priorizado'))
        for level,vals in actual['tramos'].items():
            for i in [10,11,12]:
                eligible=[r for r in rows if r[f'Elegible{i:02}']]
                if eligible:
                    low=percentile([r['Caja'] for r in eligible],Decimal(1)/3);high=percentile([r['Caja'] for r in eligible],Decimal(2)/3)
                    if level=='Baja':eligible=[r for r in eligible if r['Caja']<=low]
                    if level=='Media':eligible=[r for r in eligible if low<r['Caja']<=high]
                    if level=='Alta':eligible=[r for r in eligible if r['Caja']>high]
                check((year,level,'n'+str(i)),vals[f'[n{i}]'],len(eligible),True)
                if i==10:
                    a=[r for r in eligible if r['AreaCoactiva'] in [1,2]];b=[r for r in eligible if r['AreaCoactiva']==3]
                    wanted=difference(a,b,'I10')
                elif i==11:
                    cut=med(eligible,'Carga')
                    a=[r for r in eligible if r['Carga']>cut] if cut is not None else []
                    b=[r for r in eligible if r['Carga']<=cut] if cut is not None else []
                    wanted=difference(a,b,'CobroEmisionInicial')
                else:
                    a=[r for r in eligible if r['GrupoConectividad']=='COMPLETA'];b=[r for r in eligible if r['GrupoConectividad']=='PARCIAL']
                    wanted=difference(a,b,'CobroEmisionInicial')
                check((year,level,'I'+str(i)),vals[f'[I{i}]'],wanted)
    result={'estado':'CORRECTO','comparaciones':len(checks),'anos':list(range(2017,2027)),'controles':checks}
    (out/'ContrasteDAXporAno.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['estado','comparaciones','anos']}))


if __name__=='__main__':main()
