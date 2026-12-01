"""Descarga opcional con requests y conversión de Excel en la ingesta.

No vuelve a descargar los CSV ya entregados. Se necesita URL directa verificable:
python3 descargar.py --url URL --destino SIAF/archivo.csv
Para inspeccionar vínculos de una página: --pagina URL
Excel: --excel RENAMU/BD_Muestra_2022_0.xlsx --hoja NOMBRE --salida RENAMU/muestra.csv
El Excel original se conserva; la conversión se identifica como derivada.
"""

from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from datetime import datetime, timezone
import argparse
import csv
import json
import time
import hashlib
import requests

ROOT = Path("/workspace")


# %% 1. Extraer enlaces de una pagina
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


# %% 2. Comprobar la ruta de entrada
def local(value):
    base = ROOT / "entradas"
    p = (base / value).resolve()
    if base not in p.parents or p.relative_to(base).parts[0] not in [
        "SIAF",
        "SISMEPRE",
        "RENAMU",
        "municipalidades",
    ]:
        raise ValueError("Destino fuera de la bandeja entradas")
    return p


# %% 3. Descargar o convertir una entrega
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url")
    p.add_argument("--destino")
    p.add_argument("--pagina")
    p.add_argument("--excel")
    p.add_argument("--hoja")
    p.add_argument("--salida")
    a = p.parse_args()
    if a.pagina:
        r = requests.get(a.pagina, timeout=60)
        r.raise_for_status()
        parser = Links()
        parser.feed(r.text)
        print(
            json.dumps(
                [
                    urljoin(a.pagina, x)
                    for x in parser.links
                    if urlparse(x).path.lower().endswith((".csv", ".xlsx", ".zip"))
                ],
                indent=2,
            )
        )
        return
    if a.excel:
        from openpyxl import load_workbook

        if not a.hoja or not a.salida:
            raise ValueError("Indicar hoja y salida explícitas; no adivinar el esquema")
        book = load_workbook(local(a.excel), read_only=True, data_only=True)
        if a.hoja not in book.sheetnames:
            raise ValueError("Hoja inexistente: " + str(book.sheetnames))
        dest = local(a.salida)
        if dest.exists():
            raise FileExistsError(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(book[a.hoja].iter_rows(values_only=True))
        book.close()
        print(
            "Conversión derivada creada; configurar esquema antes de incorporarla a Spark."
        )
        return
    if not a.url or not a.destino:
        raise ValueError("Indicar URL y destino, o página, o Excel")
    dest = local(a.destino)
    if dest.exists():
        raise FileExistsError(
            "El archivo ya existe; utilizar otro nombre para no sobrescribir la fuente"
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix(dest.suffix + ".partial")
    start = time.monotonic()
    sha = hashlib.sha256()
    size = 0
    try:
        with requests.get(a.url, stream=True, timeout=(20, 120)) as r:
            r.raise_for_status()
            with temp.open("wb") as f:
                for block in r.iter_content(1024 * 1024):
                    f.write(block)
                    sha.update(block)
                    size += len(block)
        temp.replace(dest)
        evidence = {
            "url": a.url,
            "archivo": str(dest.relative_to(ROOT)),
            "segundos": time.monotonic() - start,
            "bytes": size,
            "sha256": sha.hexdigest(),
            "estado": "OK",
            "fechaUTC": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        evidence = {
            "url": a.url,
            "segundos": time.monotonic() - start,
            "estado": "ERROR",
            "error": str(exc),
        }
        raise
    finally:
        audit = ROOT / "calidad/descargas"
        audit.mkdir(parents=True, exist_ok=True)
        (
            audit / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
        ).write_text(json.dumps(evidence, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
