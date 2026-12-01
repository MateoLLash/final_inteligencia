"""Silver → Gold Parquet. Reconcilia con las cifras del pipeline anterior."""

import csv
import json
from decimal import Decimal
from pyspark.sql import functions as F
from comun import ROOT

BASELINE = ROOT / "calidad/referencias"


# %% 1. Construir tablas Gold y conciliar resultados
def main(c):
    """Agrupa Silver, genera dimensiones y hechos y verifica montos y claves."""
    # Paso 1: cargar los hechos Silver y la dimension municipal.
    s = c.load("fact_siaf")
    s.createOrReplaceTempView("siaf")
    dim = c.load("dim_municipalidad")
    c.write(
        dim.selectExpr(
            "ubigeo UBIGEO",
            "sec_ejec SEC_EJEC",
            "municipalidad Municipalidad",
            "departamento Departamento",
            "provincia Provincia",
            "distrito Distrito",
            "anio AnoReferencia",
            "categoria Categoria",
            "estado_categoria EstadoCategoria",
            "presente_renamu_2022 PresenteRENAMU2022",
        ),
        "DimMunicipalidad",
        "gold",
    )
    # Paso 2: separar el ingreso mensual del presupuesto anual.
    rec = c.spark.sql(
        """SELECT anio Ano,mes Mes,ubigeo UBIGEO,sec_ejec SEC_EJEC,fuente_financiamiento Fuente,rubro Rubro,generica Generica,
        make_date(anio,mes,1) Fecha,CAST(sum(monto_recaudado) AS DECIMAL(24,2)) Recaudado
        FROM siaf GROUP BY anio,mes,ubigeo,sec_ejec,fuente_financiamiento,rubro,generica"""
    )
    pre = c.spark.sql(
        """SELECT anio Ano,ubigeo UBIGEO,sec_ejec SEC_EJEC,fuente_financiamiento Fuente,rubro Rubro,generica Generica,
        CAST(sum(monto_pia) AS DECIMAL(24,2)) PIA,CAST(sum(monto_pim) AS DECIMAL(24,2)) PIM
        FROM siaf GROUP BY anio,ubigeo,sec_ejec,fuente_financiamiento,rubro,generica"""
    )
    c.write(rec, "FactRecaudacion", "gold")
    c.write(pre, "FactPresupuesto", "gold")
    # Paso 3: crear los catalogos para filtrar fuentes, rubros y genericas.
    for name, code, label in [
        ("Fuente", "fuente_financiamiento", "fuente_financiamiento_nombre"),
        ("Rubro", "rubro", "rubro_nombre"),
        ("Generica", "generica", "generica_nombre"),
    ]:
        c.write(
            c.spark.sql(
                f"SELECT {code} {name}, max_by({label},anio) Nombre FROM siaf GROUP BY {code}"
            ),
            "Dim" + name,
            "gold",
        )
    # Paso 4: construir el calendario y los cortes comparables por ejercicio.
    years = (
        s.groupBy("anio")
        .agg(F.max("mes").alias("MesCorteSIAF"))
        .selectExpr(
            "anio Ano",
            "MesCorteSIAF",
            "CASE WHEN MesCorteSIAF<12 THEN MesCorteSIAF-1 ELSE 12 END MesComparacion",
            "CASE WHEN MesCorteSIAF<12 THEN 'PARCIAL' ELSE '12_MESES_REPORTADOS' END EstadoSIAF",
        )
    )
    c.write(years, "DimAno", "gold")
    c.write(years.selectExpr("Ano anio", "MesCorteSIAF mes_corte"), "dim_anio")
    first = min(c.config["anos_siaf"])
    last = max(c.config["anos_siaf"])
    date = c.spark.sql(
        f"SELECT explode(sequence(to_date('{first}-01-01'),to_date('{last}-12-31'),interval 1 day)) Fecha"
    )
    date = date.selectExpr(
        "Fecha",
        "year(Fecha) Ano",
        "month(Fecha) Mes",
        "element_at(array('Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'),month(Fecha)) MesNombre",
        "date_format(Fecha,'yyyy-MM') AnoMes",
    )
    c.write(date, "DimFecha", "gold")
    # Paso 5: preparar recaudacion predial y saldos como hechos separados.
    sis = c.load("fact_sismepre")
    common = [
        "anio Ano",
        "ubigeo UBIGEO",
        "sec_ejec SEC_EJEC",
        "ano_aplicacion AnoAplicacion",
        "CAST(periodo AS STRING) Periodo",
        "corte Corte",
        "formulario Formulario",
        "CAST(meses_reportados AS INT) MesesReportados",
        "mes_corte MesCorte",
        "definicion Definicion",
    ]
    c.write(
        sis.filter("rol='RECAUDACION'").selectExpr(
            *(
                common
                + [
                    "mon_recaudactual_ordin ActualOrdinaria",
                    "mon_recaudactual_coac ActualCoactiva",
                    "mon_recaudanter_ordi AnteriorOrdinaria",
                    "mon_recaudanter_coac AnteriorCoactiva",
                ]
            )
        ),
        "FactPredialAnual",
        "gold",
    )
    c.write(
        sis.filter("rol='SALDOS'").selectExpr(
            *(
                common
                + [
                    "mon_saldopredial_ord SaldoOrdinario",
                    "mon_saldopredial_coac SaldoCoactivo",
                ]
            )
        ),
        "FactSaldosPredial",
        "gold",
    )
    # LEFT + broadcast no elimina los municipios cuya categoría está pendiente.
    # Paso 6: agregar por categoria sin eliminar municipios pendientes.
    enriched = s.join(F.broadcast(dim.select("ubigeo", "categoria")), "ubigeo", "left")
    agg = enriched.groupBy("anio", "categoria").agg(
        F.sum("monto_recaudado").cast("decimal(24,2)").alias("recaudado"),
        F.sum("monto_pia").cast("decimal(24,2)").alias("pia"),
        F.sum("monto_pim").cast("decimal(24,2)").alias("pim"),
    )
    c.write(agg, "ingreso_categoria_anio", "gold", partition="anio")
    # Comparación exacta con los controles originales del pipeline previo.
    # Paso 7: conciliar los importes con referencias previamente conservadas.
    controls = list(
        csv.DictReader((BASELINE / "ControlAnualSIAF.csv").open(encoding="utf-8-sig"))
    )
    old = {int(r["Ano"]): r for r in controls}
    a = (
        c.load("FactPresupuesto", "gold")
        .groupBy("Ano")
        .agg(F.sum("PIA").alias("PIA"), F.sum("PIM").alias("PIM"))
        .collect()
    )
    c.check(
        "TODOS_LOS_ANIOS", {r["Ano"] for r in a} == set(c.config["anos_siaf"]), len(a)
    )
    b = {
        r["Ano"]: r["Recaudado"]
        for r in c.load("FactRecaudacion", "gold")
        .groupBy("Ano")
        .agg(F.sum("Recaudado").alias("Recaudado"))
        .collect()
    }
    comparisons = []
    for r in a:
        for col, v in [
            ("PIA", r["PIA"]),
            ("PIM", r["PIM"]),
            ("Recaudado", b[r["Ano"]]),
        ]:
            expected = Decimal(old[r["Ano"]][col])
            c.check(
                f'RECONCILIACION_{r["Ano"]}_{col}', v == expected, f"{v} = {expected}"
            )
            comparisons.append(
                {
                    "anio": r["Ano"],
                    "campo": col,
                    "anterior": str(expected),
                    "spark": str(v),
                    "coincide": v == expected,
                }
            )
    (c.stage / "calidad/ComparacionMonetaria.json").write_text(
        json.dumps(comparisons, indent=2), encoding="utf-8"
    )
    # Contrastar los seis importes prediales por ejercicio con las salidas previas.
    for name, cols in [
        (
            "FactPredialAnual",
            [
                "ActualOrdinaria",
                "ActualCoactiva",
                "AnteriorOrdinaria",
                "AnteriorCoactiva",
            ],
        ),
        ("FactSaldosPredial", ["SaldoOrdinario", "SaldoCoactivo"]),
    ]:
        prior = {}
        with (BASELINE / (name + ".csv")).open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                for col in cols:
                    prior[(int(r["Ano"]), col)] = prior.get(
                        (int(r["Ano"]), col), Decimal(0)
                    ) + Decimal(r[col])
        current = (
            c.load(name, "gold")
            .groupBy("Ano")
            .agg(*[F.sum(col).alias(col) for col in cols])
            .collect()
        )
        for r in current:
            for col in cols:
                c.check(
                    f'RECONCILIACION_SIS_{name}_{r["Ano"]}_{col}',
                    r[col] == prior[(r["Ano"], col)],
                    str(r[col]),
                )
    # PK/FK estrella UBIGEO y año. Parquet no impone restricciones.
    # Paso 8: comprobar PK y FK de las tablas del modelo estrella.
    for fact in [
        "FactRecaudacion",
        "FactPresupuesto",
        "FactPredialAnual",
        "FactSaldosPredial",
    ]:
        df = c.load(fact, "gold")
        c.fk(df.withColumnRenamed("UBIGEO", "ubigeo"), dim, "GOLD_" + fact)
        n = (
            df.selectExpr("Ano anio")
            .join(F.broadcast(years.selectExpr("Ano anio")), "anio", "left_anti")
            .count()
        )
        c.check("FK_ANIO_" + fact, n == 0, n)
        keys = ["Ano", "UBIGEO"] + (
            ["Mes", "SEC_EJEC", "Fuente", "Rubro", "Generica"]
            if fact == "FactRecaudacion"
            else (
                ["SEC_EJEC", "Fuente", "Rubro", "Generica"]
                if fact == "FactPresupuesto"
                else []
            )
        )
        c.unique(df, keys, "GOLD_" + fact)
    c.check("GOLD_SOLO_PARQUET", not list(c.gold.rglob("*.csv")))
    # Paso 9: registrar cantidades, observaciones y resumen de calidad.
    counts = {
        p.name: c.spark.read.parquet(str(p)).count()
        for p in c.gold.iterdir()
        if p.is_dir()
    }
    missing = dim.filter("categoria='Sin categoria identificada'").count()
    c.check("CATEGORIAS_PENDIENTES", missing == 0, missing, warning=True)
    # Cambios de categoría separados de conciliación monetaria: no deben ocultarse.
    prior = list(
        csv.DictReader((BASELINE / "DimMunicipalidad.csv").open(encoding="utf-8-sig"))
    )
    lookup = {r["UBIGEO"]: r["Categoria"] for r in prior}
    changes = [
        {
            "ubigeo": r["ubigeo"],
            "municipalidad": r["municipalidad"],
            "antes": lookup.get(r["ubigeo"], "SIN_ENTIDAD_PREVIA"),
            "ahora": r["categoria"],
        }
        for r in dim.select("ubigeo", "municipalidad", "categoria").collect()
        if lookup.get(r["ubigeo"]) != r["categoria"]
    ]
    (c.stage / "calidad/CambiosCategorias.json").write_text(
        json.dumps(changes, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    result = {
        "run": c.run,
        "estado": "DATOS_VALIDADOS",
        "motor": "PySpark " + c.spark.version,
        "anos": c.config["anos_siaf"],
        "tablasGold": counts,
        "municipalidadesSinCategoria": missing,
        "cambiosCategorias": len(changes),
        "pruebas": len(c.checks),
        "fallas": sum(x["resultado"] == "FALLA" for x in c.checks),
        "observaciones": sum(x["resultado"] == "OBSERVACION" for x in c.checks),
        "nota": "No sustituye la revisión de actualización y filtros en Power BI Desktop.",
    }
    (c.stage / "calidad/ResumenSpark.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
