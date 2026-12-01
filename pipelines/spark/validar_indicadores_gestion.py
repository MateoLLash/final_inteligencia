"""Valida variables de gestión para definir indicadores, sin publicar capas.

Lee originales y Gold. Solo escribe evidencia en calidad/indicadores y un
mapeo documental. No cambia Bronze, Silver, Gold, Power BI ni sus medidas.
Diccionario INEI RENAMU 2022: páginas físicas 5 y 21.
"""

import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from comun import ROOT, session
from pyspark.sql import functions as F

OUT = ROOT / "calidad/indicadores"
DICCIONARIO = "https://www.inei.gob.pe/media/DATOS_ABIERTOS/RENAMU/DICCIONARIO/2022/Diccionario.pdf"


def guardar(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )


def main():
    registro = json.loads((ROOT / "pipelines/spark/fuentes.json").read_text())
    rutas = {r["Fuente"]: ROOT / r["Bronze"] for r in registro}

    def leer(nombre):
        with rutas[nombre].open(encoding="utf-8-sig", newline="") as f:
            return list(
                csv.DictReader(
                    f, delimiter=";" if nombre.startswith("RENAMU/") else ","
                )
            )

    # 1. Contrastar los campos del CSV con el diccionario oficial.
    ren = leer("RENAMU/Base_RENAMU_2022_f.csv")
    assert len({r["Ubigeo"] for r in ren}) == len(ren)
    campos = {
        "P16_5": ("SRTM declarado", "VFI_P16", "5", 5),
        "P17_7": ("Sistema de rentas y administracion tributaria", "VFI_P17", "7", 5),
        "P17_8": ("Sistema de catastro", "VFI_P17", "8", 5),
        "P31_1": ("Pago en efectivo en ventanilla", "VFI_P31", "1", 21),
        "P31_2": ("Pago con tarjeta en ventanilla", "VFI_P31", "2", 21),
        "P31_4": ("Pago mediante instituciones financieras", "VFI_P31", "4", 21),
        "P31_3": ("Pago por pagina web municipal", "VFI_P31", "3", 21),
    }
    perfiles = {}
    inconsistencias = []
    for fila, r in enumerate(ren, 2):
        ubigeo = r["Ubigeo"].strip().zfill(6)
        p = {
            "UBIGEO": ubigeo,
            "Departamento": r["Departamento"],
            "Provincia": r["Provincia"],
            "Distrito": r["Distrito"],
            "FilaRENAMU": fila,
        }
        for campo, (_, informante, si, _) in campos.items():
            valor = r[campo].strip()
            p[campo] = (
                valor if r[informante].strip() == "1" and valor in ["0", si] else None
            )
        for periodo in [1, 2]:
            total = r[f"P32_{periodo}_T"].strip()
            valid = (
                r["VFI_P32"].strip() == "1"
                and r["P32"].strip() == "1"
                and total.isdigit()
            )
            if valid:
                mujer = r[f"P32_{periodo}_M"].strip()
                hombre = r[f"P32_{periodo}_H"].strip()
                valid = (
                    mujer.isdigit()
                    and hombre.isdigit()
                    and int(total) == int(mujer) + int(hombre)
                )
            p[f"Personal{2021 if periodo == 1 else 2022}"] = (
                int(total) if valid else None
            )
            if r["P32"].strip() == "1" and not valid:
                inconsistencias.append(
                    {"ubigeo": ubigeo, "campo": f"P32_{periodo}_T", "fila": fila}
                )
        p["TienePersonal"] = (
            r["P32"].strip()
            if r["VFI_P32"].strip() == "1" and r["P32"].strip() in ["1", "2"]
            else None
        )
        p["AreaCoactiva"] = (
            r["P33A"].strip()
            if r["VFI_P33"].strip() == "1" and r["P33A"].strip() in ["1", "2", "3"]
            else None
        )
        perfiles[ubigeo] = p
    controles_ren = {
        c: {
            "validos": sum(p[c] is not None for p in perfiles.values()),
            "si": sum(p[c] == v[2] for p in perfiles.values()),
            "no": sum(p[c] == "0" for p in perfiles.values()),
        }
        for c, v in campos.items()
    }

    # 2. Las respuestas se agrupan por su clave completa. Las alternativas de
    # una misma elección pueden repetir el mismo código seleccionado.
    preguntas = leer("SISMEPRE/rentas_preguntas.csv")
    respuestas = leer("SISMEPRE/rentas_respuestas.csv")
    estadistica = leer("SISMEPRE/rentas_esat_estadistica_atm.csv")
    sec_ubigeo = defaultdict(set)
    for r in estadistica:
        if r["ANO_ESTADISTICA"] == "2022":
            sec_ubigeo[r["SEC_EJEC"]].add(r["UBIGEO"].strip().zfill(6))
    evidencia_sis = {}
    for ano, periodo, padre, opciones in [
        ("2022", "1", "45", range(46, 52)),
        ("2025", "2", "65", range(66, 72)),
    ]:
        q = [
            r
            for r in preguntas
            if (r["ANO_APLICACION"], r["PERIODO"], r["FORMULARIO_ID"])
            == (ano, periodo, "1")
        ]
        catalogo = {r["PREGUNTA_ID"]: r for r in q}
        assert all(catalogo[str(n)]["PREGUNTA_PADRE_ID"] == padre for n in opciones)
        cohorte = [
            r
            for r in respuestas
            if (r["ANO_APLICACION"], r["PERIODO"], r["FORMULARIO_ID"])
            == (ano, periodo, "1")
        ]
        resultado = {}
        for nombre, ids, columna in [
            ("personal", ["11"], "RESPUESTA_ENTERO"),
            ("herramienta", [str(n) for n in opciones], "RESPUESTA_TEXTO"),
        ]:
            grupos = defaultdict(set)
            conteos = Counter()
            for r in cohorte:
                if r["PREGUNTA_ID"] in ids:
                    grupos[r["SEC_EJEC"]].add(r[columna].strip())
                    conteos[r["SEC_EJEC"]] += 1
            conflictos = {
                sec: sorted(vals) for sec, vals in grupos.items() if len(vals) != 1
            }
            validos = {}
            for sec, valores in grupos.items():
                if len(valores) != 1:
                    continue
                valor = next(iter(valores))
                if (nombre == "personal" and valor.isdigit()) or (
                    nombre == "herramienta" and valor in ids
                ):
                    validos[sec] = int(valor) if nombre == "personal" else valor
            resultado[nombre] = {
                "filas": sum(conteos.values()),
                "entidades": len(grupos),
                "entidadesValidas": len(validos),
                "conflictos": conflictos,
                "distribucion": (
                    dict(Counter(validos.values()))
                    if nombre == "herramienta"
                    else {
                        "totalPersonal": sum(validos.values()),
                        "ceros": sum(v == 0 for v in validos.values()),
                    }
                ),
            }
            if ano == "2022":
                for sec, valor in validos.items():
                    if len(sec_ubigeo[sec]) == 1:
                        ubi = next(iter(sec_ubigeo[sec]))
                        if ubi in perfiles:
                            perfiles[ubi]["SIS2022_" + nombre] = valor
        resultado["preguntas"] = [
            {k: r[k] for k in ["PREGUNTA_ID", "PREGUNTA_PADRE_ID", "DESCRIPCION"]}
            for r in q
            if r["PREGUNTA_ID"] in ["11", padre] + [str(n) for n in opciones]
        ]
        evidencia_sis[ano] = resultado

    # 3. Calcular coberturas reales con los Parquet Gold vigentes. La lectura
    # no reconstruye hechos ni publica atributos de gestión en el modelo.
    spark = session()
    try:

        def finanzas(nombre, columnas):
            df = spark.read.parquet(str(ROOT / "medallion/gold" / nombre)).filter(
                "Ano IN (2021,2022)"
            )
            filas = (
                df.groupBy("Ano", "UBIGEO")
                .agg(*[F.sum(c).alias(c) for c in columnas])
                .collect()
            )
            return {(r["Ano"], r["UBIGEO"]): {c: r[c] for c in columnas} for r in filas}

        rec = finanzas("FactRecaudacion", ["Recaudado"])
        pred = finanzas(
            "FactPredialAnual",
            [
                "ActualOrdinaria",
                "ActualCoactiva",
                "AnteriorOrdinaria",
                "AnteriorCoactiva",
            ],
        )
        sal = finanzas("FactSaldosPredial", ["SaldoOrdinario", "SaldoCoactivo"])

        def total_pred(ano, u):
            row = pred.get((ano, u))
            return (
                sum(row.values(), Decimal(0))
                if row and all(v is not None for v in row.values())
                else None
            )

        for u, p in perfiles.items():
            p["Predial2022"] = total_pred(2022, u)
            p["Predial2021"] = total_pred(2021, u)
            p["RecaudadoSIAF2022"] = rec.get((2022, u), {}).get("Recaudado")
            p["SaldoCoactivo2022"] = sal.get((2022, u), {}).get("SaldoCoactivo")
        universo = [p for p in perfiles.values() if p["Predial2022"] is not None]
        personal = [
            p
            for p in universo
            if p["Personal2022"] is not None and p["Personal2022"] > 0
        ]
        grupos = {}
        for campo, (_, _, si, _) in campos.items():
            grupos[campo] = {}
            for etiqueta, codigo in [("Si", si), ("No", "0")]:
                g = [p for p in universo if p[campo] == codigo]
                grupos[campo][etiqueta] = {
                    "municipalidades": len(g),
                    "predialTotal": sum((p["Predial2022"] for p in g), Decimal(0)),
                    "predialPromedio": (
                        sum((p["Predial2022"] for p in g), Decimal(0)) / len(g)
                        if g
                        else None
                    ),
                }
        coac = [
            p
            for p in perfiles.values()
            if p["SaldoCoactivo2022"] is not None and p["AreaCoactiva"] is not None
        ]
        coac_sin_area = [p for p in coac if p["AreaCoactiva"] == "3"]
        total_coac = sum((p["SaldoCoactivo2022"] for p in coac), Decimal(0))
        sin_personal = [
            p for p in universo if p["TienePersonal"] == "2" and p["Predial2022"] > 0
        ]
        ratio = sum((p["Predial2022"] for p in personal), Decimal(0)) / sum(
            p["Personal2022"] for p in personal
        )
        cruces = {
            "universoRENAMU": len(perfiles),
            "RENAMU_con_predial2022": len(universo),
            "RENAMU_SIS2022": len(universo),
            "RENAMU_SIAF_SIS2022": sum(
                p["RecaudadoSIAF2022"] is not None for p in universo
            ),
            "predialConPersonalPositivo": len(personal),
            "predialPorPersonalSnapshotMarzo2022": ratio,
            "grupos": grupos,
            "sinPersonalConPredialPositivo": len(sin_personal),
            "saldoCoactivoConRespuestaArea": len(coac),
            "saldoCoactivoSinAreaDeclarada": len(coac_sin_area),
            "importeCoactivoSinArea": sum(
                (p["SaldoCoactivo2022"] for p in coac_sin_area), Decimal(0)
            ),
            "porcentajeCoactivoSinArea": (
                sum((p["SaldoCoactivo2022"] for p in coac_sin_area), Decimal(0))
                / total_coac
                * 100
                if total_coac
                else None
            ),
        }
    finally:
        spark.stop()
    resumen = {
        "estado": "CAMPOS_Y_COBERTURA_VERIFICADOS_NO_PUBLICADOS_EN_MODELO",
        "diccionario": DICCIONARIO,
        "paginasPDF": [5, 21],
        "renamu": {
            "filas": len(ren),
            "codigos": controles_ren,
            "personal2021": sum(p["Personal2021"] or 0 for p in perfiles.values()),
            "personalMarzo2022": sum(p["Personal2022"] or 0 for p in perfiles.values()),
            "entidadesConPersonal": sum(
                p["TienePersonal"] == "1" for p in perfiles.values()
            ),
            "inconsistenciasPersonal": inconsistencias,
        },
        "sismepre": evidencia_sis,
        "cruces2022": cruces,
    }
    guardar(OUT / "ValidacionGestion.json", resumen)
    with (OUT / "PerfilesGestionParaValidacion.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        cols = sorted(set().union(*(p.keys() for p in perfiles.values())))
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(perfiles.values())
    guardar(
        ROOT / "documentacion/Mapeo_variables_gestion.json",
        {
            "fuente": DICCIONARIO,
            "campos": {
                c: {
                    "significado": v[0],
                    "informante": v[1],
                    "si": v[2],
                    "no": "0",
                    "paginaPDF": v[3],
                    "referencia": "2022",
                }
                for c, v in campos.items()
            },
            "personal": {
                "P32_1_T": "31-12-2021",
                "P32_2_T": "31-03-2022",
                "informante": "VFI_P32=1",
                "tiene": "P32=1",
                "noTiene": "P32=2",
            },
            "coactiva": {
                "campo": "P33A",
                "informante": "VFI_P33=1",
                "codigos": {
                    "1": "Tiene y depende de ATM",
                    "2": "Tiene y no depende de ATM",
                    "3": "No tiene",
                },
            },
        },
    )
    print(json.dumps(resumen, ensure_ascii=False, default=str), flush=True)


if __name__ == "__main__":
    main()
