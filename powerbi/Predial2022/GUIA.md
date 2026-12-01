# Informe predial integrado 2022

## Abrir y actualizar

Abre `Predial2022.pbip` en Power BI Desktop y pulsa **Actualizar**. Las consultas leen los Parquet de Gold del proyecto; no contienen cifras de ejemplo. Mantén el proyecto en su ubicación actual o ajusta el parámetro `FolderGold` al trasladarlo.

## Correspondencia con Gold

| Tabla en Power BI | Origen en Gold | Función |
|---|---|---|
| DimGestion2022 | DimGestion2022, con nombre de DimMunicipalidad | Territorio, categoría y capacidades municipales; una fila por UBIGEO. |
| FactPredialIntegrado2022 | FactPredialIntegrado2022 | Importes, indicadores y reglas de elegibilidad del ejercicio 2022; una fila por UBIGEO. Las 87 medidas DAX están dentro de este hecho, organizadas por indicador. |
| Tablas auxiliares ocultas | Listas pequeñas creadas en Power Query | Permiten elegir grupos, vías y tramos de comparación. |

El informe importa ahora todas las tablas de Gold. Las seis páginas siguen analizando 2022 mediante FactPredialIntegrado2022, pero el modelo incluye también el histórico y sus dimensiones:

| Grupo | Tablas visibles |
|---|---|
| Dimensiones | DimAno, DimFecha, DimFuente, DimGenerica, DimGestion2022, DimMunicipalidad, DimRubro |
| Hechos históricos | FactPredialAnual, FactPresupuesto, FactRecaudacion, FactSaldosPredial |
| Hechos prediales de 2022 | FactPredialIntegrado2022, FactSiafPredial2022, FactSismeprePredial2022 |
| Resumen agregado | ingreso_categoria_anio |

Las dimensiones de año, fecha, fuente, rubro, genérica y municipalidad mantienen las relaciones del modelo histórico. DimMunicipalidad filtra DimGestion2022 por UBIGEO y esta filtra el hecho integrado. DimAno filtra también los hechos de 2022. Los filtros tienen una sola dirección para evitar recorridos ambiguos.

`ingreso_categoria_anio` es un resumen por categoría y año: se relaciona con DimAno, pero no con UBIGEO porque no contiene municipios individuales. Su año se recupera de las carpetas `anio=...`, que son particiones Parquet. Las listas de ejecutoras y detalles de FactSiafPredial2022 se presentan como texto separado por punto y coma; los Parquet originales no se modifican.

En total hay 15 tablas visibles de Gold y cinco auxiliares ocultas para elegir tramos y grupos. Si solo ves DimGestion2022 expandida, contráela con su flecha y desplázate hacia abajo en el panel Datos para ver el resto.

La dimensión y el hecho conservan ahora los nombres de Gold. Se retiró la tabla independiente Medidas y se trasladaron sus fórmulas al hecho, actualizando los campos de los visuales y filtros. Sus columnas están visibles y organizadas en carpetas. Las consultas siguen leyendo Gold: no se han cambiado sus Parquet. La relación va desde DimGestion2022 (uno) hacia FactPredialIntegrado2022 (muchos), mediante UBIGEO y con filtro en una dirección.

## Ajustes de presentación posteriores a la primera apertura

Se activó growToFit en las tablas, se abreviaron sus encabezados, se eliminaron las marcas decorativas recortadas de las tarjetas y se ampliaron las cajas de la cabecera. Las burbujas son más pequeñas y los ejes utilizan nombres explicativos. El detalle incluye UBIGEO para evitar agrupar municipios homónimos y excluye resultados sin datos para su primera medida. La tabla de priorización omite columnas constantes que no aportaban información. Estos ajustes pasan revisión estática; queda confirmar su apariencia al reabrir en Desktop.

## Recorrido para exponer

| Página | Pregunta que responde | Presentación |
|---|---|---|
| Presupuesto y recaudación | ¿Cómo se relacionan la ejecución del presupuesto y el cobro predial? | Anillos de medianas, dispersión municipal y detalle de brechas. |
| Base tributaria | ¿Qué características tiene la base de contribuyentes? | Dispersión y comparaciones de contribuyentes y predios. |
| Eficiencia de cobranza | ¿Qué diferencias aparecen en la cobranza y los canales disponibles? | Comparaciones por web, canales y resultados municipales. |
| Deuda y cobranza coactiva | ¿Cómo se distribuye la cartera y qué diferencias hay entre grupos? | Dona por vía de cobranza, comparaciones y detalle municipal. |
| Capacidad tributaria | ¿Cómo se relacionan el personal y la conectividad con la cobranza? | Dispersión y comparaciones de carga, conectividad y peso tributario. |
| Capacidad y resultados | ¿Qué municipios conviene revisar y qué cobertura tiene el análisis? | Mosaico de cobertura, disponibilidad de sistemas y tabla de priorización. |

El análisis integrado corresponde a 2022. RENAMU aporta capacidades municipales; SISMEPRE aporta emisión, cobro y cartera predial; SIAF aporta el contexto presupuestario. Estas fuentes no representan el gasto municipal.

## Cómo interpretar los gráficos

- Los porcentajes se almacenan de 0 a 100: 25 significa 25 %. Las tarjetas muestran medianas municipales cuando así lo indica su título.
- Los anillos comparan dos medianas por separado. La brecha I01 es la mediana de las diferencias por municipio: no se obtiene restando los dos números de los anillos. Los arcos se limitan a 100 %, pero el número conserva el valor completo.
- El mosaico tiene 100 casillas y aproxima visualmente la cobertura. La cifra y los conteos conservan el cálculo exacto.
- Los terciles de recaudación se recalculan sobre la selección territorial y la población válida de cada indicador. Los empates se mantienen juntos.
- Las brechas entre grupos requieren al menos 10 observaciones válidas en cada grupo. Un resultado vacío significa que no se cumple su condición, no que valga cero.
- La cobertura conserva territorio y categoría e ignora los filtros de capacidad. Cada indicador tiene su propia población válida; no todos utilizan los mismos municipios.
- Las diferencias entre grupos describen asociaciones. No demuestran que disponer de un sistema o personal cause una mayor recaudación.

## Validación realizada

El modelo con los nombres de Gold se cargó y procesó leyendo los Parquet mediante el motor de Analysis Services de Power BI Desktop, en una base temporal separada. Se ejecutaron las 87 medidas sin errores; 60 comparaciones independientes verificaron cálculos y conjuntos municipales. La priorización inicial devuelve 67 municipios. Las medidas de presentaci?n generan figuras SVG sin modificar los 16 indicadores.

La revisión estática comprueba los esquemas JSON, referencias, relaciones, distribución, presencia de las 15 tablas de Gold y ubicación de las medidas en el hecho. El modelo completo tiene 20 tablas. Una consulta anterior mediante MCP verificó la conexión de solo lectura; la revisión nativa posterior verifica el modelo reorganizado. El universo integrado mantiene 1 874 municipios y la cobertura básica, 469 elegibles.

Los tres SVG son anillos comparativos, mosaico de cobertura y comparación web. Se fijan su ancho, alto y ancho de columna respetando su proporción dentro del marco; las filas tienen fondo blanco y no se aplica un estilo de tabla alternado a las imágenes. El XML utiliza colores rgb y la URI se codifica para evitar colores negros y trazos ausentes. **La apariencia completa y las interacciones de las seis páginas en la ventana de Desktop siguen pendientes de revisión**, porque el control del escritorio no está disponible. Los controles semánticos no sustituyen esa revisión visual.

La revisión unificada heurística no detectó las medidas del archivo BIM; su resultado no se utiliza como prueba de los cálculos. Para ello se utilizan las consultas nativas y el contraste independiente.

Evidencias: `../../calidad/powerbi_predial/RevisionEstatica.json`, `ResultadosDAX.json`, `ContrasteIndependienteDAX.json` y `MCP_consultas.json` dentro de esa misma carpeta de calidad.

El proyecto anterior permanece en `../InformeMunicipal`. Este nuevo informe es el que corresponde a los indicadores prediales integrados.

## Rediseño de Capacidad tributaria

La dispersión ocupa la fila superior. Debajo, tres figuras sustituyen las barras: puntos unidos para carga alta y baja (I11); anillos independientes de conectividad completa y parcial (I12); escala centrada en cero para la diferencia peso alto menos peso bajo (I16). Incluyen medianas, recuentos y brechas. La comparación exige diez municipios por grupo. Los arcos llegan a 100 % y la escala divergente a -100 y +100 pp; los números conservan los valores completos.

Son SVG dinámicos: reaccionan a los filtros, pero sus puntos internos no sirven para seleccionar categorías como un gráfico nativo. Se probaron nacional, Lima y una municipalidad: nueve pruebas correctas. Las imágenes fueron renderizadas e inspeccionadas; falta revisar el lienzo en Desktop.

Referencias: [Visual Vocabulary del Financial Times](https://raw.githubusercontent.com/Financial-Times/chart-doctor/main/visual-vocabulary/Visual-vocabulary-en.pdf) y [puntos unidos de amCharts](https://amcharts.com/demos/horizontal-dumbbell-plot/). La implementación SVG utiliza los datos reales del proyecto.
