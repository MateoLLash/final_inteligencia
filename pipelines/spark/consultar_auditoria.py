"""Consulta de solo lectura de la auditoría vigente.

Ejecutar desde la raíz en PowerShell:
docker compose exec -T spark /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1536m pipelines/spark/consultar_auditoria.py

No reconstruye el pipeline ni escribe en Bronze, Silver o Gold.
"""

from comun import ROOT, session


# %% 1. Consultar auditoria sin modificar datos
def main():
    spark = session()
    try:
        ruta = ROOT / "medallion/silver/auditoria"
        auditoria = spark.read.parquet(str(ruta))
        print("\nTABLA DE AUDITORIA: " + str(ruta), flush=True)
        auditoria.printSchema()
        total = auditoria.count()
        print("\nREGISTROS: " + str(total), flush=True)
        # La vista existe únicamente en esta sesión Spark. El Parquet persiste.
        auditoria.createOrReplaceTempView("auditoria")
        spark.sql(
            """
            SELECT fuente, bytes, round(segundos,2) AS segundos_ingesta, estado
            FROM auditoria
            ORDER BY fuente
        """
        ).show(total, truncate=False)
        print("\nRESUMEN DE ESTADOS", flush=True)
        spark.sql(
            "SELECT estado, count(*) AS archivos FROM auditoria GROUP BY estado"
        ).show(truncate=False)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
