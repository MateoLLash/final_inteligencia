# Indicadores de los seis dashboards vigentes

Esta guía describe el modelo existente. La definición revisada para reorganizar las páginas e incorporar gestión municipal está en `Indicadores_municipales_validados.docx`; sus nuevos atributos y medidas aún deben implementarse. El mapeo de variables está en `Mapeo_variables_gestion.json` y la evidencia en `calidad/indicadores/ValidacionGestion.json`.

Esta guía corresponde al modelo Parquet actual y reemplaza la propuesta inicial que todavía indicaba que faltaba el CSV de categorías. Las fórmulas DAX completas están en `powerbi/Medidas.dax`.

Los filtros comunes son año, departamento, municipalidad y categoría. UBIGEO conecta las municipalidades con los hechos. Las categorías pendientes conservan sus ingresos y se muestran como “Sin categoria identificada”. Los importes no deben sumarse entre diferentes ejercicios para interpretar presupuesto o saldos de un año.

## 1. Presupuesto y ejecución de ingresos

Fuente: SIAF; `MONTO_PIA`, `MONTO_PIM`, `MONTO_RECAUDADO`. Gold: FactPresupuesto y FactRecaudacion.

| Indicador | Cálculo e interpretación |
|---|---|
| PIA | Suma del presupuesto inicial del año seleccionado. Cuánto se previó ingresar al comienzo del ejercicio. |
| PIM | Suma del presupuesto modificado del año. Presupuesto actualizado según el corte de la fuente. |
| Ingresos recaudados | Suma de Recaudado para el periodo y filtros elegidos. Incluye todos los conceptos seleccionados, también saldos de balance cuando corresponda. |
| Avance de recaudación | Recaudado / PIM × 100. Puede superar 100%; un denominador cero devuelve vacío mediante DIVIDE. |

## 2. Evolución mensual e interanual

Fuente: SIAF; año, mes y monto recaudado. Gold: FactRecaudacion, DimFecha y DimAno.

| Indicador | Cálculo e interpretación |
|---|---|
| Recaudación mensual | Suma de recaudado en cada mes. Muestra la distribución temporal del ingreso registrado. |
| Recaudación acumulada | Suma desde enero hasta la fecha límite del contexto seleccionado, dentro del mismo año. |
| Variación interanual | (Actual comparable − anterior comparable) / anterior comparable × 100. Usa los mismos meses y municipalidades presentes en ambos ejercicios. El corte parcial se controla en DimAno. |
| Participación del mes | Recaudación del contexto mensual / total del periodo seleccionado × 100. Sin selección de un mes, la tarjeta puede mostrar 100%; el gráfico por mes aporta el detalle. |

## 3. Composición de los ingresos municipales

Fuente: SIAF; fuente de financiamiento, rubro, genérica y monto recaudado. Gold: FactRecaudacion y sus dimensiones de clasificadores.

| Indicador | Cálculo e interpretación |
|---|---|
| Recaudación por fuente | Suma de recaudado agrupada por fuente de financiamiento. |
| Recaudación por rubro | Suma de recaudado agrupada por rubro. |
| Participación del rubro | Recaudado del contexto del rubro / total de los rubros seleccionados × 100. Sin seleccionar un rubro puede mostrar 100%. |
| Participación de impuestos | Recaudado con genérica 1 / ingreso total sin filtro de genérica × 100. Muestra el peso de los impuestos dentro del total seleccionado. |

## 4. Comparación territorial y brechas

Fuente: SIAF y dimensión municipal integrada con RENAMU y categorías. Gold: FactRecaudacion, FactPresupuesto y DimMunicipalidad.

| Indicador | Cálculo e interpretación |
|---|---|
| Recaudación por municipalidad | Suma de recaudado para cada UBIGEO. Permite comparar territorio o entidades. |
| Avance municipal | Recaudado / PIM × 100 para la municipalidad o selección. En el total es la razón de las sumas, no el promedio simple de porcentajes municipales. |
| Brecha frente al PIM | PIM − recaudado. Una brecha negativa indica que el ingreso registrado superó el PIM del contexto. |
| Municipalidades con recaudación | Cuenta UBIGEO con suma de recaudado mayor que cero en el contexto. No equivale automáticamente a todas las municipalidades del país. |

## 5. Recaudación del impuesto predial

Fuente: SISMEPRE, conceptos de recaudación actual y anterior, ordinaria y coactiva. Gold: FactPredialAnual. El pipeline utiliza títulos de formulario y selecciona un corte, evitando sumar resumen anual y meses del mismo periodo.

| Indicador | Cálculo e interpretación |
|---|---|
| Predial del ejercicio actual | ActualOrdinaria + ActualCoactiva. Cobranza correspondiente al ejercicio actual reportado. |
| Predial de ejercicios anteriores | AnteriorOrdinaria + AnteriorCoactiva. Recuperación de obligaciones de ejercicios previos. |
| Predial total reportado | Predial actual + predial anterior. Total de las entidades y cortes con reporte disponible. |
| Participación de recuperación anterior | Predial anterior / predial total × 100. Peso de la recuperación de obligaciones anteriores. |

Indicador adicional de cobertura: municipalidades con reporte predial = UBIGEO distintos de FactPredialAnual. La ausencia de reporte no debe convertirse en cero. Las cifras SISMEPRE no se asumen idénticas a las del concepto predial SIAF sin conciliación específica.

## 6. Saldos por cobrar del impuesto predial

Fuente: SISMEPRE, saldos ordinarios y coactivos. Gold: FactSaldosPredial. Es una fotografía del corte seleccionado, no una entrada de dinero ni un saldo que deba acumularse entre años.

| Indicador | Cálculo e interpretación |
|---|---|
| Saldo ordinario | Suma de SaldoOrdinario. Pendiente reportado por la vía ordinaria. |
| Saldo coactivo | Suma de SaldoCoactivo. Pendiente reportado por la vía coactiva. |
| Saldo predial total | Saldo ordinario + saldo coactivo. Total pendiente del corte disponible. |
| Participación del saldo coactivo | Saldo coactivo / saldo total × 100. Qué parte del pendiente está en la vía coactiva. |

Indicador adicional de cobertura: municipalidades con reporte de saldos = UBIGEO distintos de FactSaldosPredial.

## Límites para interpretar y presentar

SIAF cubre 2009–2026 y 2026 es parcial. Las versiones Diario/Mensual no se suman entre sí. SISMEPRE mantiene cobertura y cortes propios. Las categorías A–G son las recibidas, sin atribuir una vigencia anual no documentada. No se construyen indicadores de trabajadores o software a partir de variables RENAMU codificadas sin su diccionario.

Las pruebas de datos no sustituyen la actualización y comprobación de filtros en Power BI Desktop, que permanece pendiente para la conexión Parquet.
