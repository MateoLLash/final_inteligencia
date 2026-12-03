"""Comprueba que ampliar RENAMU no cambie los resultados publicados 2022–2026."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path.home()/'.cache/codex-analysis/duckdb'))
import duckdb
db=duckdb.connect()
backup=ROOT/'medallion/ejecuciones/2026-12-02/respaldo_publicacion/gold/FactPredialIntegrado'
current=ROOT/'medallion/gold/FactPredialIntegrado'
assert backup.is_dir()
db.read_parquet(str(backup/'*.parquet')).create_view('anterior')
db.read_parquet(str(current/'*.parquet')).create_view('actual')
cols=[r[0] for r in db.execute('DESCRIBE anterior').fetchall() if not r[0].startswith('_')]
selection=','.join('"'+x+'"' for x in cols)
checks=[]
for year in range(2022,2027):
    old=f'SELECT {selection} FROM anterior WHERE Ano={year}'
    new=f'SELECT {selection} FROM actual WHERE Ano={year}'
    for a,b in [(old,new),(new,old)]:assert db.execute(f'SELECT count(*) FROM (({a}) EXCEPT ALL ({b}))').fetchone()[0]==0,year
    checks.append({'ano':year,'estado':'IDENTICO','columnas':len(cols)})
result={'estado':'CORRECTO','pruebas':checks,'excluido':'Solo metadatos tecnicos de archivo y fecha de ingesta.'}
financial=['Ano','UBIGEO','PIM','Caja','Emision','Afectos','CobranzaActual','CobranzaAnterior','Coactiva','Saldo','I01','I02','I03','I04']
fields=','.join('"'+x+'"' for x in financial)
for a,b in [('anterior','actual'),('actual','anterior')]:
    assert db.execute(f'SELECT count(*) FROM ((SELECT {fields} FROM {a}) EXCEPT ALL (SELECT {fields} FROM {b}))').fetchone()[0]==0,'Cambio en datos financieros'
result['finanzas_2017_2026']='IDENTICAS: filas y componentes de I01-I04 conservados, incluso sin respuesta RENAMU.'
(ROOT/'calidad/renamu_multianual/Regresion2022_2026.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
