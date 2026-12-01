# Arquitectura municipal vigente con Spark

Fuentes originales → Bronze crudo → Silver Parquet → Gold Parquet → Power BI.

Bronze conserva los 29 originales mediante SHA-256 y el manifiesto vigente. La auditoría Spark lee JSON con multiLine=True. Tras la depuración se reconstruyó con 29 rutas originales; los derivados, manifiestos y mapas obsoletos se retiraron. Las categorías se regeneran en Silver.

Silver usa StructType explícito, conversiones Spark SQL, UBIGEO STRING de seis dígitos, metadatos de origen y hechos particionados por anio. Regenera las categorías desde el original y las denominaciones observadas. RENAMU aporta identificación 2022.

Gold contiene diez tablas para Power BI y el agregado ingreso_categoria_anio. No contiene CSV. Cada directorio es una tabla con uno o más part-*.parquet. La ejecución vigente es 2026-11-17_migracion_spark.

Se verifican PK, FK y huérfanos sin eliminar importes. La conciliación conserva PIA, PIM, recaudado y cifras prediales. Los detalles están en pipelines/spark/LEEME.md y calidad/spark.

La depuración terminó y fue verificada. Solo se conservaron cuatro CSV de referencia para conciliar cifras y categorías, sin las capas anteriores completas. Las publicaciones futuras conservan recuperación temporal hasta verificar y luego la retiran. La interfaz Parquet de Power BI requiere actualización y validación nativa independiente.
