# Calidad de datos en la versión Spark

Ejecución 2026-11-17_migracion_spark. Fallas: 0. Observaciones: 1. Verificación independiente: 76 pruebas aprobadas.

La carga bloquea claves duplicadas, importes inválidos, periodos incorrectos, PK municipales repetidas y FK huérfanas. Las categorías pendientes se registran como observación y no provocan eliminación de ingresos. Los LEFT JOIN con broadcast mantienen el universo de hechos.

ComparacionMonetaria.json documenta 54 conciliaciones SIAF. Los controles incluyen también las cifras prediales por año. CambiosCategorias.json separa diferencias de clasificación de diferencias monetarias. PruebasSpark.json vuelve a leer los Parquet publicados.

Los ceros y ajustes negativos se conservan. 2026 sigue parcial. La igualdad de cifras demuestra que las transformaciones conservaron los importes de las fuentes comparadas; no certifica la exactitud de lo declarado por cada entidad.

La auditoría conserva null en tiempos antiguos desconocidos. El archivo Excel mencionado por el profesor no está disponible y no se crean datos supuestos. La revisión de actualización y filtros en Power BI no se sustituye con pruebas de archivos.
