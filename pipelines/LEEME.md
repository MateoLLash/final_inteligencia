# Pipeline vigente

El proceso principal es PySpark dentro de Docker. Empieza por [spark/LEEME.md](spark/LEEME.md).

Desde la raíz: .\Ejecutar_pipeline.ps1. Para comprobar las salidas actuales: .\Ejecutar_pipeline.ps1 -SoloVerificar. No ejecutar pipelines/verificar.py para validar Parquet: ese programa corresponde al antecedente CSV/DuckDB.

Los programas de DuckDB y los auxiliares Node son antecedentes incluidos en el plan de depuración. El pipeline Spark no los necesita: conceptos.py contiene la clasificación de formularios. Las fuentes vigentes se registran en spark/fuentes.json y se leen de Bronze; entradas/ recibe entregas futuras.

Oro y la verificación comparan cifras con cuatro CSV pequeños de calidad/referencias. Esos archivos son controles necesarios, no otra copia completa de las capas. La publicación mueve las salidas y retira el respaldo temporal después de verificar.
