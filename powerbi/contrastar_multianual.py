"""Contraste independiente: DuckDB sobre Parquet y referencias csv/Decimal."""
import csv
from collections import Counter,defaultdict
from decimal import Decimal
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path.home()/'.cache/codex-analysis/duckdb'))
import duckdb


def main():
    db=duckdb.connect();db.execute("SET threads=2");db.execute("SET memory_limit='1GB'")
    out=ROOT/'calidad/renamu_multianual';checks=0
    def parquet(folder):
        q=db.execute('SELECT * FROM read_parquet(?)',[str(folder/'**/*.parquet')]);columns=[x[0] for x in q.description]
        return [dict(zip(columns,r)) for r in q.fetchall()]
    def equal(label,a,b):
        nonlocal checks
        checks+=1
        if a is None or b is None:assert a is None and b is None,(label,a,b)
        elif isinstance(a,(int,float,Decimal)) and not isinstance(a,bool):assert math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-8),(label,a,b)
        else:assert a==b,(label,a,b)
    def references(filename,year):
        with (out/filename).open(encoding='utf-8',newline='') as f:return {(int(r[year]),r['UBIGEO']):r for r in csv.DictReader(f)}
    def number(v):return Decimal(v) if v not in [None,''] else None
    def ratio(a,b,scale=100):return a/b*scale if a is not None and b is not None and b>0 else None
    def total(*v):return sum(v,Decimal(0)) if all(x is not None for x in v) else None
    rn=references('Renamu_referencia.csv','AnoReferencia');sis=references('Sismepre_referencia.csv','Ano')
    ren=parquet(ROOT/'medallion/silver/gestion_renamu_multianual')
    equal('Universo RENAMU',len(ren),len(rn))
    for row in ren:
        ref=rn[(row['AnoReferencia'],row['UBIGEO'])]
        for k,value in ref.items():
            if k in ['UBIGEO','AnoReferencia']:continue
            expected=(value=='True') if k=='ConflictoPersonal' else number(value)
            equal((row['AnoReferencia'],row['UBIGEO'],k),row[k],expected)
    # Segunda implementación de las sumas SIAF, sobre Silver previamente conciliado.
    cut=json.loads((out/'Cortes.json').read_text());limits={x['Ano']:x['MesCorte'] for x in cut if x['Rol']=='RECAUDACION'}
    cases='CASE anio '+' '.join(f'WHEN {y} THEN {m}' for y,m in limits.items())+' ELSE 12 END'
    query=f'''SELECT anio,ubigeo,sum(monto_pim),sum(CASE WHEN mes <= {cases} THEN monto_recaudado ELSE NULL END),sum(monto_recaudado)
      FROM read_parquet(?) WHERE anio BETWEEN 2017 AND 2026 AND especifica_nombre='PREDIAL'
      AND generica='1' AND subgenerica='2' AND subgenerica_det='1' AND especifica='1' GROUP BY anio,ubigeo'''
    source={(int(y),u):(p,c,full) for y,u,p,c,full in db.execute(query,[str(ROOT/'medallion/silver/fact_siaf/**/*.parquet')]).fetchall()}
    sa=parquet(ROOT/'medallion/gold/FactSiafPredial')
    equal('Universo SIAF',len(sa),len(source))
    for row in sa:
        expected=source[(row['Ano'],row['UBIGEO'])]
        for i,k in enumerate(['PIM','Caja','CajaSiafTotal']):equal((row['Ano'],row['UBIGEO'],k),row[k],expected[i])
    facts=parquet(ROOT/'medallion/gold/FactPredialIntegrado');counts=defaultdict(Counter)
    equal('Claves anuales únicas',len(facts),len({r['ClaveMunicipioAno'] for r in facts}))
    for row in facts:
        year=row['Ano'];ub=row['UBIGEO'];key=(year,ub);rr=rn.get(key,{})
        sr=sis.get(key,{})
        pim,cash,_=source.get(key,(None,None,None))
        staff=number(rr.get('PersonalTributario'));personal=number(rr.get('PersonalTotal'))
        current=total(number(sr.get('ActualOrdinaria')),number(sr.get('ActualCoactiva')))
        previous=total(number(sr.get('AnteriorOrdinaria')),number(sr.get('AnteriorCoactiva')))
        coactive=total(number(sr.get('ActualCoactiva')),number(sr.get('AnteriorCoactiva')))
        saldo=total(number(sr.get('SaldoOrdinario')),number(sr.get('SaldoCoactivo')))
        emission=number(sr.get('Emision'));aff=number(sr.get('Afectos'))
        execution=ratio(cash,pim);collection=ratio(current,emission);overall=total(current,previous)
        diff=cash-overall if cash is not None and overall is not None else None
        v={'Ejecucion':execution,'CobroEmisionInicial':collection,'Carga':ratio(aff,staff,1),
           'PesoPersonal':ratio(staff,personal),'I01':execution-collection if execution is not None and collection is not None else None,
           'I02':ratio(pim,emission),'I03':ratio(cash,aff,1),'I04':ratio(pim,aff,1),'I05':ratio(diff,cash),
           'I07':ratio(number(sr.get('ActualOrdinaria')),cash),'I08':ratio(saldo,cash,1),'I09':ratio(previous,cash),'I10':ratio(coactive,overall)}
        for k,value in v.items():equal((year,ub,k),row[k],value)
        has=lambda k:rr.get(k) not in [None,'']
        positive_cash=cash is not None and cash>0
        basic=v['I01'] is not None and has('SistemaRentas')
        eligibility={1:v['I01'] is not None,2:v['I02'] is not None,3:v['I03'] is not None,4:v['I04'] is not None,
            5:v['I05'] is not None and has('SistemaRentas'),6:v['I01'] is not None and has('PagoWeb'),
            7:v['I07'] is not None and has('Canales'),8:v['I08'] is not None and has('AreaCoactiva'),
            9:v['I09'] is not None and has('AreaCoactiva'),10:v['I10'] is not None and has('AreaCoactiva') and positive_cash,
            11:collection is not None and v['Carga'] is not None and positive_cash,
            12:collection is not None and has('Conectividad') and positive_cash,
            13:basic,14:basic,15:v['I01'] is not None and has('AsistenciaTributaria'),
            16:collection is not None and v['PesoPersonal'] is not None and staff is not None and staff>0}
        counts[year]['Municipios']+=1
        for i,value in eligibility.items():
            equal((year,ub,f'Elegible{i:02}'),row[f'Elegible{i:02}'],value)
            counts[year][f'I{i:02}']+=int(value)
    assert all(r['Saldo'] is None for r in facts if r['Ano']==2026),'No arrastrar saldos de 2025 hacia 2026'
    report=json.loads((out/'ResumenMultianual.json').read_text())
    for row in report['coberturas']:
        for k,v in counts[row['Ano']].items():equal((row['Ano'],k),row[k],v)
    result={'estado':'CORRECTO','motor_independiente':'DuckDB y Decimal/csv','comparaciones':checks,
            'municipios_ano':len(facts),'renamu_verificados':len(ren),'coberturas':{y:dict(c) for y,c in counts.items()}}
    (out/'ContrasteIndependiente.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['estado','comparaciones','municipios_ano','renamu_verificados']}))


if __name__=='__main__':main()
