"""Bronze → Silver: CSV con StructType, limpieza SQL y estrella por UBIGEO.

No lee los CSV derivados de municipalidades/integracion. Las relaciones de
categorías se regeneran a partir del original y de nombres de las fuentes.
"""

from pathlib import Path
import json
import re
import unicodedata
from pyspark.sql import functions as F, types as T, Window
from pyspark import StorageLevel
from comun import ROOT


# %% 1. Preparar nombres para comparar municipalidades
def normalizar(text):
    """Estandariza el nombre sin decidir por si sola la identidad municipal."""
    t = (text or "").upper().strip()
    if t == "MUNICIPALIDAD METROPOLITANA DE LIMA":
        t = "MP LIMA CERCADO"
    t = "".join(
        c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn"
    )
    t = t.replace("MUNICIPALIDAD DISTRITAL", "MD").replace(
        "MUNICIPALIDAD PROVINCIAL", "MP"
    )
    t = re.sub(r"M\s*\.\s*D\s*\.?", "MD", t)
    t = re.sub(r"M\s*\.\s*P\s*\.?", "MP", t)
    t = re.sub(r"[^A-Z0-9 ]", " ", t)
    t = re.sub(r"\b(DE|DEL)\b", " ", t)
    return " ".join(t.split())


# %% 2. Construir auditoria desde los manifiestos Bronze
def auditoria(c, manifiesto=None):
    # Los manifiestos antiguos no contienen duración/estado por archivo: null,
    # nunca tiempos inventados. Spark interpreta arrays JSON con multiLine.
    """Lee manifiestos con esquema explicito y guarda la auditoria Parquet."""
    schema = T.StructType(
        [
            T.StructField(n, t, True)
            for n, t in [
                ("Fuente", T.StringType()),
                ("Bronze", T.StringType()),
                ("ArchivoBronze", T.StringType()),
                ("SHA256", T.StringType()),
                ("Bytes", T.LongType()),
                ("CargaUTC", T.StringType()),
                ("Segundos", T.DoubleType()),
                ("Estado", T.StringType()),
                ("Errores", T.StringType()),
                ("Tipo", T.StringType()),
                ("SeleccionadoSilver", T.BooleanType()),
            ]
        ]
    )
    df = (
        c.spark.read.schema(schema)
        .option("multiLine", True)
        .json(str(manifiesto or ROOT / "medallion/bronze/manifiestos/*.json"))
        .withColumn("manifiesto", F.input_file_name())
    )
    df.createOrReplaceTempView("manifiestos_raw")
    audit = c.spark.sql(
        """SELECT Fuente fuente, coalesce(Bronze,ArchivoBronze) archivo_bronze,SHA256 sha256,Bytes bytes,
        to_timestamp(CargaUTC) carga_utc,Segundos segundos,Estado estado,Errores errores,
        CASE WHEN Segundos IS NULL THEN 'NO_REGISTRADO_EN_MANIFIESTO_ANTIGUO' ELSE 'MEDIDO_INGESTA' END origen_tiempo,
        CASE WHEN replace(coalesce(Bronze,ArchivoBronze), '\\\\', '/') LIKE '%/integracion/%' THEN 'DERIVADO_HEREDADO_NO_UTILIZADO' ELSE 'ORIGINAL' END tipo,
        manifiesto FROM manifiestos_raw"""
    )
    relocation = ROOT / "medallion/reubicaciones_historicas.json"
    mappings = (
        {
            r["ruta_original"]: r["ruta_actual"]
            for r in json.loads(relocation.read_text())
        }
        if relocation.exists()
        else {}
    )

    def resolve_path(p):
        if p is None:
            return None
        normalized = p.replace("\\", "/")
        return mappings.get(normalized, normalized)

    audit = audit.withColumn(
        "ruta_actual", F.udf(resolve_path, T.StringType())("archivo_bronze")
    )
    c.write(audit, "auditoria")


# %% 3. Leer SIAF y preparar hechos municipales
def siaf(c):
    """Procesa un ejercicio por vez y conserva detalle e importes de origen."""
    # SIAF: recuperar controles de particiones terminadas, si se reanuda.
    saved = c.stage / "calidad/ControlAnualSpark.json"
    controls = json.loads(saved.read_text()) if saved.exists() else []
    for year in c.config["anos_siaf"]:
        # Control guardado solo después de terminar la escritura de la partición.
        if (
            any(r["anio"] == year for r in controls)
            and (c.silver / "fact_siaf" / f"anio={year}").exists()
        ):
            print("[SIAF] partición validada reutilizada", year, flush=True)
            continue
        rel = "SIAF/" + c.config["versiones_siaf"].get(str(year), f"{year}-Ingreso.csv")
        # Filtrar el universo municipal antes de convertir y agregar.
        raw = c.read(rel).filter(
            "NIVEL_GOBIERNO_NOMBRE='GOBIERNOS LOCALES' AND EJECUTORA_NOMBRE LIKE 'MUNICIPALIDAD %'"
        )
        raw.createOrReplaceTempView("siaf_raw")
        # Declarar cada conversion; los identificadores siguen siendo texto.
        columns = []
        for n in c.catalog[rel]["columnas"]:
            alias = {"ANO_DOC": "anio", "MES_DOC": "mes"}.get(n, n.lower())
            typ = (
                "INT"
                if n in ["ANO_DOC", "MES_DOC"]
                else (
                    "DECIMAL(24,2)"
                    if n in ["MONTO_PIA", "MONTO_PIM", "MONTO_RECAUDADO"]
                    else "STRING"
                )
            )
            columns.append(f"CAST(trim(`{n}`) AS {typ}) `{alias}`")
        df = c.spark.sql(
            "SELECT "
            + ",".join(columns)
            + ", concat(lpad(trim(DEPARTAMENTO_EJECUTORA),2,'0'),lpad(trim(PROVINCIA_EJECUTORA),2,'0'),lpad(trim(DISTRITO_EJECUTORA),2,'0')) ubigeo,_source_file,_ingest_ts FROM siaf_raw"
        ).persist(StorageLevel.MEMORY_AND_DISK)
        # Medir filas y montos antes de escribir; no imputar importes.
        stats = (
            df.agg(
                F.count("*").alias("filas"),
                F.sum("monto_pia").alias("pia"),
                F.sum("monto_pim").alias("pim"),
                F.sum("monto_recaudado").alias("recaudado"),
                F.max("mes").alias("mes_corte"),
            )
            .first()
            .asDict()
        )
        bad = df.filter(
            f"anio IS NULL OR anio <> {year} OR mes IS NULL OR mes NOT BETWEEN 1 AND 12 OR ubigeo NOT RLIKE '^[0-9]{{6}}$' OR sec_ejec IS NULL OR monto_pia IS NULL OR monto_pim IS NULL OR monto_recaudado IS NULL"
        ).count()
        c.check(f"SIAF_{year}_CLAVES_MONTOS", bad == 0, bad)
        fields = [x for x in df.columns if not x.startswith("_")]
        distinct = (
            df.select(
                F.sha2(F.to_json(F.struct(*[F.col(x) for x in fields])), 256).alias(
                    "hash"
                )
            )
            .distinct()
            .count()
        )
        c.check(
            f"SIAF_{year}_DUPLICADOS",
            distinct == stats["filas"],
            stats["filas"] - distinct,
        )
        if year == 2021:
            df.printSchema()
            df.select("anio", "mes", "ubigeo", "monto_recaudado").show(5, False)
        # Cada ejercicio se conserva como partición; no se suma PIM entre años.
        (
            df.repartition(2)
            .write.mode("overwrite")
            .option("partitionOverwriteMode", "dynamic")
            .partitionBy("anio")
            .parquet(str(c.silver / "fact_siaf"))
        )
        controls.append({"anio": year, **stats})
        df.unpersist()
        print("[SIAF]", year, stats, flush=True)
        (c.stage / "calidad/ControlAnualSpark.json").write_text(
            json.dumps(controls, default=str, indent=2), encoding="utf-8"
        )


# %% 4. Construir dimension y trazabilidad de categorias
def dimension(c):
    """Une identidades por UBIGEO y acepta solo categorias con respaldo univoco."""
    s = c.load("fact_siaf")
    names = s.select(
        "ubigeo",
        "sec_ejec",
        F.col("ejecutora_nombre").alias("municipalidad"),
        F.col("departamento_ejecutora_nombre").alias("departamento"),
        F.col("provincia_ejecutora_nombre").alias("provincia"),
        F.col("distrito_ejecutora_nombre").alias("distrito"),
        "anio",
    ).distinct()
    sis = c.read("SISMEPRE/rentas_esat_estadistica_atm.csv")
    sn = sis.select(
        F.lpad(F.trim("UBIGEO"), 6, "0").alias("ubigeo"),
        F.col("SEC_EJEC").alias("sec_ejec"),
        F.col("MUNICIPALIDAD_NOMBRE").alias("municipalidad"),
        F.col("DEPARTAMENTO_NOMBRE").alias("departamento"),
        F.col("PROVINCIA_NOMBRE").alias("provincia"),
        F.col("DISTRITO_NOMBRE").alias("distrito"),
        F.col("ANO_ESTADISTICA").cast("int").alias("anio"),
    ).distinct()
    allnames = names.unionByName(sn).persist(StorageLevel.DISK_ONLY)
    c.check(
        "UBIGEO_NOMBRES",
        allnames.filter("ubigeo IS NULL OR ubigeo NOT RLIKE '^[0-9]{6}$'").count() == 0,
    )
    ren = c.read(c.config["renamu"]).select(
        F.lpad(F.trim("Ubigeo"), 6, "0").alias("ubigeo"),
        F.col("Departamento").alias("departamento"),
        F.col("Provincia").alias("provincia"),
        F.col("Distrito").alias("distrito"),
        F.col("Tipomuni").alias("tipo_municipal_codigo"),
    )
    c.unique(ren, ["ubigeo"], "RENAMU2022")
    c.write(ren, "renamu_identificacion_2022")
    w = Window.partitionBy("ubigeo").orderBy(
        F.desc("anio"), F.asc("sec_ejec"), F.asc("municipalidad")
    )
    dim = allnames.withColumn("rn", F.row_number().over(w)).filter("rn=1").drop("rn")
    # RENAMU completa el universo territorial; no inventar nombres de variables Pxx.
    extra = ren.join(dim.select("ubigeo"), "ubigeo", "left_anti").select(
        "ubigeo",
        F.lit(None).cast("string").alias("sec_ejec"),
        F.concat(F.lit("MUNICIPALIDAD DE "), F.col("distrito")).alias("municipalidad"),
        "departamento",
        "provincia",
        "distrito",
        F.lit(2022).alias("anio"),
    )
    dim = dim.unionByName(extra)
    norm = F.udf(normalizar, T.StringType())
    aliases = (
        allnames.select("ubigeo", "municipalidad")
        .distinct()
        .withColumn("nombre_clave", norm("municipalidad"))
    )
    # Nombres provinciales con sufijo separado por guion: equivalencia explícita
    # del mismo registro, sin coincidencias difusas ni uso del orden de filas.
    short = (
        allnames.filter(
            "municipalidad LIKE 'MUNICIPALIDAD PROVINCIAL%' AND municipalidad LIKE '%-%'"
        )
        .select(
            "ubigeo", F.split("municipalidad", "-").getItem(0).alias("municipalidad")
        )
        .withColumn("nombre_clave", norm("municipalidad"))
    )
    aliases = aliases.unionByName(short).select("ubigeo", "nombre_clave").distinct()
    # Categorias: conservar la fila original para poder justificar cada cruce.
    cats = c.read(c.config["categorias"]).select("Municipalidad", "Categoria")
    # Un CSV pequeño y multiline=True tiene una partición; zipWithIndex conserva
    # el número de registro para la trazabilidad (cabecera = fila 1).
    schema = T.StructType(
        list(cats.schema.fields) + [T.StructField("fila_origen", T.LongType(), False)]
    )
    cats = c.spark.createDataFrame(
        cats.rdd.zipWithIndex().map(lambda x: tuple(x[0]) + (x[1] + 2,)), schema
    ).withColumn("nombre_clave", norm("Municipalidad"))
    c.check(
        "LETRAS_CATEGORIA",
        cats.filter("Categoria IS NULL OR Categoria NOT RLIKE '^[A-G]$'").count() == 0,
    )
    cg = cats.groupBy("nombre_clave").agg(
        F.countDistinct("Categoria").alias("n_categorias")
    )
    ag = aliases.groupBy("nombre_clave").agg(
        F.countDistinct("ubigeo").alias("n_candidatos")
    )
    candidates = (
        cats.join(cg, "nombre_clave")
        .join(aliases, "nombre_clave", "left")
        .join(ag, "nombre_clave", "left")
        .withColumn("n_candidatos", F.coalesce("n_candidatos", F.lit(0)))
    )
    candidates = candidates.withColumn(
        "estado",
        F.when(F.col("n_candidatos") == 0, "SIN_COINCIDENCIA")
        .when(F.col("n_categorias") > 1, "CATEGORIA_AMBIGUA")
        .when(F.col("n_candidatos") > 1, "IDENTIDAD_AMBIGUA_CATEGORIA_COMUN")
        .otherwise("COINCIDENCIA_UNIVOCA"),
    )
    c.write(candidates, "trazabilidad_categorias")
    # Solo una identidad y una categoría por nombre pueden proponer una letra.
    # Aceptar solo propuestas con una identidad y una categoria por nombre.
    accepted = (
        candidates.filter("estado='COINCIDENCIA_UNIVOCA'")
        .groupBy("ubigeo")
        .agg(
            F.countDistinct("Categoria").alias("n_propuestas"),
            F.min("Categoria").alias("categoria_propuesta"),
            F.concat_ws("|", F.sort_array(F.collect_set("fila_origen"))).alias(
                "filas_categoria_origen"
            ),
        )
    )
    flagged = (
        candidates.filter("ubigeo IS NOT NULL")
        .groupBy("ubigeo")
        .agg(
            F.max(
                F.when(
                    F.col("estado") == "IDENTIDAD_AMBIGUA_CATEGORIA_COMUN", 1
                ).otherwise(0)
            ).alias("identidad_ambigua")
        )
    )
    dim = (
        dim.join(F.broadcast(accepted), "ubigeo", "left")
        .join(F.broadcast(flagged), "ubigeo", "left")
        .withColumn(
            "categoria",
            F.when(F.col("n_propuestas") == 1, F.col("categoria_propuesta")).otherwise(
                F.lit("Sin categoria identificada")
            ),
        )
        .withColumn(
            "estado_categoria",
            F.when(F.col("n_propuestas") == 1, "COINCIDENCIA_UNIVOCA")
            .when(F.col("n_propuestas") > 1, "CONFLICTO_ENTRE_NOMBRES")
            .when(F.col("identidad_ambigua") == 1, "IDENTIDAD_AMBIGUA_CATEGORIA_COMUN")
            .otherwise("SIN_CATEGORIA_ASIGNADA"),
        )
        .drop("n_propuestas", "categoria_propuesta", "identidad_ambigua")
    )
    dim = dim.join(
        F.broadcast(
            ren.select("ubigeo").withColumn("presente_renamu_2022", F.lit("SI"))
        ),
        "ubigeo",
        "left",
    ).fillna({"presente_renamu_2022": "NO"})
    c.unique(dim, ["ubigeo"], "DIM_MUNICIPALIDAD")
    c.write(dim, "dim_municipalidad")
    c.write(
        candidates.filter("estado<>'COINCIDENCIA_UNIVOCA'"), "candidatos_pendientes"
    )
    c.write(
        dim.filter("categoria='Sin categoria identificada'"),
        "municipalidades_sin_categoria",
    )
    c.fk(s, dim, "SIAF")
    allnames.unpersist()


# %% 5. Seleccionar cortes y preparar hechos prediales
def sismepre(c):
    """Distingue conceptos y cortes para evitar sumar meses con resumen anual."""
    raw = c.read("SISMEPRE/rentas_esat_estadistica_atm.csv")
    forms = c.read("SISMEPRE/rentas_formulario.csv").select(
        "ANO_APLICACION", "PERIODO", "FORMULARIO_ID", "TITULO"
    )
    from conceptos import role

    role_udf = F.udf(role, T.StringType())
    forms = forms.withColumn("rol", role_udf("TITULO"))
    c.unique(
        forms, ["ANO_APLICACION", "PERIODO", "FORMULARIO_ID"], "CATALOGO_FORMULARIO"
    )
    df = raw.join(
        F.broadcast(forms), ["ANO_APLICACION", "PERIODO", "FORMULARIO_ID"], "left"
    ).withColumn(
        "rol",
        F.coalesce(
            "rol",
            F.when(F.col("FORMULARIO_ID") == "0", "LEGADO").otherwise("SIN_CATALOGO"),
        ),
    )
    groups = (
        df.groupBy(
            "ANO_ESTADISTICA",
            "ANO_APLICACION",
            "PERIODO",
            "FORMULARIO_ID",
            "MES_ESTADISTICA",
            "rol",
        )
        .count()
        .collect()
    )
    # SISMEPRE: elegir cortes antes de sumar, evitando anual mas mensual.
    selected = []
    for year in sorted({int(g["ANO_ESTADISTICA"]) for g in groups}):
        for kind in ["RECAUDACION", "SALDOS", "EMISION"]:
            eligible = [
                g
                for g in groups
                if int(g["ANO_ESTADISTICA"]) == year
                and g["rol"] == kind
                and g["MES_ESTADISTICA"] == "13"
            ]
            mode = "ANUAL"
            if not eligible and kind == "RECAUDACION":
                eligible = [
                    g
                    for g in groups
                    if int(g["ANO_ESTADISTICA"]) == year
                    and g["rol"] == "LEGADO"
                    and g["MES_ESTADISTICA"] == "13"
                ]
                mode = "LEGADO_ANUAL"
            if not eligible and kind == "RECAUDACION":
                eligible = [
                    g
                    for g in groups
                    if int(g["ANO_ESTADISTICA"]) == year
                    and g["rol"] == kind
                    and 1 <= int(g["MES_ESTADISTICA"]) <= 12
                ]
                mode = "MENSUAL_AGREGADO"
            if not eligible:
                continue
            app = max(int(g["ANO_APLICACION"]) for g in eligible)
            eligible = [g for g in eligible if int(g["ANO_APLICACION"]) == app]
            period = max(int(g["PERIODO"]) for g in eligible)
            for g in eligible:
                if mode == "MENSUAL_AGREGADO" or int(g["PERIODO"]) == period:
                    selected.append(
                        tuple(
                            g[k]
                            for k in [
                                "ANO_ESTADISTICA",
                                "ANO_APLICACION",
                                "PERIODO",
                                "FORMULARIO_ID",
                                "MES_ESTADISTICA",
                            ]
                        )
                        + (kind, mode)
                    )
    schema = T.StructType(
        [
            T.StructField(n, T.StringType(), False)
            for n in [
                "ANO_ESTADISTICA",
                "ANO_APLICACION",
                "PERIODO",
                "FORMULARIO_ID",
                "MES_ESTADISTICA",
                "rol_seleccionado",
                "modo",
            ]
        ]
    )
    cuts = c.spark.createDataFrame(selected, schema)
    c.write(cuts, "cortes_sismepre")
    df = df.join(
        F.broadcast(cuts),
        [
            "ANO_ESTADISTICA",
            "ANO_APLICACION",
            "PERIODO",
            "FORMULARIO_ID",
            "MES_ESTADISTICA",
        ],
        "inner",
    )
    money = [
        "MON_RECAUDACTUAL_ORDIN",
        "MON_RECAUDACTUAL_COAC",
        "MON_RECAUDANTER_ORDI",
        "MON_RECAUDANTER_COAC",
        "MON_SALDOPREDIAL_ORD",
        "MON_SALDOPREDIAL_COAC",
        "MON_EMISIONPREDIAL_AFECTO",
    ]
    df.createOrReplaceTempView("sis_raw")
    expressions = [
        "lpad(trim(UBIGEO),6,'0') ubigeo",
        "CAST(ANO_ESTADISTICA AS INT) anio",
        "CAST(MES_ESTADISTICA AS INT) mes",
        "CAST(ANO_APLICACION AS INT) ano_aplicacion",
        "CAST(PERIODO AS INT) periodo",
        "SEC_EJEC sec_ejec",
        "FORMULARIO_ID formulario",
        "rol_seleccionado rol",
        "modo",
        "coalesce(TITULO,'Estadística histórica anterior a formularios actuales') definicion",
        "_source_file",
        "_ingest_ts",
    ]
    expressions += [
        f"CAST(coalesce(nullif(trim({n}),''),'0') AS DECIMAL(24,2)) {n.lower()}"
        for n in money
    ]
    # Guardar primero el detalle seleccionado y despues su agregado.
    clean = c.spark.sql("SELECT " + ",".join(expressions) + " FROM sis_raw")
    c.unique(clean, ["anio", "ubigeo", "rol", "mes", "periodo"], "SIS_CORTE_PERIODO")
    w = Window.partitionBy("anio", "ubigeo", "rol", "mes").orderBy(F.desc("periodo"))
    clean = clean.withColumn("rn", F.row_number().over(w)).filter("rn=1").drop("rn")
    c.write(clean, "sismepre_detalle", partition="anio")
    aggregations = [
        F.sum(n.lower()).cast("decimal(24,2)").alias(n.lower()) for n in money
    ]
    fact = clean.groupBy("anio", "ubigeo", "rol").agg(
        *aggregations,
        F.first("sec_ejec").alias("sec_ejec"),
        F.max("ano_aplicacion").alias("ano_aplicacion"),
        F.max("periodo").alias("periodo"),
        F.first("formulario").alias("formulario"),
        F.first("definicion").alias("definicion"),
        F.first("modo").alias("modo"),
        F.countDistinct("mes").alias("meses_observados"),
        F.max("mes").alias("mes_corte"),
        F.first("_source_file").alias("_source_file"),
        F.max("_ingest_ts").alias("_ingest_ts"),
    )
    fact = (
        fact.withColumn(
            "meses_reportados",
            F.when(
                F.col("modo") == "MENSUAL_AGREGADO", F.col("meses_observados")
            ).otherwise(12),
        )
        .withColumn(
            "mes_corte",
            F.when(F.col("modo") == "MENSUAL_AGREGADO", F.col("mes_corte")).otherwise(
                12
            ),
        )
        .withColumn(
            "corte",
            F.when(F.col("modo") != "MENSUAL_AGREGADO", F.col("modo"))
            .when(F.col("meses_reportados") == 12, "ANUAL_DESDE_MESES")
            .otherwise("PARCIAL_DESDE_MESES"),
        )
        .drop("meses_observados")
    )
    c.unique(fact, ["anio", "ubigeo", "rol"], "FACT_SISMEPRE")
    c.fk(fact, c.load("dim_municipalidad"), "SISMEPRE")
    c.write(fact, "fact_sismepre", partition="anio")


# %% 6. Ejecutar Silver en el orden requerido
def main(c):
    """Coordina auditoria, SIAF, dimension municipal y SISMEPRE."""
    auditoria(c)
    siaf(c)
    dimension(c)
    sismepre(c)
    c.check("SILVER_SOLO_PARQUET", not list(c.silver.rglob("*.csv")))
