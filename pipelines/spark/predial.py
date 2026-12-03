"""Extensión Medallion para los 16 indicadores prediales de 2022.

Construye nuevas tablas desde Bronze, conserva NULL y verifica contra un
perfil independiente CSV. No modifica las tablas históricas del informe.
Ejecutar con spark-submit predial.py --run ID [--publicar].
"""

import argparse
import csv
import json
import shutil
import hashlib
from decimal import Decimal
from pathlib import Path

from pyspark.sql import functions as F, types as T
from comun import ROOT, Context, session
from conceptos import role

SILVER = ["gestion_renamu_2022", "predial_siaf_2022", "predial_sismepre_2022"]
GOLD = [
    "DimGestion2022",
    "FactSiafPredial2022",
    "FactSismeprePredial2022",
    "FactPredialIntegrado2022",
]


# %% 1. Expresiones explícitas: texto, números y respuestas condicionales
def number(name):
    v = F.trim(F.col(name))
    return F.when(v.rlike(r"^[+-]?[0-9]+(\.[0-9]+)?$"), v.cast("decimal(24,2)"))


def option(flag, name, yes):
    return F.when(
        (F.trim(F.col(flag)) == "1") & F.trim(F.col(name)).isin("0", str(yes)),
        (F.trim(F.col(name)) == str(yes)).cast("int"),
    )


def conditional_count(flag, parent, name):
    value = number(name)
    informed = F.trim(F.col(flag)) == "1"
    no = informed & (F.trim(F.col(parent)) == "2")
    yes = informed & (F.trim(F.col(parent)) == "1")
    return (
        F.when(no & (value.isNull() | (value == 0)), F.lit(0))
        .when(yes & (value >= 0) & (value == F.floor(value)), value)
        .cast("long")
    )


def strict_sum(cols):
    # La suma aritmética propaga NULL. SUM agregado de Spark normalmente lo omite.
    result = F.col(cols[0])
    for name in cols[1:]:
        result = result + F.col(name)
    return result


def ratio(a, b, scale=100):
    return F.when(F.col(b) > 0, F.col(a).cast("double") / F.col(b) * scale)


# %% 2. Bronze → Silver: atributos RENAMU con fecha de referencia
def gestion(c, ano=2022, fuente=None, destino="gestion_renamu_2022"):
    if isinstance(fuente,list):
        from renamu_antiguo import leer_spark
        raw=leer_spark(c,fuente,ano)
    else:raw = c.read(fuente or c.config["renamu"])
    equipos = list(range(1, 10)) + ([10] if "P13A_10" in raw.columns else [])
    staff = number("P32_2_T")
    valid_staff = (
        (F.trim(F.col("VFI_P32")) == "1")
        & (F.trim(F.col("P32")) == "1")
        & (staff >= 0)
        & (staff == F.floor(staff))
        & (staff == number("P32_2_M") + number("P32_2_H"))
    )
    df = raw.select(
        F.lpad(F.trim("Ubigeo"), 6, "0").alias("UBIGEO"),
        "Departamento",
        "Provincia",
        "Distrito",
        F.col("Tipomuni").alias("TipoMunicipal"),
        F.lit(ano).alias("AnoReferencia"),
        F.to_date(F.lit(f"{ano}-03-31")).alias("FechaPersonal"),
        option("VFI_P17", "P17_7", 7).alias("SistemaRentas"),
        option("VFI_P31", "P31_3", 3).alias("PagoWeb"),
        option("VFI_P22", "P22_AT2", 2).alias("AsistenciaTributaria"),
        option("VFI_P22", "P22_AT3", 3).alias("AsistenciaCatastro"),
        F.when(
            (F.trim(F.col("VFI_P33")) == "1")
            & F.trim(F.col("P33A")).isin("1", "2", "3"),
            F.col("P33A").cast("int"),
        ).alias("AreaCoactiva"),
        F.coalesce(
            (F.trim(F.col("VFI_P32")) == "1") & (F.trim(F.col("P32")) == "2"),
            F.lit(False),
        ).alias("SinPersonal"),
        F.when(valid_staff, staff).cast("long").alias("PersonalTributario"),
        F.when(F.trim(F.col("VFI_P19")) == "1", number("P19M_T")).alias(
            "PersonalTotalDeclarado"
        ),
        *[option("VFI_P31", f"P31_{i}", i).alias(f"Canal{i}") for i in range(1, 5)],
        (option("VFI_P31", "P31_6", 6) if "P31_6" in raw.columns else F.lit(None).cast('int')).alias('CanalBilleteraDigital'),
        *[
            (F.when((F.trim('VFI_P13')=='1') & (number(f'P13A_{i}')>=0) & (number(f'P13A_{i}')==F.floor(number(f'P13A_{i}'))),number(f'P13A_{i}')).cast('long')
             if ano<=2020 else conditional_count("VFI_P13", f"P13_{i}", f"P13A_{i}")).alias(f"Equipos{i}")
            for i in equipos
        ],
        conditional_count("VFI_P14", "P14", "P14A_1").alias("ComputadorasInternet"),
        "_source_file",
        "_ingest_ts",
    )
    df = (
        df.withColumn("Canales", strict_sum([f"Canal{i}" for i in range(1, 5)]))
        .withColumn(
            "ComputadorasOperativas", strict_sum([f"Equipos{i}" for i in equipos])
        )
        .withColumn(
            "ConflictoPersonal",
            F.coalesce(
                F.col("PersonalTributario") > F.col("PersonalTotalDeclarado"),
                F.lit(False),
            ),
        )
        .withColumn(
            "PersonalTotal",
            F.when(~F.col("ConflictoPersonal"), F.col("PersonalTotalDeclarado")),
        )
        .withColumn(
            "ConectividadBruta", ratio("ComputadorasInternet", "ComputadorasOperativas")
        )
        .withColumn(
            "Conectividad",
            F.when(
                F.col("ConectividadBruta").between(0, 100), F.col("ConectividadBruta")
            ),
        )
        .withColumn(
            "GrupoConectividad",
            F.when(F.col("Conectividad") == 100, "COMPLETA").when(
                F.col("Conectividad") < 100, "PARCIAL"
            ),
        )
        .withColumn("PesoPersonal", ratio("PersonalTributario", "PersonalTotal"))
    )
    c.unique(df, ["UBIGEO"], f"GESTION_RENAMU{ano}")
    if destino:
        c.write(df, destino)
    return df


# %% 3. Bronze → Silver: predial SIAF con clasificadores conservados
def siaf(c):
    raw = c.read("SIAF/2022-Ingreso.csv").filter(
        "NIVEL_GOBIERNO='M' AND EJECUTORA_NOMBRE LIKE 'MUNICIPALIDAD %' AND ESPECIFICA_NOMBRE='PREDIAL'"
    )
    expected = (
        (F.trim(F.col("GENERICA")) == "1")
        & (F.trim(F.col("SUBGENERICA")) == "2")
        & (F.trim(F.col("SUBGENERICA_DET")) == "1")
        & (F.trim(F.col("ESPECIFICA")) == "1")
    )
    c.check("PREDIAL_CLASIFICADOR", raw.filter(~expected).count() == 0)
    detail = raw.filter(expected).select(
        F.concat(
            *[
                F.lpad(F.trim(k), 2, "0")
                for k in [
                    "DEPARTAMENTO_EJECUTORA",
                    "PROVINCIA_EJECUTORA",
                    "DISTRITO_EJECUTORA",
                ]
            ]
        ).alias("UBIGEO"),
        F.trim("SEC_EJEC").alias("SEC_EJEC"),
        number("MONTO_PIM").alias("PIM"),
        number("MONTO_RECAUDADO").alias("Caja"),
        F.col("ESPECIFICA_DET").alias("Detalle"),
        "_source_file",
    )
    df = (
        detail.groupBy("UBIGEO")
        .agg(
            F.when(F.count("PIM") == F.count("*"), F.sum("PIM"))
            .cast("decimal(24,2)")
            .alias("PIM"),
            F.when(F.count("Caja") == F.count("*"), F.sum("Caja"))
            .cast("decimal(24,2)")
            .alias("Caja"),
            F.count("*").alias("FilasOrigen"),
            F.sort_array(F.collect_set("SEC_EJEC")).alias("Ejecutoras"),
            F.sort_array(F.collect_set("Detalle")).alias("DetallesPredial"),
            F.first("_source_file").alias("_source_file"),
        )
        .withColumn("Ano", F.lit(2022))
        .persist()
    )
    c.unique(df, ["UBIGEO", "Ano"], "PREDIAL_SIAF2022")
    c.check(
        "PREDIAL_SIAF_UBIGEO", df.filter("UBIGEO NOT RLIKE '^[0-9]{6}$'").count() == 0
    )
    c.check(
        "PREDIAL_SIAF_MONTOS", df.filter("PIM IS NULL OR Caja IS NULL").count() == 0
    )
    c.write(df, "predial_siaf_2022")
    df.unpersist()


# %% 4. Bronze → Silver: cortes independientes de emisión, recaudación y saldos
def sismepre(c):
    forms = c.read("SISMEPRE/rentas_formulario.csv").select(
        "ANO_APLICACION", "PERIODO", "FORMULARIO_ID", "TITULO"
    )
    c.unique(
        forms, ["ANO_APLICACION", "PERIODO", "FORMULARIO_ID"], "PREDIAL_FORMULARIOS"
    )
    forms = forms.withColumn("Rol", F.udf(role, T.StringType())("TITULO"))
    raw = c.read("SISMEPRE/rentas_esat_estadistica_atm.csv").filter(
        "ANO_ESTADISTICA='2022'"
    )
    joined = raw.join(
        F.broadcast(forms), ["ANO_APLICACION", "PERIODO", "FORMULARIO_ID"], "left"
    )
    annual = joined.filter(
        "MES_ESTADISTICA='13' AND Rol IN ('RECAUDACION','EMISION','SALDOS') AND upper(TITULO) NOT LIKE '%ARBITRIOS%'"
    )
    fields = {
        "RECAUDACION": {
            "MON_RECAUDACTUAL_ORDIN": "ActualOrdinaria",
            "MON_RECAUDACTUAL_COAC": "ActualCoactiva",
            "MON_RECAUDANTER_ORDI": "AnteriorOrdinaria",
            "MON_RECAUDANTER_COAC": "AnteriorCoactiva",
        },
        "EMISION": {
            "MON_EMISIONPREDIAL_AFECTO": "Emision",
            "NUM_EMISIONPREDIAL_AFECTO": "Afectos",
        },
        "SALDOS": {
            "MON_SALDOPREDIAL_ORD": "SaldoOrdinario",
            "MON_SALDOPREDIAL_COAC": "SaldoCoactivo",
        },
    }
    result = None
    cuts = {}
    for kind, mapping in fields.items():
        eligible = annual.filter(F.col("Rol") == kind)
        app = eligible.select(F.max(F.col("ANO_APLICACION").cast("int"))).first()[0]
        c.check(
            "PREDIAL_ANUAL_" + kind,
            app is not None,
            "Falta resumen anual; no imputar otro corte",
        )
        eligible = eligible.filter(F.col("ANO_APLICACION").cast("int") == app)
        period = eligible.select(F.max(F.col("PERIODO").cast("int"))).first()[0]
        chosen = eligible.filter(F.col("PERIODO").cast("int") == period)
        cuts[kind] = {
            "aplicacion": app,
            "periodo": period,
            "formularios": [
                r[0] for r in chosen.select("FORMULARIO_ID").distinct().collect()
            ],
        }
        clean = chosen.select(
            F.lpad(F.trim("UBIGEO"), 6, "0").alias("UBIGEO"),
            *[number(k).alias(v) for k, v in mapping.items()],
        )
        # Detectar conflictos en el corte antes de resolver repeticiones idénticas.
        cols = list(mapping.values())
        grouped = clean.groupBy("UBIGEO").agg(
            F.countDistinct(
                F.to_json(F.struct(*cols), {"ignoreNullFields": "false"})
            ).alias("Variantes"),
            *[F.first(v, ignorenulls=False).alias(v) for v in cols],
        )
        c.check(
            "PREDIAL_CONFLICTOS_" + kind, grouped.filter("Variantes>1").count() == 0
        )
        grouped = (
            grouped.drop("Variantes")
            .withColumn("Aplicacion" + kind, F.lit(app))
            .withColumn("Periodo" + kind, F.lit(period))
        )
        result = grouped if result is None else result.join(grouped, "UBIGEO", "full")
    result = result.withColumn("Ano", F.lit(2022))
    c.unique(result, ["Ano", "UBIGEO"], "PREDIAL_SIS2022")
    c.write(result, "predial_sismepre_2022")
    (c.stage / "calidad/CortesPredial.json").write_text(
        json.dumps(cuts, indent=2), encoding="utf-8"
    )


def silver(c):
    gestion(c)
    siaf(c)
    sismepre(c)


# %% 5. Silver → Gold: universo integrado y elegibilidad municipal
def calcular_integrado(ren, sa, si, dim, ano=2022):
    df = (
        ren.join(sa.drop("Ano", "_source_file"), "UBIGEO", "left")
        .join(si.drop("Ano"), "UBIGEO", "left")
        .join(dim, "UBIGEO", "left")
    )
    df = (
        df.withColumn("Ano", F.lit(ano))
        .withColumn("CobranzaActual", strict_sum(["ActualOrdinaria", "ActualCoactiva"]))
        .withColumn(
            "CobranzaAnterior", strict_sum(["AnteriorOrdinaria", "AnteriorCoactiva"])
        )
        .withColumn("Coactiva", strict_sum(["ActualCoactiva", "AnteriorCoactiva"]))
        .withColumn("Saldo", strict_sum(["SaldoOrdinario", "SaldoCoactivo"]))
        .withColumn("OrdinariaActual", F.col("ActualOrdinaria"))
        .withColumn("Ejecucion", ratio("Caja", "PIM"))
        .withColumn("CobroEmisionInicial", ratio("CobranzaActual", "Emision"))
        .withColumn("Carga", ratio("Afectos", "PersonalTributario", 1))
        .withColumn("TotalCobranza", strict_sum(["CobranzaActual", "CobranzaAnterior"]))
        .withColumn("DiferenciaFuentes", F.col("Caja") - F.col("TotalCobranza"))
    )
    for name, expr in {
        "I01": F.col("Ejecucion") - F.col("CobroEmisionInicial"),
        "I02": ratio("PIM", "Emision"),
        "I03": ratio("Caja", "Afectos", 1),
        "I04": ratio("PIM", "Afectos", 1),
        "I05": ratio("DiferenciaFuentes", "Caja"),
        "I07": ratio("OrdinariaActual", "Caja"),
        "I08": ratio("Saldo", "Caja", 1),
        "I09": ratio("CobranzaAnterior", "Caja"),
        "I10": ratio("Coactiva", "TotalCobranza"),
    }.items():
        df = df.withColumn(name, expr)
    df = df.withColumn(
        "ElegibleBasico", F.col("I01").isNotNull() & F.col("SistemaRentas").isNotNull()
    )
    ok = lambda k: F.col(k).isNotNull()
    positive = lambda k: ok(k) & (F.col(k) > 0)
    rules = {
        1: ok("I01"),
        2: ok("I02"),
        3: ok("I03"),
        4: ok("I04"),
        5: ok("I05") & ok("SistemaRentas"),
        6: ok("I01") & ok("PagoWeb"),
        7: ok("I07") & ok("Canales"),
        8: ok("I08") & ok("AreaCoactiva"),
        9: ok("I09") & ok("AreaCoactiva"),
        10: ok("I10") & ok("AreaCoactiva") & positive("Caja"),
        11: ok("CobroEmisionInicial") & ok("Carga") & positive("Caja"),
        12: ok("CobroEmisionInicial") & ok("Conectividad") & positive("Caja"),
        13: F.col("ElegibleBasico"),
        14: F.col("ElegibleBasico"),
        15: ok("I01") & ok("AsistenciaTributaria"),
        16: ok("CobroEmisionInicial")
        & ok("PesoPersonal")
        & positive("PersonalTributario"),
    }
    for i, condition in rules.items():
        df = df.withColumn(f"Elegible{i:02}", F.coalesce(condition, F.lit(False)))
    df = df.withColumn(
        "RevisarCobroMayorEmision",
        F.coalesce(F.col("CobroEmisionInicial") > 100, F.lit(False)),
    ).withColumn(
        "MotivoNoBasico",
        F.concat_ws(
            ";",
            F.when(F.col("Caja").isNull(), "SIN_CAJA_SIAF"),
            F.when(F.col("PIM").isNull(), "SIN_PIM"),
            F.when(F.col("PIM") <= 0, "PIM_NO_POSITIVO"),
            F.when(F.col("Emision").isNull(), "SIN_EMISION"),
            F.when(F.col("Emision") <= 0, "EMISION_NO_POSITIVA"),
            F.when(F.col("CobranzaActual").isNull(), "SIN_COBRANZA_ACTUAL"),
            F.when(F.col("SistemaRentas").isNull(), "SIN_RESPUESTA_RENTAS"),
        ),
    )
    return df


def gold(c):
    ren = c.load("gestion_renamu_2022")
    sa = c.load("predial_siaf_2022")
    si = c.load("predial_sismepre_2022")
    # No unir SEC_EJEC como si fuera equivalente a UBIGEO.
    dim_path = c.silver / "dim_municipalidad"
    if not dim_path.exists():
        dim_path = ROOT / "medallion/silver/dim_municipalidad"
    dim = c.spark.read.parquet(str(dim_path)).selectExpr(
        "ubigeo UBIGEO", "categoria Categoria", "estado_categoria EstadoCategoria"
    )
    c.unique(dim, ["UBIGEO"], "PREDIAL_DIM_REFERENCIA")
    df = calcular_integrado(ren, sa, si, dim, 2022)
    c.unique(df, ["Ano", "UBIGEO"], "PREDIAL_INTEGRADO2022")
    c.check("PREDIAL_UNIVERSO_CONSERVADO", df.count() == ren.count())
    c.write(ren.join(dim, "UBIGEO", "left"), "DimGestion2022", "gold")
    c.write(sa, "FactSiafPredial2022", "gold")
    c.write(si, "FactSismeprePredial2022", "gold")
    c.write(df, "FactPredialIntegrado2022", "gold")


# %% 6. Prueba independiente de los Parquet contra los originales perfilados
def verify(c, published=False):
    root_gold = ROOT / "medallion/gold" if published else c.gold
    root_silver = ROOT / "medallion/silver" if published else c.silver
    table_counts = {}
    for table in GOLD:
        frame = c.spark.read.parquet(str(root_gold / table))
        table_counts[table] = frame.count()
        assert frame.select("UBIGEO").distinct().count() == table_counts[table], table
        assert (
            frame.filter("UBIGEO IS NULL OR UBIGEO NOT RLIKE '^[0-9]{6}$'").count() == 0
        ), table
    for source, target in [
        ("predial_siaf_2022", "FactSiafPredial2022"),
        ("predial_sismepre_2022", "FactSismeprePredial2022"),
    ]:
        a = c.spark.read.parquet(str(root_silver / source))
        b = c.spark.read.parquet(str(root_gold / target)).select(*a.columns)
        assert a.exceptAll(b).count() == b.exceptAll(a).count() == 0, target
    path = (
        ROOT / "medallion/gold/FactPredialIntegrado2022"
        if published
        else c.gold / "FactPredialIntegrado2022"
    )
    actual = {
        r["UBIGEO"]: r.asDict() for r in c.spark.read.parquet(str(path)).collect()
    }
    reference_path = ROOT / "calidad/indicadores/propuesta_predial_2022/Perfiles.csv"
    with reference_path.open(encoding="utf-8-sig", newline="") as f:
        reference = {r["UBIGEO"]: r for r in csv.DictReader(f)}
    assert set(actual) == set(reference), "Universo distinto al perfil independiente"
    numeric = [
        "SistemaRentas",
        "PagoWeb",
        "AsistenciaTributaria",
        "AreaCoactiva",
        "Canales",
        "PersonalTributario",
        "PersonalTotal",
        "ComputadorasOperativas",
        "ComputadorasInternet",
        "Conectividad",
        "PesoPersonal",
        "PIM",
        "Caja",
        "Emision",
        "Afectos",
        "CobranzaActual",
        "CobranzaAnterior",
        "OrdinariaActual",
        "Coactiva",
        "Saldo",
        "Ejecucion",
        "CobroEmisionInicial",
        "Carga",
        "I01",
        "I02",
        "I03",
        "I04",
        "I05",
        "I07",
        "I08",
        "I09",
        "I10",
    ]
    compared = 0
    for ub, expected in reference.items():
        got = actual[ub]
        for k in numeric:
            a, b = got[k], expected[k]
            if b == "":
                assert a is None, (ub, k, a, "esperado NULL")
            else:
                assert a is not None and abs(Decimal(str(a)) - Decimal(b)) <= Decimal(
                    "0.00001"
                ), (ub, k, a, b)
            compared += 1
        for i in range(1, 17):
            assert got[f"Elegible{i:02}"] == (expected[f"Elegible{i:02}"] == "True"), (
                ub,
                i,
            )
            compared += 1
    counts = {
        str(i): sum(r[f"Elegible{i:02}"] for r in actual.values()) for i in range(1, 17)
    }
    result = {
        "run": c.run,
        "estado": "CORRECTO",
        "publicado": published,
        "municipalidades": len(actual),
        "comparaciones_celda": compared,
        "elegibles": counts,
        "observaciones_personal": sum(r["ConflictoPersonal"] for r in actual.values()),
        "revisar_cobro_emision": sum(
            r["RevisarCobroMayorEmision"] for r in actual.values()
        ),
        "tablasGold": table_counts,
        "perfilSHA256": hashlib.sha256(reference_path.read_bytes()).hexdigest(),
    }
    (c.stage / "calidad/PruebasPredial.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, indent=2), flush=True)
    return result


# %% 7. Publicación aditiva y reversible de las siete tablas nuevas
def publish(c):
    verify(c)
    backup = c.stage / "recuperacion_predial"
    assert not backup.exists(), "Hay una publicación interrumpida; revisar recuperación"
    backup.mkdir()
    moved = []
    old = []
    try:
        for layer, names in [("silver", SILVER), ("gold", GOLD)]:
            for name in names:
                dest = ROOT / "medallion" / layer / name
                source = c.stage / layer / name
                assert dest.resolve().parent == (ROOT / "medallion" / layer).resolve()
                saved = backup / layer / name
                if dest.exists():
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dest), str(saved))
                    old.append((dest, saved))
                shutil.move(str(source), str(dest))
                moved.append((dest, source))
        result = verify(c, published=True)
    except Exception:
        for dest, source in reversed(moved):
            shutil.move(str(dest), str(source))
        for dest, saved in reversed(old):
            shutil.move(str(saved), str(dest))
        raise
    meta = {
        "run": c.run,
        "estado": "PUBLICADO_LOCAL",
        "tipo": "EXTENSION_PREDIAL_2022",
        "silver": SILVER,
        "gold": GOLD,
        "nota": "No sustituye ultima_ejecucion histórica ni sus tablas. Power BI pendiente de conexión.",
    }
    (c.stage / "estado_predial.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    (ROOT / "medallion/ultima_extension_predial.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    out = ROOT / "calidad/predial"
    out.mkdir(exist_ok=True)
    (out / "PruebasPredial.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    # Si no había versiones anteriores, la carpeta de recuperación queda vacía.
    if not old:
        backup.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--publicar", action="store_true")
    parser.add_argument("--solo-verificar", action="store_true")
    parser.add_argument("--solo-publicar", action="store_true")
    parser.add_argument("--solo-oro", action="store_true")
    args = parser.parse_args()
    assert (
        args.run.replace("-", "").replace("_", "").isalnum()
    ), "Identificador inválido"
    stage = ROOT / "medallion/ejecuciones" / args.run
    stage.mkdir(exist_ok=True)
    catalog = stage / "catalogo_esquemas.json"
    if not catalog.exists():
        current = json.loads((ROOT / "medallion/ultima_ejecucion.json").read_text())
        candidates = [
            p.parent
            for p in (ROOT / "medallion/ejecuciones").glob("*/estado.json")
            if json.loads(p.read_text()).get("run") == current["run"]
        ]
        assert len(candidates) == 1, "No se pudo resolver catálogo vigente"
        shutil.copy2(candidates[0] / "catalogo_esquemas.json", catalog)
    spark = session()
    c = Context(spark, args.run, read_only=args.solo_verificar)
    (stage / "calidad").mkdir(exist_ok=True)
    checks = stage / "calidad/ControlesSpark.json"
    if checks.exists():
        c.checks = json.loads(checks.read_text())
    try:
        if args.solo_verificar:
            assert (
                json.loads(
                    (ROOT / "medallion/ultima_extension_predial.json").read_text()
                )["run"]
                == args.run
            ), "No es la extensión vigente"
            verify(c, published=True)
        elif args.solo_publicar:
            assert not (
                stage / "estado_predial.json"
            ).exists(), "Extensión ya publicada"
            publish(c)
        elif args.solo_oro:
            assert not (
                stage / "estado_predial.json"
            ).exists(), "Usar identificador nuevo para reconstruir"
            assert all(
                (c.silver / name).exists() for name in SILVER
            ), "Faltan tablas Silver"
            gold(c)
            verify(c)
        else:
            assert not (
                stage / "estado_predial.json"
            ).exists(), "Usar identificador nuevo para reconstruir"
            silver(c)
            gold(c)
            verify(c)
            if args.publicar:
                publish(c)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
