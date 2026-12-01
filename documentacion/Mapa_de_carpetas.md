# Mapa de carpetas después de la depuración

La depuración fue ejecutada por el usuario y terminó en estado ELIMINADO_Y_VERIFICADO. Se retiraron 2.294 archivos, aproximadamente 9,15 GiB. El inventario está en `calidad/spark/Depuracion.json`.

## Estructura que utiliza el pipeline y se conservará

| Ubicación | Función |
|---|---|
| entradas | Bandeja transitoria para futuras entregas; los originales aceptados están en Bronze |
| notebooks | Recorrido de consulta y exposición por celdas en JupyterLab |
| Iniciar_notebook.ps1 | Inicia el entorno y muestra el enlace local al notebook |
| compose.yml y docker | Contenedor y dependencias |
| pipelines/spark | Código Python vigente y lanzador Docker |
| medallion/bronze | Copias crudas y manifiestos. Los derivados se reubicaron fuera de esta capa |
| medallion/silver | Tablas limpias, hechos, dimensión, auditoría y categorías en Parquet |
| medallion/gold | Tablas para Power BI y agregado por categoría, en Parquet |
| medallion/ejecuciones | En una corrida en proceso: salidas temporales. Después de publicar: manifiesto, catálogo y estado |
| calidad/spark | Controles, conciliaciones, cambios de categorías y pruebas vigentes |
| calidad/referencias | Cuatro CSV pequeños que permiten conciliar cifras y cambios de categoría sin conservar toda la versión anterior |
| powerbi/InformeMunicipal | Proyecto actual de seis páginas |
| documentacion | Guías actuales, esquema estrella y Word PySpark |
| Depurar_proyecto.ps1 | Revisión del plan y aplicación manual del borrado bloqueado en la sesión del agente |

## Qué se retiró al aplicar el plan

- Copias de los 29 originales en las antiguas carpetas SIAF/SISMEPRE/RENAMU/municipalidades de la raíz: su identidad con Bronze fue comprobada por SHA-256 y se comprueba de nuevo antes de borrar.
- Pilotos y código Node/DuckDB, junto con su entorno .venv y requirements antiguos.
- Derivados antiguos de integración municipal: las relaciones actuales se regeneran en Silver.
- Ejecuciones anteriores y copias exactas Silver/Gold de la corrida vigente. Permanecen las capas definitivas y los metadatos vigentes.
- Respaldo previo de Power BI, validadores obsoletos y generadores de migración de un solo uso. Permanece el informe actual completo.
- Documentación de versiones previas, capturas antiguas y notebook vacío. Permanece el Word PySpark y las guías vigentes.

La auditoría se reconstruyó con el manifiesto vigente antes de retirar manifiestos y mapas históricos. La versión anterior de los datos solo se conservará temporalmente durante futuras publicaciones, hasta aprobar la verificación independiente.

Cada tabla Parquet se representa como una carpeta con varios archivos part-*.parquet y metadatos. No borrar partes individuales ni editarlas como CSV.
