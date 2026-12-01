# Notebook del recorrido municipal

Desde la raíz del proyecto, ejecutar `./Iniciar_notebook.ps1` en PowerShell.

Abrir [JupyterLab](http://localhost:8000/lab/tree/notebooks/01_Recorrido_medallion.ipynb). Si solicita token, utilizar `municipalidades`. El servidor solo está publicado en la interfaz local del equipo.

Seleccionar **Python 3 (ipykernel)**. Ejecutar las celdas de arriba hacia abajo con **Shift + Enter** o **Run → Run All Cells**. Esperar a que una celda termine antes de interpretar sus resultados. El inicio de Spark puede tardar.

## Qué demuestra

1. Rutas y módulos reutilizados.
2. Sesión Spark y enlace a Spark UI.
3. Originales Bronze y versiones seleccionadas.
4. Auditoría Parquet mediante Python y SQL.
5. Lectura CSV con esquema explícito inicial de texto.
6. Ejemplo en memoria de conversiones Bronze → Silver.
7. Dimensión municipal y relaciones de categorías con sus filas originales.
8. Diferencia entre candidatos y municipalidades pendientes.
9. Cortes y conceptos SISMEPRE.
10. Tablas Silver/Gold publicadas.
11. Ejemplo de PK, FK y LEFT JOIN.
12. Totales y evolución mensual SIAF de San Juan de Lurigancho.
13. Recaudación predial y cobertura de reporte.
14. Evidencia de calidad registrada.
15. Tablas que alimentan los seis dashboards.
16. Comprobación de que los Parquet conservaron tamaño y fecha de modificación.

El notebook consulta resultados y demuestra transformaciones sobre una muestra en memoria. No llama a ingesta, construcción completa ni publicación. Los cálculos de producción siguen en `pipelines/spark`; no se mantienen dos implementaciones del pipeline.

## Puertos y cierre

- `localhost:8000`: JupyterLab, publicado desde el puerto 8888 del contenedor.
- `localhost:4040`: Spark UI, disponible mientras la aplicación Spark del kernel esté activa. No es un visor permanente de las tablas.
- El montaje sigue siendo el mismo proyecto en `/workspace`.

Usar **Kernel → Shut Down Kernel** antes de ejecutar el pipeline completo desde PowerShell. El límite de memoria de 4 GB se comparte entre Jupyter y los procesos Spark; no ejecutar a la vez dos cargas completas. Cerrar la pestaña del navegador no garantiza que el kernel termine.

`docker compose stop` detiene el servicio; `docker compose up -d` lo inicia. Los datos permanecen en el proyecto Windows.

## Reglas explicadas en el recorrido

Las secciones 5.1, 6.1–6.2, 7.1, 9.1, 10.1 y 14.1 documentan la lectura, conversiones, filtros, cruces, cortes, agregaciones y controles del código de producción. Los ejemplos están identificados como muestras o cifras ilustrativas; no publican capas. Se distingue el modelo Power BI existente de la nueva propuesta de indicadores.

## Extensión de los 16 indicadores prediales

Las secciones 15.1 y 15.2 consultan las nuevas tablas publicadas, muestran las banderas Elegible01–16 y motivos de falta de cobertura, y leen la comprobación independiente. El pipeline que construye y publica es `pipelines/spark/predial.py`; el notebook lo explica y consulta sin sobrescribir capas.
