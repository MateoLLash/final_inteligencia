"""Empaqueta las 29 fuentes originales y verifica su integridad sin alterarlas."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'distribucion'


def main():
    OUT.mkdir(exist_ok=True)
    fuentes = json.loads((ROOT/'pipelines/spark/fuentes.json').read_text(encoding='utf-8-sig'))
    target = OUT/'Fuentes_Bronze.zip'
    manifest = []
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=3, allowZip64=True) as archive:
        for i, source in enumerate(fuentes, 1):
            path = (ROOT/source['Bronze']).resolve()
            try:path.relative_to(ROOT.resolve())
            except ValueError:raise ValueError('Fuente fuera del proyecto')
            if path.stat().st_size != source['Bytes']:
                raise ValueError('Tamaño inesperado: '+source['Fuente'])
            digest = hashlib.sha256()
            with path.open('rb') as stream, archive.open(source['Bronze'], 'w', force_zip64=True) as output:
                while chunk := stream.read(4*1024*1024):
                    digest.update(chunk)
                    output.write(chunk)
            actual = digest.hexdigest()
            if actual != source['SHA256']:
                raise ValueError('SHA-256 inesperado: '+source['Fuente'])
            manifest.append({'archivo':source['Bronze'],'bytes':path.stat().st_size,'sha256':actual})
            print(f'{i}/{len(fuentes)} verificado: {source["Fuente"]}', flush=True)
        archive.writestr('distribucion/Originales_Bronze_verificados.json', json.dumps(manifest, ensure_ascii=False, indent=2))
    with zipfile.ZipFile(target) as archive:
        failed = archive.testzip()
        if failed:
            raise ValueError('ZIP corrupto: '+failed)
    digest=hashlib.sha256()
    with target.open('rb') as stream:
        while chunk := stream.read(4*1024*1024):digest.update(chunk)
    sha=digest.hexdigest()
    result = {'archivo':target.name,'bytes':target.stat().st_size,'sha256':sha,'fuentes':len(manifest),'estado':'VERIFICADO'}
    (OUT/'Fuentes_Bronze.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
