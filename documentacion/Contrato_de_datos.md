# Contrato de datos Spark

Silver y Gold se guardan solo en Parquet con compresión Snappy. Las claves municipales son UBIGEO STRING de seis dígitos; año y mes son enteros; los montos se tipan DECIMAL(24,2). No sumar presupuestos ni saldos de ejercicios distintos para interpretar una fotografía anual.

| Tabla Silver | Granularidad |
|---|---|
| dim_municipalidad | UBIGEO único, territorio, categoría y trazabilidad |
| dim_anio | Ejercicio único |
| fact_siaf | Fila municipal fuente con clasificadores detallados; partición anio |
| fact_sismepre | anio, ubigeo, rol seleccionado; partición anio |
| sismepre_detalle | Mes/periodo elegido que sustenta el hecho |
| trazabilidad_categorias | Fila de categorías y UBIGEO candidato |
| municipios_sin_categoria | Una entidad por UBIGEO pendiente; el directorio real se llama municipalidades_sin_categoria |

Gold FactRecaudacion agrupa por Ano, Mes, UBIGEO, SEC_EJEC, Fuente, Rubro y Generica. FactPresupuesto usa las mismas claves sin mes. FactPredialAnual y FactSaldosPredial tienen una fila por ejercicio y UBIGEO. Las seis dimensiones son municipalidad, año, fecha, fuente, rubro y genérica. El agregado adicional agrupa por categoría y año.

La relación municipal de Power BI se realiza por UBIGEO. SEC_EJEC se conserva para trazabilidad, no como PK municipal. La ruta temporal a recaudación pasa por DimFecha; no crear una segunda ruta activa directa desde DimAno.

Los meses SISMEPRE incompletos se identifican mediante MesesReportados, MesCorte y Corte. Ausencia de fila no equivale a cero. Las categorías pendientes se conservan con una etiqueta explícita. Los conceptos de emisión no se convierten en recaudación.
