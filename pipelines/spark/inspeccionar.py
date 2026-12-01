"""Muestra esquemas explícitos y cinco registros por fuente, dentro de Docker."""

import argparse
from comun import session, Context


# %% 1. Mostrar esquema y primeras filas de las fuentes
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    a = p.parse_args()
    s = session()
    c = Context(s, a.run, read_only=True)
    for rel in [
        "SIAF/2021-Ingreso.csv",
        "SISMEPRE/rentas_esat_estadistica_atm.csv",
        c.config["renamu"],
        c.config["categorias"],
    ]:
        df = c.read(rel)
        print(
            "\nFUENTE:",
            rel,
            "COLUMNAS ORIGINALES:",
            len(c.catalog[rel]["columnas"]),
            flush=True,
        )
        if rel.startswith("SIAF/"):
            df = df.filter(
                "NIVEL_GOBIERNO_NOMBRE='GOBIERNOS LOCALES' AND EJECUTORA_NOMBRE LIKE 'MUNICIPALIDAD %'"
            )
        if rel.startswith("RENAMU/"):
            # Se conserva el esquema completo en el catálogo; se muestra el
            # subconjunto interpretado para no imprimir 1368 campos codificados.
            df = df.select(
                "Ubigeo",
                "Departamento",
                "Provincia",
                "Distrito",
                "Tipomuni",
                "_source_file",
                "_ingest_ts",
            )
        df.printSchema()
        df.show(5, truncate=45)
    s.stop()


if __name__ == "__main__":
    main()
