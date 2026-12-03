# Informe predial municipal multianual

El punto de entrada sigue siendo `Predial2022.pbip`, para conservar los enlaces y el configurador. Su contenido ya es multianual. Cierra la versión anterior sin sobrescribir los archivos actualizados, abre el PBIP y pulsa **Actualizar** o **Aplicar cambios**, si aparece ese aviso. Para trasladarlo utiliza `Preparar_y_abrir.cmd`.

## Ejercicio y páginas

| Página | Años | Fuentes |
|---|---|---|
| 1. Presupuesto y recaudación | 2017–2026 | SIAF y SISMEPRE |
| 2. Base tributaria | 2017–2026 | SIAF y SISMEPRE |
| 3. Eficiencia de cobranza | 2019–2026 | SIAF, SISMEPRE y RENAMU |
| 4. Deuda y cobranza coactiva | 2019–2026 | SISMEPRE y RENAMU |
| 5. Capacidad tributaria | 2019–2026 | SISMEPRE y RENAMU |
| 6. Capacidad y resultados | 2019–2026 | SIAF, SISMEPRE y RENAMU |

Cada página empieza en 2022 y permite elegir un solo año. La cabecera y el pie cambian con la selección. I02, PIM sobre emisión, aparece también como tarjeta en la primera página. SIAF 2009–2016 se conserva en Gold, pero esos años no tienen los componentes SISMEPRE necesarios para estos indicadores.

## Hechos y dimensiones

Las **19 tablas de Gold** están visibles. Las seis listas auxiliares de grupos y tramos están ocultas. Las **104 medidas** se encuentran dentro de `FactPredialIntegrado`, organizadas por indicador y presentación.

| Tabla o grupo | Función |
|---|---|
| DimGestionMunicipal | Una fila por municipalidad y año: territorio, categoría de referencia y capacidades RENAMU del ejercicio correspondiente. |
| FactPredialIntegrado | Importes, indicadores, elegibilidad y cortes por municipalidad y año. Alimenta las seis páginas. |
| FactSiafPredial, FactSismeprePredial | Hechos multianuales por fuente para comprobar los componentes. |
| DimAno, DimMunicipalidad | Dimensiones comunes de año e identidad territorial. |
| DimFecha, DimFuente, DimGenerica, DimRubro | Dimensiones del histórico financiero. |
| FactRecaudacion, FactPresupuesto, FactPredialAnual, FactSaldosPredial | Hechos históricos conservados. |
| DimGestion2022, FactPredialIntegrado2022, FactSiafPredial2022, FactSismeprePredial2022 | Instantánea original de 2022 para trazabilidad y regresión. |
| ingreso_categoria_anio | Resumen histórico por categoría y año. |

La relación central utiliza **ClaveMunicipioAno**, por ejemplo `2024|150101`. UBIGEO solo no basta: una misma municipalidad aparece en varios años. DimAno filtra DimGestionMunicipal y esta filtra el hecho integrado mediante esa clave. Las relaciones tienen una sola dirección; no se conectan hechos directamente entre sí.

## Lectura de los indicadores

- Los porcentajes se almacenan de 0 a 100. Las medianas municipales no equivalen a razones de totales.
- I01 es la mediana de las diferencias por municipio: no se obtiene restando las dos medianas de los anillos.
- Cada indicador tiene su propia población válida. Un espacio vacío puede indicar un componente ausente o menos de diez municipios en alguno de los grupos.
- Los terciles se recalculan para el año y territorio seleccionados; los empates permanecen juntos.
- La cobertura conserva año, territorio y categoría e ignora filtros de capacidades.
- Antes de 2019 no se imputan capacidades RENAMU. Las categorías del CSV se usan como referencia, sin inventar vigencia anual.
- Los SVG reaccionan a filtros, aunque sus elementos internos no permiten seleccionar grupos. Los arcos llegan a 100 %, conservando el valor numérico completo.
- Las diferencias entre grupos describen asociaciones, no causalidad.

## Cortes y límites

**2017:** hay emisión y contribuyentes SISMEPRE, pero no recaudación compatible para I01. I02–I04 sí pueden calcularse cuando sus componentes son válidos.

**2024:** existen respuestas RENAMU con banderas VFI inconsistentes. Se conservan como faltantes conforme a las reglas del diccionario; esto reduce la cobertura, especialmente del área coactiva.

**2025:** SISMEPRE mezcla definiciones de insoluto e insoluto más reajuste. Una comparación interanual necesita considerar esa diferencia.

**2026 es parcial:** caja SIAF y SISMEPRE se alinean hasta junio; el PIM disponible corresponde al corte reportado de noviembre. No se presenta como un PIM de junio. No hay saldos SISMEPRE 2026 compatibles, por lo que I08 queda sin dato; no se arrastran saldos de 2025.

Para canales de pago se utilizan cuatro canales comunes a todas las ediciones. La billetera digital de ediciones posteriores se conserva aparte.

## Validación

Se procesó el bloque de indicadores y sus dimensiones en una base temporal del motor de Power BI Desktop, separada del informe abierto. Las 104 medidas se ejecutaron sin errores. El resultado de 2022 pasó 60 controles independientes; la ampliación de datos pasó 791 313 comparaciones. Diez ejercicios y los tramos de las cinco ediciones RENAMU pasaron 452 comprobaciones DAX independientes.

Evidencias: `calidad/powerbi_predial/ResultadosDAX.json`, `ContrasteIndependienteDAX.json`, `RevisionEstatica.json` y `calidad/renamu_multianual/ContrasteIndependiente.json`, `ContrasteDAXporAno.json`.

Los esquemas, referencias y márgenes se verifican estáticamente. La apariencia completa de las seis páginas en Desktop sigue pendiente de revisión porque el control del escritorio no está disponible. Las pruebas del motor no sustituyen esa revisión visual.

## Ajustes para exponer

Las tarjetas distinguen municipios validos y universo del ambito. Cada pagina incluye tres frases dinamicas sobre cobertura, calculo y limites del periodo. Las tablas tienen encabezados cortos y anchos explicitos. Las paginas 3 y 5 usan tres tramos exhaustivos de cobro en lugar de dispersiones comprimidas por extremos. I06 muestra 0 % cuando no hay exitos y el denominador es positivo; I08 avisa cuando falta el saldo.

Guion con ejemplos: `documentacion/Guion_dashboards_multianual.md`. Los 104 calculos DAX pasaron sin errores; 74 controles independientes verifican los nuevos tramos, ceros y faltantes. La ultima prueba nativa reproceso solo las tablas implicadas en los indicadores, sus dimensiones y auxiliares. Las tablas historicas de Gold no cambiaron. Falta revisar el lienzo actualizado completo en Desktop.

## RENAMU 2019–2021

Las equivalencias de las ediciones antiguas se documentan en `documentacion/RENAMU_2019_2021.md`. En 2019 el personal total incluye locación de servicios, presentada aparte desde 2020. El diccionario 2021 tiene una discrepancia temporal en la etiqueta de P19M_T; se documenta la interpretación según el bloque. El panel de la página 5 muestra estas advertencias al elegir esos años.
