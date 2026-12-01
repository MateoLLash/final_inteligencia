# Power BI con Gold Parquet

Abrir InformeMunicipal/Municipalidades.pbip. El mismo proyecto mantiene sus seis páginas. Los respaldos anteriores se retiraron durante la depuración verificada; el proyecto vigente permanece completo.

Las diez consultas leen cada directorio de medallion/gold, seleccionan archivos .parquet y los combinan con Parquet.Document. FolderGold es la ruta local del directorio Gold. Si cambias de equipo, ajusta ese parámetro.

Las relaciones de los cuatro hechos a DimMunicipalidad utilizan UBIGEO. Año filtra presupuesto, predial, saldos y calendario; el calendario filtra recaudación. Los clasificadores SIAF no filtran hechos prediales.

Después de la adaptación debes reabrir el proyecto y actualizar. Comparar 2025 con los controles; comprobar 2026 parcial y probar categoría, territorio, mes y rubro. No guardar una sesión antigua abierta encima de los cambios externos del modelo. La validación nativa se registra por separado en EstadoValidacion.json.

Los antiguos generadores CSV/DuckDB no reconstruyen esta versión Parquet. No ejecutarlos. El pipeline actualiza los datos de las rutas estables, por lo que las siguientes ejecuciones requieren actualizar el modelo, no volver a crear las páginas.
