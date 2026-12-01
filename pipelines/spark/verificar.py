"""Prueba independiente de Parquet publicado. No reconstruye ni altera cifras."""

from pathlib import Path
import csv
import json
from decimal import Decimal
from pyspark.sql import functions as F
from comun import ROOT, session


# %% 1. Leer y verificar Parquet publicado
def main():
    s = session()
    passed = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        passed.append(name)

    gold = ROOT / "medallion/gold"
    silver = ROOT / "medallion/silver"
    dim = s.read.parquet(str(silver / "dim_municipalidad"))
    check(
        "PK municipal UBIGEO única",
        dim.count() == dim.select("ubigeo").distinct().count(),
    )
    check(
        "UBIGEO texto de seis dígitos",
        dim.schema["ubigeo"].dataType.simpleString() == "string"
        and dim.filter("ubigeo IS NULL OR ubigeo NOT RLIKE '^[0-9]{6}$'").count() == 0,
    )
    examples = {
        r["ubigeo"]: r["categoria"]
        for r in dim.filter("ubigeo IN ('150133','150101','090612','010604','040507')")
        .select("ubigeo", "categoria")
        .collect()
    }
    check("Categoría trazable San Juan de Miraflores", examples.get("150133") == "C")
    check("Equivalencia explícita Lima Cercado", examples.get("150101") == "A")
    check("Coincidencia específica Huirpacancha", examples.get("090612") == "G")
    check(
        "No imputar homónimos Huambo",
        examples.get("010604") == "Sin categoria identificada"
        and examples.get("040507") == "Sin categoria identificada",
    )
    for fact in ["fact_siaf", "fact_sismepre"]:
        df = s.read.parquet(str(silver / fact))
        check(
            "FK Silver " + fact,
            df.join(F.broadcast(dim.select("ubigeo")), "ubigeo", "left_anti").count()
            == 0,
        )
        check("Particiones anio " + fact, any((silver / fact).glob("anio=*")))
    for layer in [silver, gold]:
        check("Solo Parquet " + layer.name, not list(layer.rglob("*.csv")))
    pre = s.read.parquet(str(gold / "FactPresupuesto"))
    rec = s.read.parquet(str(gold / "FactRecaudacion"))
    p = {
        r["Ano"]: r.asDict()
        for r in pre.groupBy("Ano")
        .agg(F.sum("PIA").alias("PIA"), F.sum("PIM").alias("PIM"))
        .collect()
    }
    r = {
        x["Ano"]: x["recaudado"]
        for x in rec.groupBy("Ano").agg(F.sum("Recaudado").alias("recaudado")).collect()
    }
    with (ROOT / "calidad/referencias/ControlAnualSIAF.csv").open(
        encoding="utf-8-sig"
    ) as f:
        controls = list(csv.DictReader(f))
    check("Dieciocho ejercicios", len(p) == 18 and len(r) == 18)
    for row in controls:
        y = int(row["Ano"])
        for col in ["PIA", "PIM"]:
            check(f"Conciliación {y} {col}", p[y][col] == Decimal(row[col]))
        check(f"Conciliación {y} recaudado", r[y] == Decimal(row["Recaudado"]))
    for name in [
        "FactRecaudacion",
        "FactPresupuesto",
        "FactPredialAnual",
        "FactSaldosPredial",
    ]:
        df = s.read.parquet(str(gold / name)).withColumnRenamed("UBIGEO", "ubigeo")
        check(
            "FK Gold " + name,
            df.join(F.broadcast(dim.select("ubigeo")), "ubigeo", "left_anti").count()
            == 0,
        )
    sis = s.read.parquet(str(silver / "fact_sismepre"))
    check(
        "2026 predial no confunde emisión",
        sis.filter("anio=2026 AND rol='RECAUDACION' AND formulario <> '8'").count()
        == 0,
    )
    audit = s.read.parquet(str(silver / "auditoria"))
    check("Auditoría existe", audit.count() > 0)
    check(
        "Auditoría resuelve rutas históricas",
        all(
            x["ruta_actual"] is not None and (ROOT / x["ruta_actual"]).exists()
            for x in audit.select("ruta_actual").collect()
        ),
    )
    check(
        "Bronze sin integración derivada",
        not (ROOT / "medallion/bronze/municipalidades/integracion").exists(),
    )
    check(
        "Tiempo antiguo no inventado",
        audit.filter(
            "origen_tiempo='NO_REGISTRADO_EN_MANIFIESTO_ANTIGUO' AND segundos IS NOT NULL"
        ).count()
        == 0,
    )
    latest = json.loads((ROOT / "medallion/ultima_ejecucion.json").read_text())
    extension = ROOT / "medallion/ultima_extension_predial.json"
    if extension.exists():
        from comun import Context
        from predial import verify as verificar_predial

        extension_run = json.loads(extension.read_text())["run"]
        comprobacion = verificar_predial(
            Context(s, extension_run, read_only=True), published=True
        )
        check(
            "Extensión predial contrastada con perfil independiente",
            comprobacion["estado"] == "CORRECTO",
        )
    result = {
        "run": latest["run"],
        "estado": "CORRECTO",
        "pruebasAprobadas": len(passed),
        "pruebas": passed,
        "motor": "PySpark " + s.version,
        "tipo": "Lectura independiente de Parquet publicado",
    }
    target = ROOT / "calidad/spark/PruebasSpark.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    s.stop()


if __name__ == "__main__":
    main()
