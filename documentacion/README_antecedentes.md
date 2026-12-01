# Presupuesto e ingresos municipales con PySpark

## Informe vigente: predial integrado 2022

Abre [Predial2022.pbip](powerbi/Predial2022/Predial2022.pbip). Contiene las seis p?ginas de los nuevos indicadores. Consulta [la gu?a del informe](powerbi/Predial2022/GUIA.md) y [su estado de validaci?n](powerbi/Predial2022/EstadoValidacion.json). El modelo y los c?lculos est?n verificados; la revisi?n visual en Desktop queda pendiente. Las referencias siguientes al informe anterior se conservan como antecedentes.

La versión vigente procesa SIAF 2009–2026 con **PySpark dentro de Docker** y escribe **Silver y Gold exclusivamente en Parquet**. UBIGEO es la llave municipal. No es otro trabajo: se conservan los originales y los seis dashboards del proyecto.

## Archivos que debes revisar

- [Guía del pipeline](pipelines/spark/LEEME.md): explica cada programa y sus decisiones.
- [Notebook del recorrido](notebooks/01_Recorrido_medallion.ipynb) y [sus instrucciones](notebooks/LEEME.md): consultas y ejemplos por celdas en JupyterLab.
- [Docker explicado](documentacion/Guia_Docker.md): imágenes, contenedor, carpetas compartidas, comandos y registros.
- [Indicadores actuales](documentacion/Indicadores_actuales.md): fórmulas sencillas y sustento para las seis páginas.
- [Definición revisada de indicadores](documentacion/Indicadores_municipales_un_dashboard_SIAF.docx): 24 indicadores con campos y coberturas verificados, incorporando capacidades RENAMU y cruces SISMEPRE. Su reorganización en Power BI es el trabajo posterior.
- [Tabla de indicadores por dashboard](documentacion/Tabla_indicadores_por_dashboard.md): vista comparativa en Markdown de los 24 indicadores, sus cálculos, fuentes y observaciones.
- [Documento Word actualizado](documentacion/Proyecto_municipal_PySpark.docx).
- [Arquitectura](documentacion/Arquitectura_Medallion.md) y [esquema estrella](documentacion/Esquema_estrella_spark.mmd).
- [Controles](calidad/spark/ResumenSpark.json) y [pruebas independientes](calidad/spark/PruebasSpark.json).
- [Proyecto Power BI](powerbi/InformeMunicipal/Municipalidades.pbip).

## Resultado real

Ejecución 2026-11-17_migracion_spark. Construcción sin fallas; 76 pruebas independientes aprobadas. Se conciliaron los importes SIAF y prediales con la versión previa. Quedan 271 entidades sin categoría identificada. Los cambios de asignación están en calidad/spark/CambiosCategorias.json.

El PBIP conserva seis páginas y sus consultas se adaptaron a Parquet con relaciones por UBIGEO. **La actualización y prueba de filtros en Desktop de esta nueva conexión se registra por separado y no se declara realizada por las pruebas Spark.**

## Ejecutar desde PowerShell

```powershell
.\Ejecutar_pipeline.ps1 -Ayuda
.\Ejecutar_pipeline.ps1
.\Ejecutar_pipeline.ps1 -SoloVerificar
```

Docker Desktop debe tener su motor Linux activo. No se necesita .venv para ejecutar Spark. La imagen y las dependencias están definidas en docker/Dockerfile. Los resultados permanecen al detener Docker gracias al volumen del proyecto.

## Consultar desde JupyterLab

Ejecutar `./Iniciar_notebook.ps1` y abrir `http://localhost:8000/lab/tree/notebooks/01_Recorrido_medallion.ipynb`. Token local: `municipalidades`. Ejecutar con Shift+Enter o Run → Run All Cells. El cuaderno consulta las capas y demuestra conversiones sobre una muestra; no reconstruye ni publica datos.

Detener el kernel antes de ejecutar el pipeline completo. Spark UI en localhost:4040 está disponible mientras la aplicación Spark esté activa.

Las entradas canónicas se registran en `pipelines/spark/fuentes.json` y se leen desde Bronze. Para nuevas entregas se utiliza `entradas/`. No editar los originales aceptados en Bronze.

## Depuración completada

El usuario ejecutó la depuración y la verificación terminó correctamente. Se retiraron 2.294 archivos, aproximadamente 9,15 GiB, conservando los 29 originales Bronze y las capas Parquet vigentes. El inventario y las huellas están en `calidad/spark/Depuracion.json`, en estado `ELIMINADO_Y_VERIFICADO`.

Para consultar el estado desde PowerShell:

```powershell
.\Depurar_proyecto.ps1
```

El script reconoce que la depuración ya fue completada y no vuelve a borrar. La depuración conservó el PBIP y los datos Bronze/Silver/Gold vigentes. No cambió las categorías pendientes ni inventó el Excel ausente.

Las próximas publicaciones mueven Silver y Gold a sus rutas definitivas. La versión anterior solo se conserva temporalmente hasta aprobar las pruebas independientes; así no se acumulan dos copias completas por ejecución.

## Limitaciones de las fuentes

2026 es parcial; SISMEPRE tiene cobertura propia. RENAMU es 2022. Los nombres de categorías no siempre identifican un UBIGEO único. BD_Muestra_2022_0.xlsx no está disponible y no se inventa su contenido. Los tiempos de descarga antiguos no registrados permanecen desconocidos; la ingesta nueva mide sus propias operaciones.

## Propuesta integrada del 30 de noviembre de 2026

La nueva definición contempla 16 indicadores prediales y seis dashboards para 2022. Ver [reglas y tabla corregidas](documentacion/Propuesta_predial_2022_corregida.md) y [cierre de validación](documentacion/Cierre_predial_2022_validado.docx). El perfil independiente está en `calidad/indicadores/propuesta_predial_2022`. Esta definición sustituye la propuesta de 24 indicadores para el trabajo futuro. Las siete tablas adicionales Silver/Gold están publicadas y verificadas; las páginas Power BI siguen con su implementación anterior. Guía: [pipeline predial integrado](documentacion/Pipeline_predial_2022.md).
