"""Ingesta y auditoría de archivos originales. No limpia ni cruza categorías.

Se ejecuta dentro de Docker. Reutiliza Bronze por SHA-256, inventaría esquemas
y mide el tiempo real de esta ingesta. Los derivados antiguos no son entradas.
"""

from pathlib import Path
import argparse
import csv
import hashlib
import json
import shutil
import time
import codecs
from datetime import datetime, timezone

ROOT = Path("/workspace")


# %% 1. Guardar evidencia en JSON
def json_save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


# %% 2. Calcular la huella de contenido
def digest(path, validar_utf8=False):
    """Calcula SHA-256 por bloques y opcionalmente valida UTF-8."""
    h = hashlib.sha256()
    decoder = codecs.getincrementaldecoder("utf-8-sig")() if validar_utf8 else None
    with path.open("rb") as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(b)
            if decoder:
                decoder.decode(b)
    if decoder:
        decoder.decode(b"", final=True)
    return h.hexdigest()


# %% 3. Inventariar fuentes y conservar originales Bronze
def main(run, inventario=False):
    """Conserva originales y metadatos; el modo inventario solo consulta."""
    config = json.loads((ROOT / "pipelines/spark/config.json").read_text())
    registry_file = ROOT / "pipelines/spark/fuentes.json"
    # Registro de originales Bronze aceptados; no depender de copias antiguas.
    registry = json.loads(registry_file.read_text())
    files = {r["Fuente"]: ROOT / r["Bronze"] for r in registry}
    incoming = ROOT / "entradas"
    for path in incoming.rglob("*.csv") if incoming.exists() else []:
        rel = path.relative_to(incoming)
        if rel.parts[0] not in ["SIAF", "SISMEPRE", "RENAMU", "municipalidades"]:
            raise ValueError("Carpeta de entrada no reconocida: " + str(rel))
        files[str(rel)] = path
    stage = ROOT / "medallion/ejecuciones" / run
    state = stage / "estado.json"
    if (
        not inventario
        and state.exists()
        and json.loads(state.read_text()).get("estado") == "PUBLICADO_LOCAL"
    ):
        raise ValueError("Identificador ya publicado; utilizar uno nuevo.")
    rows = []
    catalog = {}
    consumed = []
    # Examinar cada fuente, comprobar contenido y registrar su procedencia.
    for logical, path in sorted(files.items()):
        assert ROOT in path.resolve().parents, "Fuente fuera del proyecto"
        start = time.monotonic()
        rel = Path(logical)
        sep = ";" if rel.parts[0] == "RENAMU" else ","
        # Validación completa de codificación; no sustituir caracteres dañados.
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, delimiter=sep)
            header = next(reader)
            # El parseo completo de registros se valida con Spark FAILFAST.
        if inventario:
            catalog[logical] = {
                "columnas": len(header),
                "ruta": str(path.relative_to(ROOT)),
            }
            continue
        sha = digest(path, validar_utf8=True)
        dest = ROOT / "medallion/bronze" / rel.parent / sha[:16] / path.name
        if incoming not in path.parents:
            expected = next(r["SHA256"] for r in registry if r["Fuente"] == logical)
            assert sha == expected, "El original Bronze fue modificado: " + logical
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(path, dest)
        assert digest(dest) == sha, "Copia Bronze alterada: " + str(rel)
        catalog[str(rel)] = {
            "columnas": header,
            "separador": sep,
            "encoding": "UTF-8",
            "bronze": str(dest.relative_to(ROOT)),
        }
        rows.append(
            {
                "Fuente": str(rel),
                "Bronze": str(dest.relative_to(ROOT)),
                "SHA256": sha,
                "Bytes": path.stat().st_size,
                "CargaUTC": datetime.now(timezone.utc).isoformat(),
                "Segundos": round(time.monotonic() - start, 3),
                "Estado": "OK",
                "Errores": None,
                "Tipo": "ORIGINAL",
            }
        )
        print("[Bronze]", rel, flush=True)
        if incoming in path.parents:
            consumed.append(path)
    if inventario:
        print(
            json.dumps(
                {"fuentes": len(catalog), "archivos": catalog},
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    # Comprobar igualdad exacta de columnas, además de su número.
    siaf = [v["columnas"] for k, v in catalog.items() if k.startswith("SIAF/")]
    assert all(h == siaf[0] for h in siaf), "Esquemas SIAF diferentes"
    selected = {
        f'SIAF/{config["versiones_siaf"].get(str(y),str(y)+"-Ingreso.csv")}'
        for y in config["anos_siaf"]
    }
    for r in rows:
        r["SeleccionadoSilver"] = r["Fuente"] in selected or not r["Fuente"].startswith(
            "SIAF/"
        )
    # Guardar la evidencia antes de retirar la copia transitoria de entrada.
    json_save(stage / "manifest.json", rows)
    json_save(ROOT / "medallion/bronze/manifiestos" / (run + ".json"), rows)
    json_save(stage / "catalogo_esquemas.json", catalog)
    json_save(
        stage / "estado.json",
        {
            "run": run,
            "estado": "BRONZE_PREPARADO",
            "archivos": len(rows),
            "xlsxAusente": "BD_Muestra_2022_0.xlsx",
            "nota": "No se inventan datos del Excel ausente; ninguna variable de ese archivo alimentaba los indicadores previos.",
        },
    )
    json_save(
        registry_file,
        [{k: r[k] for k in ["Fuente", "Bronze", "SHA256", "Bytes"]} for r in rows],
    )
    # La bandeja es transitoria. Solo se elimina su copia tras comprobar y
    # registrar el original en Bronze; no se editan las versiones aceptadas.
    for path in consumed:
        path.unlink()
    return stage


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", default="inventario")
    p.add_argument("--inventario", action="store_true")
    a = p.parse_args()
    main(a.run, a.inventario)
