"""Descarga bases completas RENAMU con los años indicados y sus diccionarios oficiales."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BASE = 'https://www.datosabiertos.gob.pe/dataset/registro-nacional-de-municipalidades-renamu-{}-instituto-nacional-de-estad%C3%ADstica-e{}'


def fetch(url, target):
    if not target.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}),timeout=90) as source, target.open('wb') as output:
            while chunk := source.read(1024*1024):output.write(chunk)
    return {'url':url,'archivo':str(target.relative_to(ROOT)).replace('\\','/'),'bytes':target.stat().st_size,
            'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}


def download(year):
    folder = ROOT/'entradas/RENAMU'/str(year)
    folder.mkdir(parents=True,exist_ok=True)
    page = BASE.format(year,'-0' if year==2024 else '')
    req=urllib.request.Request(page,headers={'User-Agent':'Mozilla/5.0'})
    html=urllib.request.urlopen(req,timeout=60).read().decode('utf-8')
    (folder/'pagina_fuente.html').write_text(html,encoding='utf-8')
    links=[unescape(x) for x in re.findall(r'href=["\x27]([^"\x27]+)',html)]
    zips=list(dict.fromkeys(x for x in links if x.lower().split('?',1)[0].endswith('.zip')))
    pdfs=list(dict.fromkeys(x for x in links if 'inei.gob.pe' in x and x.lower().split('?',1)[0].endswith('.pdf')))
    assert len(zips)==1 and len(pdfs)>=1,(year,zips,pdfs)
    archive=folder/f'RENAMU_{year}_completo.zip'
    result={'ano':year,'pagina':page,'zip':fetch(zips[0],archive),'diccionario':fetch(pdfs[0],folder/f'Diccionario_RENAMU_{year}.pdf')}
    dest=folder/'contenido'
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            target=(dest/item.filename).resolve()
            try:target.relative_to(dest.resolve())
            except ValueError:raise ValueError('Ruta ZIP fuera del destino')
        z.extractall(dest)
        result['archivos_zip']=[x.filename for x in z.infolist()]
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--anos',nargs='+',type=int,default=list(range(2023,2027)))
    args=parser.parse_args()
    with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(download,args.anos))
    out=ROOT/'calidad/renamu_multianual';out.mkdir(parents=True,exist_ok=True)
    previous=json.loads((out/'Descargas.json').read_text(encoding='utf-8')) if (out/'Descargas.json').exists() else []
    merged={x['ano']:x for x in previous}
    merged.update({x['ano']:x for x in results})
    (out/'Descargas.json').write_text(json.dumps([merged[y] for y in sorted(merged)],ensure_ascii=False,indent=2),encoding='utf-8')
