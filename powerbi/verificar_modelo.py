"""Comprueba referencias y relaciones del modelo BIM y los visuales PBIR.

Es una revisión estática; no ejecuta DAX ni sustituye Power BI Desktop.
"""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/'powerbi/InformeMunicipal'
def main():
    bim=json.loads((PROJECT/'Municipalidades.SemanticModel/model.bim').read_text(encoding='utf-8'))
    tables={t['name']:t for t in bim['model']['tables']}
    cols={n:{c['name'] for c in t['columns']} for n,t in tables.items()}
    measures={m['name'] for t in tables.values() for m in t.get('measures',[])}
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name)
    check('Diez tablas de datos más Indicadores',len(tables)==11)
    check('Veintisiete medidas',len(measures)==27)
    check('Quince relaciones',len(bim['model']['relationships'])==15)
    for r in bim['model']['relationships']:
        check('Columnas de relación '+r['fromTable']+'→'+r['toTable'],r['fromColumn'] in cols[r['fromTable']] and r['toColumn'] in cols[r['toTable']])
        check('Filtro simple '+r['name'],r.get('crossFilteringBehavior','oneDirection')=='oneDirection')
    for t in tables.values():
        for m in t.get('measures',[]):
            expr=m['expression']
            if isinstance(expr,list):expr='\n'.join(expr)
            for table,col in re.findall(r'([A-Za-z][A-Za-z0-9_]*)\[([^]]+)\]',expr):
                check('Referencia DAX '+m['name']+' '+table+'['+col+']',table in cols and col in cols[table])
    pages=list((PROJECT/'Municipalidades.Report/definition/pages').glob('*/page.json'))
    check('Seis páginas',len(pages)==6)
    visual_count=0
    for path in (PROJECT/'Municipalidades.Report/definition/pages').rglob('visual.json'):
        v=json.loads(path.read_text(encoding='utf-8'));visual_count+=1
        check('Tipo visual nativo '+v['name'],v['visual']['visualType'] in {'barChart','clusteredBarChart','lineChart','card','tableEx','slicer','textbox'})
        pos=v['position'];check('Visual dentro del lienzo '+v['name'],pos['x']>=0 and pos['y']>=0 and pos['x']+pos['width']<=1440 and pos['y']+pos['height']<=810)
        for role in v['visual'].get('query',{}).get('queryState',{}).values():
            for projection in role.get('projections',[]):
                key=next(iter(projection['field']));f=projection['field'][key]
                table=f['Expression']['SourceRef']['Entity'];col=f['Property']
                check('Proyección '+v['name']+' '+col,table in tables and (col in measures if key=='Measure' else col in cols[table]))
    check('Ochenta y dos visuales',visual_count==82)
    result={'estado':'CORRECTO_ESTATICO','pruebasAprobadas':len(checks),'pruebas':checks,'nota':'No ejecuta medidas ni verifica renderizado nativo.'}
    (PROJECT/'VerificacionReferencias.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'estado':result['estado'],'pruebas':len(checks)},ensure_ascii=False))

if __name__=='__main__':main()
