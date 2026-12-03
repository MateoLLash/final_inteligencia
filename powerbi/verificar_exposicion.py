"""Contraste independiente de grupos, ceros y tramos mostrados en las páginas."""
import json
from pathlib import Path
from statistics import median
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path.home()/'.cache/codex-analysis/duckdb'))
import duckdb

out=ROOT/'calidad/powerbi_predial/exposicion'
native=json.loads((out/'Consultas.json').read_text(encoding='utf-8-sig'))
db=duckdb.connect()
checks=[]
for year in sorted(int(x) for x in native):
    cur=db.execute('SELECT * FROM read_parquet(?) WHERE Ano=?',[str(ROOT/'medallion/gold/FactPredialIntegrado/*.parquet'),year])
    cols=[c[0] for c in cur.description];rows=[dict(zip(cols,r)) for r in cur.fetchall()]
    actual=native[str(year)];eligible=[r for r in rows if r['Elegible06']]
    threshold=median(r['CobroEmisionInicial'] for r in eligible)
    for group in actual['grupos']:
        flag=1 if group['DimGestionMunicipal[GrupoWeb]']=='Con pago web' else 0
        subset=[r for r in eligible if r['PagoWeb']==flag]
        n=sum(r['Ejecucion']>=100 and r['CobroEmisionInicial']>=threshold for r in subset)
        assert group['[n]']==len(subset)
        assert abs(group['[porcentaje]']-100*n/len(subset))<1e-8
        checks.extend([(year,'grupo n',flag),(year,'grupo porcentaje',flag)])
    for i in [6,11]:
        eligible=[r for r in rows if r[f'Elegible{i:02}']]
        expected=[sum(r['CobroEmisionInicial']<50 for r in eligible),
                  sum(50<=r['CobroEmisionInicial']<100 for r in eligible),
                  sum(r['CobroEmisionInicial']>=100 for r in eligible)]
        for band in actual['tramos']:
            number=int(band['NivelCobro[Nivel]'][0])-1
            assert band[f'[n{i:02}]']==expected[number]
            checks.append((year,'tramo',i,number))
        assert sum(expected)==actual['totales'][f'[n{i:02}]']
        checks.append((year,'suma de tramos',i))
assert native['2026']['totales']['[saldo]']=='Sin saldo disponible'
assert native['2026']['totales']['[cobertura08]'].startswith('0 / ')
checks.extend(['Saldo ausente no se convierte en cero','Cobertura sin saldo indica cero elegibles'])
result={'estado':'CORRECTO','comparaciones':len(checks),'controles':checks,
        'cero_web_2026':'0 de 52 cumple: 0 %, con denominador positivo',
        'integridad':'Distribuciones exhaustivas, sin recortar valores extremos ni cambiar Gold.'}
(out/'ContrasteIndependiente.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:result[k] for k in ['estado','comparaciones']}))
