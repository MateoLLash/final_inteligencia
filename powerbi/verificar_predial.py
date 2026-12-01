"""Verificación estática de PBIP, referencias, lienzos y esquemas oficiales."""
import json
import sys
import urllib.request
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/'powerbi/Predial2022'
OUT = ROOT/'calidad/powerbi_predial'
sys.path.insert(0, str(Path.home()/'.cache/codex-analysis/jsonschema'))
import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7


def main():
    warnings.filterwarnings('ignore', category=DeprecationWarning)
    cache = OUT/'esquemas';cache.mkdir(exist_ok=True, parents=True)
    resources = {};validators = {};checks = []

    def fetch(url):
        if url not in resources:
            # El $id de visualConfiguration 2.3 tiene un punto donde el archivo
            # publicado usa guion. Ambos identifican el mismo esquema oficial.
            request_url = url.replace('schema.embedded.json', 'schema-embedded.json')
            path = cache/request_url.replace('https://','').replace('/','_')
            if not path.exists():path.write_bytes(urllib.request.urlopen(request_url, timeout=20).read())
            doc=json.loads(path.read_text(encoding='utf-8-sig'))
            resources[url]=doc
            if doc.get('$id'):resources[doc['$id']]=doc
        return resources[url]

    def check(label, condition):
        assert condition, label
        checks.append(label)

    for required in ['Predial2022.pbip',
                     'Predial2022.Report/definition.pbir',
                     'Predial2022.Report/definition/version.json',
                     'Predial2022.Report/definition/report.json',
                     'Predial2022.Report/definition/pages/pages.json',
                     'Predial2022.SemanticModel/definition.pbism',
                     'Predial2022.SemanticModel/model.bim']:
        check('Archivo obligatorio '+required, (PROJECT/required).is_file())

    registry=Registry(retrieve=lambda uri: Resource.from_contents(fetch(uri), default_specification=DRAFT7))

    for p in PROJECT.rglob('*.json'):
        d=json.loads(p.read_text(encoding='utf-8'))
        if '$schema' not in d:continue
        url=d['$schema']
        if url not in validators:
            s=fetch(url)
            validators[url]=jsonschema.validators.validator_for(s)(s,registry=registry)
        errors=list(validators[url].iter_errors(d))
        if errors:
            raise AssertionError(str(p)+': '+str(list(errors[0].path))+' '+errors[0].message)
        checks.append('Esquema '+str(p.relative_to(PROJECT)))
    bim=json.loads((PROJECT/'Predial2022.SemanticModel/model.bim').read_text(encoding='utf-8'))
    tables={t['name']:{c['name'] for c in t['columns']} for t in bim['model']['tables']}
    measures={m['name'] for t in bim['model']['tables'] for m in t.get('measures',[])}
    check('Dimensión con nombre de Gold', 'DimGestionMunicipal' in tables)
    check('Hecho con nombre de Gold', 'FactPredialIntegrado' in tables)
    check('Sin tabla independiente de medidas', 'Medidas' not in tables)
    check('Medidas alojadas en el hecho', all(not t.get('measures') or t['name']=='FactPredialIntegrado' for t in bim['model']['tables']))
    gold_names={p.name for p in (ROOT/'medallion/gold').iterdir() if p.is_dir()}
    visible={t['name'] for t in bim['model']['tables'] if not t.get('isHidden')}
    check('Todas las tablas de Gold visibles',gold_names <= visible)
    for r in bim['model']['relationships']:
        check('Relación '+r['name'],r['fromColumn'] in tables[r['fromTable']] and r['toColumn'] in tables[r['toTable']])
        check('Filtro simple',r.get('crossFilteringBehavior')=='oneDirection')
    pages=list((PROJECT/'Predial2022.Report/definition/pages').glob('*/page.json'))
    check('Seis páginas',len(pages)==6)
    for page_path in pages:
        page=json.loads(page_path.read_text(encoding='utf-8'))
        query_boxes=[]
        year_slicers=[]
        for path in (page_path.parent/'visuals').glob('*/visual.json'):
            v=json.loads(path.read_text(encoding='utf-8'));p=v['position'];name=v['name']
            check('Límites '+name,p['x']>=0 and p['y']>=0 and p['x']+p['width']<=page['width'] and p['y']+p['height']<=page['height'])
            q=v['visual'].get('query',{}).get('queryState',{})
            if v['visual']['visualType']=='slicer' and any(
                f.get('field',{}).get('Column',{}).get('Expression',{}).get('SourceRef',{}).get('Entity')=='DimAno'
                for role in q.values() for f in role.get('projections',[])
            ):
                year_slicers.append(v)
                years=v['filterConfig']['filters'][0]['filter']['Where'][0]['Condition']['In']['Values']
                expected=range(2017 if page_path.parent.name[:2] in ['01','02'] else 2022,2027)
                check('Anios permitidos '+name,[int(x[0]['Literal']['Value'].rstrip('L')) for x in years]==list(expected))
                obj=v['visual']['objects']
                check('Seleccion anual unica '+name,obj['selection'][0]['properties']['singleSelect']['expr']['Literal']['Value']=='true')
                initial=obj['general'][0]['properties']['filter']['filter']['Where'][0]['Condition']['In']['Values']
                check('Ejercicio inicial numerico '+name,initial==[[{'Literal':{'Value':'2022L'}}]])
            grid=v['visual'].get('objects',{}).get('grid',[{}])[0].get('properties',{})
            if 'imageWidth' in grid:
                width=float(grid['imageWidth']['expr']['Literal']['Value'].rstrip('D'))
                height=float(grid['imageHeight']['expr']['Literal']['Value'].rstrip('D'))
                story=any('Lectura página' in f.get('field',{}).get('Measure',{}).get('Property','') for role in q.values() for f in role.get('projections',[]))
                check('Imagen dentro del margen '+name,0 < width <= p['width']-34 and 0 < height <= p['height']-(8 if story else 70))
            for role in q.values():
                for field in role['projections']:
                    kind=next(iter(field['field']));expr=field['field'][kind]
                    table=expr['Expression']['SourceRef']['Entity'];prop=expr['Property']
                    check('Campo '+name+' '+prop, table in tables and (prop in measures if kind=='Measure' else prop in tables[table]))
            if q:query_boxes.append((name,p))
        check('Un segmentador anual por pagina '+page_path.parent.name,len(year_slicers)==1)
        for i,(a,p) in enumerate(query_boxes):
            for b,t in query_boxes[i+1:]:
                overlaps=p['x']<t['x']+t['width'] and p['x']+p['width']>t['x'] and p['y']<t['y']+t['height'] and p['y']+p['height']>t['y']
                check('Sin solapamiento '+a+' '+b,not overlaps)
    result={'estado':'CORRECTO_ESTATICO','pruebas':len(checks),'paginas':len(pages),'medidas':len(measures),'controles':checks,
            'limite':'No sustituye revisión visual en Power BI Desktop.'}
    (OUT/'RevisionEstatica.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['estado','pruebas','paginas','medidas']},ensure_ascii=False))


if __name__=='__main__':main()
