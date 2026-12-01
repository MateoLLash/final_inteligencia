# Tabla de indicadores por dashboard

**Distribución acordada: solo el dashboard 1 utiliza SIAF.** Los dashboards 2 y 5 utilizan RENAMU, los 3 y 4 SISMEPRE y el 6 combina RENAMU con SISMEPRE.

Esta matriz resume los **24 indicadores principales**, cuatro por dashboard, del documento [Indicadores municipales con campos validados](Indicadores_municipales_validados.docx).

**Estado del trabajo:** los campos y reglas están definidos y se realizaron cálculos de validación. Las nuevas variables de gestión y la reorganización de las páginas todavía deben incorporarse a Silver/Gold y Power BI. Una definición validada no significa que su medida DAX ya esté implementada.


## Antes de leer las fórmulas

**Una variable es un dato que usamos en la operación.** Puede ser un valor que ya viene en una columna o un resultado que calculamos a partir de varias filas.

| Expresión | Qué hacemos realmente |
|---|---|
| Sumar importes | Elegimos las filas del año y municipalidades requeridos y sumamos una columna monetaria. |
| Contar municipalidades | Contamos UBIGEO diferentes que cumplen la condición; no contamos filas repetidas. |
| Numerador | Cantidad que queremos comparar: por ejemplo, recaudado o municipalidades con sistema. |
| Denominador | Base de comparación: por ejemplo, PIM o municipalidades con respuesta válida. No siempre son personas ni municipalidades. |
| Filtrar | Conservar para el cálculo solo un año, mes, territorio, categoría o condición. |
| Agrupar | Separar filas por una característica —por ejemplo mes— y calcular cada grupo. |
| Universo comparable | Municipalidades que tienen todos los datos necesarios para ese indicador y periodo. |

**Orden de lectura:** revisa la matriz general y usa **Ver pasos** en la columna Cálculo. Las explicaciones detalladas están al final de este mismo archivo. Los ejemplos pequeños son inventados para practicar; las comprobaciones con datos reales se identifican en una sección separada.

## Vista general

| Dashboard | Fuente principal | Pregunta que responde |
|---|---|---|
| 1 Presupuesto y ejecución municipal | SIAF | ¿Cuánto se presupuestó ingresar y cuánto se registró como recaudado? |
| 2 Facilidades de pago de tributos y servicios | RENAMU 2022 | ¿Qué opciones de pago ofrecen las municipalidades? |
| 3 Recaudación del impuesto predial | SISMEPRE | ¿Cuánto predial se cobra del ejercicio y cuánto se recupera de años anteriores? |
| 4 Saldos y seguimiento de cobranza | SISMEPRE | ¿Cuánto queda pendiente y cómo se distribuye entre las vías de cobranza? |
| 5 Capacidad tributaria y herramientas | RENAMU 2022 | ¿Con qué personal y herramientas cuentan las municipalidades? |
| 6 Gestión y resultados para el seguimiento | SISMEPRE + RENAMU | ¿Qué diferencias y casos requieren seguimiento al relacionar capacidad y resultados? |

## Dashboard 1 Presupuesto y ejecución municipal

**Pregunta:** ¿Cuánto se presupuestó ingresar y cuánto se registró como recaudado?

**Periodo:** Un ejercicio seleccionado de SIAF 2009–2026. El presupuesto se interpreta anualmente. 2026 es parcial.

| ID | Indicador | Qué mide | Cálculo | Fuente y campos | Estado y observaciones |
|---|---|---|---|---|---|
| 1.1 | Presupuesto inicial de ingresos | Monto previsto al iniciar el ejercicio. |Suma de MONTO_PIA del año y municipalidades seleccionados. [Ver pasos](#calculo-1-1) | SIAF · FactPresupuesto[PIA]. | Calculable con Gold actual; medida base existente. |
| 1.2 | Presupuesto modificado de ingresos | Presupuesto actualizado según el corte de la fuente. |Suma de MONTO_PIM del ejercicio seleccionado. [Ver pasos](#calculo-1-2) | SIAF · FactPresupuesto[PIM]. | Calculable con Gold actual; medida base existente. |
| 1.3 | Ingresos registrados como recaudados | Importe registrado para el periodo y conceptos seleccionados. Puede incluir transferencias y saldos de balance; no equivale únicamente a impuestos cobrados a vecinos. |Suma de MONTO_RECAUDADO. [Ver pasos](#calculo-1-3) | SIAF · FactRecaudacion[Recaudado]. | Calculable con Gold actual; medida base existente. |
| 1.4 | Avance frente al presupuesto modificado | Proporción del PIM alcanzada por los ingresos registrados. |Recaudado / PIM × 100. Si el denominador es cero o falta, mostrar sin dato. [Ver pasos](#calculo-1-4) | SIAF · Medidas de recaudado y PIM. | Calculable con Gold actual; medida base existente. |

## Dashboard 2 Facilidades de pago de tributos y servicios

**Pregunta:** ¿Qué opciones de pago de tributos y servicios ofrecen las municipalidades?

**Periodo:** RENAMU 2022. Se mide disponibilidad declarada, no pagos efectuados ni importe recaudado por canal.

| ID | Indicador | Qué mide | Cálculo | Fuente y campos | Estado y observaciones |
|---|---|---|---|---|---|
| 2.1 | Pago en efectivo en ventanilla | Municipalidades que declaran ofrecer pago en efectivo en la ventanilla municipal. | UBIGEO con VFI_P31=1 y P31_1=1 / UBIGEO con VFI_P31=1 y P31_1 en {0,1} × 100. Mostrar también el conteo afirmativo. [Ver pasos](#calculo-2-1) | RENAMU 2022: VFI_P31, P31_1 y Ubigeo. Código 1=Sí; 0=No. Diccionario oficial, página 21. | 1.815 de 1.874 entidades: 96,85 %. Cada modalidad se cuenta por separado; pueden coexistir. Nuevos atributos y medidas pendientes de implementar. |
| 2.2 | Pago con tarjeta en ventanilla | Municipalidades que declaran ofrecer pago con tarjeta de crédito o débito en la ventanilla municipal. | UBIGEO con VFI_P31=1 y P31_2=2 / UBIGEO con VFI_P31=1 y P31_2 en {0,2} × 100. Mostrar también el conteo afirmativo. [Ver pasos](#calculo-2-2) | RENAMU 2022: VFI_P31, P31_2 y Ubigeo. Código 2=Sí; 0=No. Diccionario oficial, página 21. | 144 de 1.874 entidades: 7,68 %. Cada modalidad se cuenta por separado; pueden coexistir. Nuevos atributos y medidas pendientes de implementar. |
| 2.3 | Pago por la página web municipal | Municipalidades que declaran ofrecer pago en línea a través de la página web de la municipalidad. | UBIGEO con VFI_P31=1 y P31_3=3 / UBIGEO con VFI_P31=1 y P31_3 en {0,3} × 100. Mostrar también el conteo afirmativo. [Ver pasos](#calculo-2-3) | RENAMU 2022: VFI_P31, P31_3 y Ubigeo. Código 3=Sí; 0=No. Diccionario oficial, página 21. | 51 de 1.874 entidades: 2,72 %. Cada modalidad se cuenta por separado; pueden coexistir. Nuevos atributos y medidas pendientes de implementar. |
| 2.4 | Pago mediante instituciones financieras | Municipalidades que declaran ofrecer pago mediante bancos, agentes, cajas municipales u otras instituciones financieras. | UBIGEO con VFI_P31=1 y P31_4=4 / UBIGEO con VFI_P31=1 y P31_4 en {0,4} × 100. Mostrar también el conteo afirmativo. [Ver pasos](#calculo-2-4) | RENAMU 2022: VFI_P31, P31_4 y Ubigeo. Código 4=Sí; 0=No. Diccionario oficial, página 21. | 407 de 1.874 entidades: 21,72 %. Cada modalidad se cuenta por separado; pueden coexistir. Nuevos atributos y medidas pendientes de implementar. |

**Lectura:** estas preguntas admiten varias modalidades por municipalidad. Una entidad puede aparecer en más de un indicador y los porcentajes no tienen que sumar 100 %. Un código 0 solo cuenta como No cuando VFI_P31=1; si no informó, se excluye del denominador.

## Dashboard 3 Recaudación del impuesto predial

**Pregunta:** ¿Cuánto predial se cobra del ejercicio y cuánto se recupera de años anteriores?

**Periodo:** Año estadístico y corte SISMEPRE seleccionados. No confundir año estadístico con año de aplicación ni sumar resumen anual con meses.

| ID | Indicador | Qué mide | Cálculo | Fuente y campos | Estado y observaciones |
|---|---|---|---|---|---|
| 3.1 | Predial del ejercicio actual | Cobranza de obligaciones del ejercicio estadístico seleccionado. |MON_RECAUDACTUAL_ORDIN + MON_RECAUDACTUAL_COAC, sumados para el corte elegido. [Ver pasos](#calculo-3-1) | SISMEPRE · rentas_esat_estadistica_atm.csv → FactPredialAnual[ActualOrdinaria, ActualCoactiva]. | Calculable con Gold actual; medida base existente. |
| 3.2 | Recuperación de ejercicios anteriores | Cobranza correspondiente a obligaciones de ejercicios previos. |MON_RECAUDANTER_ORDI + MON_RECAUDANTER_COAC. [Ver pasos](#calculo-3-2) | SISMEPRE · FactPredialAnual[AnteriorOrdinaria, AnteriorCoactiva]. | Calculable con Gold actual; medida base existente. |
| 3.3 | Predial total reportado | Total de los cuatro componentes de cobranza seleccionados. |Predial actual + recuperación anterior. No añadir nuevamente componentes que puedan estar incluidos. [Ver pasos](#calculo-3-3) | SISMEPRE · Los cuatro campos de FactPredialAnual. | Calculable con Gold actual; medida base existente. |
| 3.4 | Participación de recuperación anterior | Proporción del predial cobrado que corresponde a obligaciones anteriores. |Recuperación anterior / predial total reportado × 100. [Ver pasos](#calculo-3-4) | SISMEPRE · Medidas anteriores, con el mismo universo y corte. | Calculable con Gold actual; medida base existente. |

## Dashboard 4 Saldos y seguimiento de cobranza

**Pregunta:** ¿Cuánto queda pendiente y cómo se distribuye entre las vías de cobranza?

**Periodo:** Un año estadístico y un mismo corte SISMEPRE. No acumular saldos de varios meses o años.

| ID | Indicador | Qué mide | Cálculo | Fuente y campos | Estado y observaciones |
|---|---|---|---|---|---|
| 4.1 | Saldo predial ordinario | Saldo pendiente reportado por la vía ordinaria al corte seleccionado. |Suma de MON_SALDOPREDIAL_ORD en un mismo corte. [Ver pasos](#calculo-4-1) | SISMEPRE · rentas_esat_estadistica_atm.csv → FactSaldosPredial[SaldoOrdinario]. | Calculable con Gold actual; medida base existente. |
| 4.2 | Saldo predial coactivo | Saldo pendiente reportado por la vía coactiva al mismo corte. |Suma de MON_SALDOPREDIAL_COAC. [Ver pasos](#calculo-4-2) | SISMEPRE · FactSaldosPredial[SaldoCoactivo]. | Calculable con Gold actual; medida base existente. |
| 4.3 | Saldo predial total | Total de los componentes ordinario y coactivo según la definición de la fuente. |Saldo ordinario + saldo coactivo, conservando el mismo corte y verificando componentes excluyentes. [Ver pasos](#calculo-4-3) | SISMEPRE · Los dos campos de FactSaldosPredial. | Calculable con Gold actual; medida base existente. |
| 4.4 | Participación del saldo coactivo | Parte del saldo total reportado que se encuentra en la vía coactiva. |Saldo coactivo / saldo predial total × 100. [Ver pasos](#calculo-4-4) | SISMEPRE · Medidas anteriores. | Calculable con Gold actual; medida base existente. |

## Dashboard 5 Capacidad tributaria y herramientas

**Pregunta:** ¿Con qué personal y herramientas cuentan las municipalidades?

**Periodo:** RENAMU 2022. El personal principal corresponde al 31 de marzo de 2022; los atributos informáticos se mantienen con referencia 2022.

| ID | Indicador | Qué mide | Cálculo | Fuente y campos | Estado y observaciones |
|---|---|---|---|---|---|
| 5.1 | Personal exclusivo de administración tributaria | Personas dedicadas exclusivamente al área tributaria, observadas al 31 de marzo de 2022. |Suma de P32_2_T para VFI_P32=1 y P32=1, con cantidad válida no negativa y total igual a mujeres más hombres. [Ver pasos](#calculo-5-1) | RENAMU: VFI_P32, P32, P32_2_T, P32_2_M y P32_2_H. Diccionario, p. 21. | Se verificaron 10.020 personas y 1.184 entidades que declaran personal exclusivo. Las entidades sin personal no se confunden con no respuesta. Nueva medida pendiente. |
| 5.2 | Municipalidades con sistema de rentas | Proporción que declara un sistema informático para rentas y administración tributaria. |UBIGEO con P17_7=7 / UBIGEO con VFI_P17=1 y P17_7 en {0,7} × 100. [Ver pasos](#calculo-5-2) | RENAMU 2022: VFI_P17 y P17_7. Código 7=Sí; 0=No. Diccionario, p. 5. | 849 de 1.874: 45,30 %. No implica que sea software propio. Nueva medida pendiente. |
| 5.3 | Municipalidades que declaran SRTM | Proporción que declara utilizar el Sistema de Recaudación Tributaria Municipal. |UBIGEO con P16_5=5 / UBIGEO con VFI_P16=1 y P16_5 en {0,5} × 100. [Ver pasos](#calculo-5-3) | RENAMU 2022: VFI_P16 y P16_5. Código 5=Sí; 0=No. Diccionario, p. 5. | 256 de 1.874: 13,66 %. No sumar esta cifra al sistema de rentas: las características pueden coexistir. Nuevos atributos/medidas pendientes de incorporar al modelo. |
| 5.4 | Municipalidades con sistema de catastro | Proporción que declara una herramienta informática de catastro. |UBIGEO con P17_8=8 / UBIGEO con VFI_P17=1 y P17_8 en {0,8} × 100. [Ver pasos](#calculo-5-4) | RENAMU 2022: VFI_P17 y P17_8. Código 8=Sí; 0=No. Diccionario, p. 5. | 255 de 1.874: 13,61 %. Tener área de catastro y tener sistema informático son atributos diferentes. Nuevos atributos/medidas pendientes de incorporar al modelo. |

## Dashboard 6 Gestión y resultados para el seguimiento

**Pregunta:** ¿Qué diferencias y casos requieren seguimiento al relacionar capacidad y resultados?

**Periodo:** Comparaciones 2022 con UBIGEO comunes. El predial anual se relaciona con personal observado en marzo de 2022; no representa personal promedio anual.

| ID | Indicador | Qué mide | Cálculo | Fuente y campos | Estado y observaciones |
|---|---|---|---|---|---|
| 6.1 | Predial por trabajador exclusivo observado | Razón entre predial anual reportado 2022 y personal tributario observado en marzo de 2022. |Suma de predial actual y anterior de los UBIGEO comparables / suma de P32_2_T de esos mismos UBIGEO con personal mayor que cero. [Ver pasos](#calculo-6-1) | FactPredialAnual 2022 + RENAMU P32_2_T válido. Clave: UBIGEO. | Universo: 505 entidades. Razón: S/ 256.348,91 por trabajador observado. Es una razón con una plantilla puntual, no productividad anual ajustada. Nuevos atributos/medidas pendientes de incorporar al modelo. |
| 6.2 | Predial promedio según sistema de rentas | Comparación descriptiva del ingreso predial entre entidades que declaran sistema de rentas y las que declaran no tenerlo. |Para cada grupo: predial anual 2022 / número de UBIGEO del grupo con reporte financiero y atributo válido. Presentar ambos promedios y tamaños. [Ver pasos](#calculo-6-2) | FactPredialAnual 2022 + RENAMU VFI_P17 y P17_7. | Sí: 423 entidades, promedio S/ 4.816.647,63. No: 152, S/ 1.503.726,85. Comparar dentro de categorías cuando haya casos suficientes. Nuevos atributos/medidas pendientes de incorporar al modelo. |
| 6.3 | Saldo coactivo en entidades sin área declarada | Parte del saldo coactivo comparable situada en municipalidades que declaran no tener área de ejecución coactiva. Es una señal para revisar contexto y registros. |SaldoCoactivo 2022 de UBIGEO con P33A=3 / SaldoCoactivo 2022 de UBIGEO con VFI_P33=1 y P33A en {1,2,3} × 100. [Ver pasos](#calculo-6-3) | FactSaldosPredial 2022 + RENAMU VFI_P33 y P33A. Códigos 1 y 2=Tiene; 3=No tiene. Diccionario, p. 21. | Universo: 740 entidades. Importe en grupo sin área: S/ 7.424.298,54; participación 0,59 %. No demuestra incumplimiento ni ausencia total de acciones de cobranza. Nuevos atributos/medidas pendientes de incorporar al modelo. |
| 6.4 | Cobertura del cruce RENAMU y SISMEPRE | Parte del universo RENAMU con recaudación predial disponible en los cortes SISMEPRE seleccionados. | UBIGEO comunes / UBIGEO RENAMU × 100. [Ver pasos](#calculo-6-4) | RENAMU Ubigeo y FactPredialAnual[Ano, UBIGEO], 2022. | 575 / 1.874 = 30,68 %. No requiere SIAF; nueva medida pendiente. |

## Reglas comunes para interpretar las tablas

- **Unidad de conteo:** municipalidades identificadas por UBIGEO. No contar filas de candidatos o respuestas repetidas como entidades distintas.
- **Divisiones:** si falta el denominador o es cero, mostrar sin dato. Calcular porcentajes globales como cociente de totales, no como promedio simple de porcentajes municipales.
- **Cobertura:** usar las mismas municipalidades en numerador y denominador. Una ausencia de reporte no equivale a cero. Mostrar cuántas entidades participan en cada comparación.
- **Temporalidad:** no extender características RENAMU 2022 a todos los años. Distinguir personal al cierre de 2021 (`P32_1_T`) de personal en marzo de 2022 (`P32_2_T`).
- **Interpretación:** los ingresos SIAF no son exclusivamente impuestos. Los saldos pendientes no son ingresos cobrados. Una asociación entre herramientas y recaudación no demuestra causalidad.
- **Categorías pendientes:** conservar sus importes en el total general; al seleccionar únicamente A–G quedan fuera de esa selección. No inventar una categoría.
- **Sistemas RENAMU:** los códigos afirmativos dependen del campo: `P16_5=5`, `P17_7=7`, `P17_8=8`. Comprobar el indicador de informante correspondiente y conservar desconocidos como tales.

## Sustento y trazabilidad

| Recurso | Qué permite comprobar |
|---|---|
| [Documento Word validado](Indicadores_municipales_validados.docx) | Definiciones completas, criterios y evidencia de validación. |
| [Mapeo de variables](Mapeo_variables_gestion.json) | Campos exactos, códigos y referencias temporales. |
| [Validación de gestión](../calidad/indicadores/ValidacionGestion.json) | Coberturas, cantidades verificadas y conflictos detectados. |
| [Diccionario oficial RENAMU 2022](fuentes/Diccionario_RENAMU_2022_INEI.pdf) | Significado de los campos; páginas físicas 5 y 21 para los atributos seleccionados. |


## Explicación de los cálculos paso a paso

### De dónde salen los nombres de las variables

El archivo original es la fuente. Silver convierte tipos, valida y selecciona registros. Gold organiza las tablas que consulta el modelo. Una medida combina esas columnas según los filtros.

| Variable usada | Columna original | Qué hace el pipeline | Nombre disponible en Gold |
|---|---|---|---|
| PIA | SIAF `MONTO_PIA` | Convierte a decimal y suma por año, UBIGEO, SEC_EJEC, fuente, rubro y genérica; el mes no forma parte de esta tabla. | `FactPresupuesto[PIA]` |
| PIM | SIAF `MONTO_PIM` | Misma agrupación presupuestaria. | `FactPresupuesto[PIM]` |
| Recaudado | SIAF `MONTO_RECAUDADO` | Convierte a decimal y suma por año, mes, UBIGEO, SEC_EJEC y clasificadores. | `FactRecaudacion[Recaudado]` |
| Actual ordinaria | SISMEPRE `MON_RECAUDACTUAL_ORDIN` | Selecciona el corte de recaudación y agrega cuando corresponde. | `FactPredialAnual[ActualOrdinaria]` |
| Actual coactiva | SISMEPRE `MON_RECAUDACTUAL_COAC` | Mismo tratamiento, sin mezclar formularios de saldos o emisión. | `FactPredialAnual[ActualCoactiva]` |
| Anterior ordinaria | SISMEPRE `MON_RECAUDANTER_ORDI` | Conserva cobranza de obligaciones anteriores en la vía ordinaria. | `FactPredialAnual[AnteriorOrdinaria]` |
| Anterior coactiva | SISMEPRE `MON_RECAUDANTER_COAC` | Conserva cobranza de obligaciones anteriores en la vía coactiva. | `FactPredialAnual[AnteriorCoactiva]` |
| Saldo ordinario | SISMEPRE `MON_SALDOPREDIAL_ORD` | Selecciona el corte del concepto saldos. | `FactSaldosPredial[SaldoOrdinario]` |
| Saldo coactivo | SISMEPRE `MON_SALDOPREDIAL_COAC` | Mismo corte de saldos y componente coactivo. | `FactSaldosPredial[SaldoCoactivo]` |
| Personal tributario | RENAMU `P32_2_T` | Se valida el informante, la declaración de personal, el valor numérico y T = M + H. Referencia: 31-03-2022. | Validado en perfiles; todavía pendiente de incorporar a Gold. |
| Sistema de rentas | RENAMU `P17_7` | Se interpreta con `VFI_P17`: 7 = Sí; 0 = No. | Validado; nuevo atributo pendiente de publicar. |
| SRTM | RENAMU `P16_5` | Se interpreta con `VFI_P16`: 5 = Sí; 0 = No. | Validado; nuevo atributo pendiente de publicar. |
| Sistema de catastro | RENAMU `P17_8` | Se interpreta con `VFI_P17`: 8 = Sí; 0 = No. | Validado; nuevo atributo pendiente de publicar. |
| Área de ejecución coactiva | RENAMU `P33A` | Con `VFI_P33=1`: 1 y 2 = tiene área; 3 = no tiene. | Validado; nuevo atributo pendiente de publicar. |
| Pago en efectivo en ventanilla | RENAMU `P31_1` y `VFI_P31` | Validar informante y códigos: 1=Sí; 0=No. Contar UBIGEO distintos. | Validado; nuevo atributo pendiente de publicar en Gold. |
| Pago con tarjeta en ventanilla | RENAMU `P31_2` y `VFI_P31` | Validar informante y códigos: 2=Sí; 0=No. Contar UBIGEO distintos. | Validado; nuevo atributo pendiente de publicar en Gold. |
| Pago por la página web municipal | RENAMU `P31_3` y `VFI_P31` | Validar informante y códigos: 3=Sí; 0=No. Contar UBIGEO distintos. | Validado; nuevo atributo pendiente de publicar en Gold. |
| Pago mediante instituciones financieras | RENAMU `P31_4` y `VFI_P31` | Validar informante y códigos: 4=Sí; 0=No. Contar UBIGEO distintos. | Validado; nuevo atributo pendiente de publicar en Gold. |

**PIA y PIM vienen informados en SIAF.** El proyecto no calcula PIA como recaudado ni PIM como una fórmula entre otras columnas. Suma los componentes correspondientes según la estructura de la fuente. No se suman otra vez el total original y su equivalente Gold: son el mismo importe en etapas diferentes.

Los componentes SISMEPRE proceden de `rentas_esat_estadistica_atm.csv`; el catálogo `rentas_formulario.csv` ayuda a interpretar y seleccionar su concepto/corte. No se suman todas las filas originales indiscriminadamente porque un ejercicio puede estar repetido entre aplicaciones y periodos.

### Datos pequeños para practicar

**Las cantidades y municipalidades A, B, C y D de esta sección son ficticias.** No son resultados de tu proyecto. Todas las tablas siguientes comparten un ejemplo de 2022.

**SIAF simplificado.** Representa componentes de registros; no significa que el PIA se haya aprobado en el mes de cada fila. Los ejemplos del dashboard 1 filtran la municipalidad A.

| Municipalidad | Mes | Genérica | MONTO_PIA | MONTO_PIM | MONTO_RECAUDADO |
|---|---|---|---:|---:|---:|
| A | Enero | 1 | 600 | 900 | 300 |
| A | Febrero | 4 | 400 | 600 | 400 |
| A | Marzo | 1 | 0 | 0 | 500 |
| B | Enero | 1 | 800 | 900 | 500 |
| C | Enero | 1 | 300 | 400 | 350 |

**SISMEPRE de recaudación predial**, después de seleccionar un corte válido:

| Municipalidad | Actual ordinaria | Actual coactiva | Anterior ordinaria | Anterior coactiva |
|---|---:|---:|---:|---:|
| A | 600 | 100 | 150 | 50 |
| B | 300 | 0 | 100 | 0 |
| C | 200 | 0 | 100 | 0 |

**SISMEPRE de saldos**, en un mismo corte:

| Municipalidad | Saldo ordinario | Saldo coactivo |
|---|---:|---:|
| A | 300 | 100 |
| B | 150 | 200 |
| C | 50 | 0 |

**RENAMU de personal.** `VFI_P32=1` significa que informó la pregunta; `P32=1` que declara personal exclusivo y `P32=2` que declara no tenerlo. No son cantidades de trabajadores.

| Municipalidad | VFI_P32 | P32 | P32_2_T al 31-03-2022 |
|---|---:|---:|---:|
| A | 1 | 1 | 3 |
| B | 1 | 1 | 1 |
| C | 1 | 2 | No aplica según declaración |
| D | 1 | 1 | 2 |

**RENAMU de herramientas.** D no informó las preguntas de sistemas; sus códigos 0 no se interpretan como respuestas No porque sus indicadores de informante son 0.

| Municipalidad | VFI_P16 | P16_5 SRTM | VFI_P17 | P17_7 Rentas | P17_8 Catastro |
|---|---:|---:|---:|---:|---:|
| A | 1 | 5 | 1 | 7 | 8 |
| B | 1 | 0 | 1 | 0 | 0 |
| C | 1 | 0 | 1 | 7 | 0 |
| D | 0 | 0 | 0 | 0 | 0 |

**RENAMU de organización.** A tiene área coactiva dependiente de ATM (`P33A=1`); B declara no tener área (`P33A=3`); C tiene área independiente (`P33A=2`). Los tres informaron la pregunta (`VFI_P33=1`).

A, B y C tienen registros financieros en este ejemplo. D solo tiene información RENAMU. La ausencia financiera de D no se transforma en ingreso cero.


<a id="calculo-1-1"></a>

### 1.1 Presupuesto inicial de ingresos

**De dónde sale:** La columna `MONTO_PIA` ya viene en los CSV SIAF de Bronze. Silver la convierte en `monto_pia`; Gold guarda su suma por combinación presupuestaria como `FactPresupuesto[PIA]`.

**Cómo se obtiene:**

1. Elegir un único año y las municipalidades del análisis.
2. Seleccionar sus filas presupuestarias; sumar la columna PIA de todos los clasificadores incluidos.
3. No sumar PIA de años diferentes para representar un solo presupuesto.

**Ejemplo ficticio:** Para A: `600 + 400 + 0 = S/ 1.000`.

**Cómo leerlo:** Es presupuesto inicial informado, no dinero cobrado ni una estimación creada por el proyecto.

<a id="calculo-1-2"></a>

### 1.2 Presupuesto modificado de ingresos

**De dónde sale:** `MONTO_PIM` viene de SIAF. En Gold se llama `FactPresupuesto[PIM]`.

**Cómo se obtiene:**

1. Utilizar el mismo año y selección municipal del PIA.
2. Sumar los valores PIM de las filas correspondientes.
3. Conservar los ajustes que existan en los datos; no calcular PIM como PIA más recaudado.

**Ejemplo ficticio:** Para A: `900 + 600 + 0 = S/ 1.500`.

**Cómo leerlo:** El presupuesto actualizado informado es S/ 1.500; su diferencia frente al PIA del ejemplo es S/ 500.

<a id="calculo-1-3"></a>

### 1.3 Ingresos registrados como recaudados

**De dónde sale:** `MONTO_RECAUDADO` viene de SIAF y se agrega en Gold como `FactRecaudacion[Recaudado]`.

**Cómo se obtiene:**

1. Elegir año, meses, municipalidades y conceptos de ingreso.
2. Sumar Recaudado únicamente en esas filas.
3. Si se incluyen todos los conceptos, conservar esa misma definición al describir el total.

**Ejemplo ficticio:** Para A, enero a marzo: `300 + 400 + 500 = S/ 1.200`.

**Cómo leerlo:** Es ingreso registrado para la selección. No equivale automáticamente a predial, ingresos propios ni nuevos impuestos.

<a id="calculo-1-4"></a>

### 1.4 Avance frente al presupuesto modificado

**De dónde sale:** `Recaudado` es el resultado de 1.3 y `PIM` el de 1.2. No hace falta una columna original llamada Avance.

**Cómo se obtiene:**

1. Obtener ambos totales para el mismo año, municipalidades y clasificadores compatibles.
2. Dividir el recaudado entre el PIM anual y multiplicar por 100.
3. Si falta PIM o es cero, dejar sin dato. Un filtro de meses restringe el ingreso observado, no convierte el PIM anual en mensual.

**Ejemplo ficticio:** `1.200 / 1.500 × 100 = 80 %`.

**Cómo leerlo:** Se ha registrado un ingreso equivalente al 80 % del PIM. Un resultado superior a 100 % es posible.


**RENAMU de modalidades de pago, ejemplo ficticio.** En A, B y C `VFI_P31=1`; D no informó y tiene `VFI_P31=0`.

| Municipalidad | P31_1 Efectivo | P31_2 Tarjeta | P31_3 Web | P31_4 Entidad financiera |
|---|---:|---:|---:|---:|
| A | 1 | 2 | 3 | 4 |
| B | 1 | 0 | 0 | 4 |
| C | 0 | 2 | 0 | 0 |
| D | Sin dato | Sin dato | Sin dato | Sin dato |

Los valores 1, 2, 3 y 4 son los códigos afirmativos de cada columna; no cantidades de medios de pago.

<a id="calculo-2-1"></a>

### 2.1 Pago en efectivo en ventanilla

**De dónde sale:** `RENAMU/Base_RENAMU_2022_f.csv`, columnas `VFI_P31`, `P31_1` y `Ubigeo`. El diccionario oficial identifica la opción de pago en efectivo en la ventanilla municipal.

**Cómo se obtiene:**

1. Conservar el año de referencia 2022 y el territorio o categoría seleccionados.
2. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_1=1`: este es el numerador.
3. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_1` en `{0,1}`: este es el denominador de respuestas válidas Sí y No.
4. Dividir numerador entre denominador y multiplicar por 100. Si falta un denominador válido, mostrar sin dato.

**Ejemplo ficticio:** A y B ofrecen efectivo: 2. A, B y C informaron: 3. `2 / 3 × 100 = 66,67 %`. D no entra porque no informó.

**Cómo leerlo:** porcentaje de municipalidades que ofrecen esta modalidad, no porcentaje de pagos ni de soles recaudados por ella. El código 1 significa Sí, no 1 pagos o municipalidades. Una entidad puede ofrecer varias modalidades.

<a id="calculo-2-2"></a>

### 2.2 Pago con tarjeta en ventanilla

**De dónde sale:** `RENAMU/Base_RENAMU_2022_f.csv`, columnas `VFI_P31`, `P31_2` y `Ubigeo`. El diccionario oficial identifica la opción de pago con tarjeta de crédito o débito en la ventanilla municipal.

**Cómo se obtiene:**

1. Conservar el año de referencia 2022 y el territorio o categoría seleccionados.
2. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_2=2`: este es el numerador.
3. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_2` en `{0,2}`: este es el denominador de respuestas válidas Sí y No.
4. Dividir numerador entre denominador y multiplicar por 100. Si falta un denominador válido, mostrar sin dato.

**Ejemplo ficticio:** A y C ofrecen tarjeta: `2 / 3 × 100 = 66,67 %`. D no entra porque no informó.

**Cómo leerlo:** porcentaje de municipalidades que ofrecen esta modalidad, no porcentaje de pagos ni de soles recaudados por ella. El código 2 significa Sí, no 2 pagos o municipalidades. Una entidad puede ofrecer varias modalidades.

<a id="calculo-2-3"></a>

### 2.3 Pago por la página web municipal

**De dónde sale:** `RENAMU/Base_RENAMU_2022_f.csv`, columnas `VFI_P31`, `P31_3` y `Ubigeo`. El diccionario oficial identifica la opción de pago en línea a través de la página web de la municipalidad.

**Cómo se obtiene:**

1. Conservar el año de referencia 2022 y el territorio o categoría seleccionados.
2. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_3=3`: este es el numerador.
3. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_3` en `{0,3}`: este es el denominador de respuestas válidas Sí y No.
4. Dividir numerador entre denominador y multiplicar por 100. Si falta un denominador válido, mostrar sin dato.

**Ejemplo ficticio:** Solo A ofrece web: `1 / 3 × 100 = 33,33 %`. D no entra porque no informó.

**Cómo leerlo:** porcentaje de municipalidades que ofrecen esta modalidad, no porcentaje de pagos ni de soles recaudados por ella. El código 3 significa Sí, no 3 pagos o municipalidades. Una entidad puede ofrecer varias modalidades.

<a id="calculo-2-4"></a>

### 2.4 Pago mediante instituciones financieras

**De dónde sale:** `RENAMU/Base_RENAMU_2022_f.csv`, columnas `VFI_P31`, `P31_4` y `Ubigeo`. El diccionario oficial identifica la opción de pago mediante bancos, agentes, cajas municipales u otras instituciones financieras.

**Cómo se obtiene:**

1. Conservar el año de referencia 2022 y el territorio o categoría seleccionados.
2. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_4=4`: este es el numerador.
3. Contar UBIGEO diferentes con `VFI_P31=1` y `P31_4` en `{0,4}`: este es el denominador de respuestas válidas Sí y No.
4. Dividir numerador entre denominador y multiplicar por 100. Si falta un denominador válido, mostrar sin dato.

**Ejemplo ficticio:** A y B ofrecen instituciones financieras: `2 / 3 × 100 = 66,67 %`. D no entra porque no informó.

**Cómo leerlo:** porcentaje de municipalidades que ofrecen esta modalidad, no porcentaje de pagos ni de soles recaudados por ella. El código 4 significa Sí, no 4 pagos o municipalidades. Una entidad puede ofrecer varias modalidades.

<a id="calculo-3-1"></a>

### 3.1 Predial del ejercicio actual

**De dónde sale:** En `rentas_esat_estadistica_atm.csv`, `MON_RECAUDACTUAL_ORDIN` y `MON_RECAUDACTUAL_COAC`. Gold los denomina `ActualOrdinaria` y `ActualCoactiva` en `FactPredialAnual`.

**Cómo se obtiene:**

1. Seleccionar año estadístico, corte de recaudación y municipalidades.
2. Sumar el componente actual ordinario.
3. Sumar el actual coactivo y añadirlo al anterior resultado.

**Ejemplo ficticio:** Para A: `600 + 100 = S/ 700`.

**Cómo leerlo:** Son cobros correspondientes a obligaciones del ejercicio reportado. Ordinaria y coactiva describen la vía de cobranza.

<a id="calculo-3-2"></a>

### 3.2 Recuperación de ejercicios anteriores

**De dónde sale:** `MON_RECAUDANTER_ORDI` y `MON_RECAUDANTER_COAC`; en Gold, `AnteriorOrdinaria` y `AnteriorCoactiva`.

**Cómo se obtiene:**

1. Usar el mismo año estadístico, corte y municipalidades que en 3.1.
2. Sumar anterior ordinaria y anterior coactiva.
3. No confundir este dato con toda la recaudación del año calendario anterior: son cobros reportados ahora sobre obligaciones anteriores.

**Ejemplo ficticio:** Para A: `150 + 50 = S/ 200`.

**Cómo leerlo:** Del reporte seleccionado, S/ 200 provienen de recuperación de obligaciones de ejercicios previos.

<a id="calculo-3-3"></a>

### 3.3 Predial total reportado

**De dónde sale:** Combina los resultados 3.1 y 3.2; equivale a sumar los cuatro componentes de `FactPredialAnual`.

**Cómo se obtiene:**

1. Calcular predial actual.
2. Calcular recuperación anterior con el mismo universo y corte.
3. Sumar los dos resultados; no volver a sumar sus componentes por separado.

**Ejemplo ficticio:** Para A: actual 700 + anterior 200 = `S/ 900`. Para B: 300 + 0 + 100 + 0 = 400. Para C: 200 + 0 + 100 + 0 = 300.

**Cómo leerlo:** Es el total predial de las entidades con reporte seleccionado. No sumar anual y meses del mismo reporte ni asumir que coincide con el total SIAF.

<a id="calculo-3-4"></a>

### 3.4 Participación de recuperación anterior

**De dónde sale:** Numerador: recuperación anterior de 3.2. Denominador: predial total de 3.3.

**Cómo se obtiene:**

1. Obtener ambos importes para exactamente las mismas entidades y corte.
2. Dividir recuperación anterior entre total predial.
3. Multiplicar por 100; dejar sin dato si no existe un total válido o es cero.

**Ejemplo ficticio:** Para A: `200 / 900 × 100 = 22,22 %`.

**Cómo leerlo:** El 22,22 % del predial reportado corresponde a obligaciones anteriores. No es efectividad de cobranza frente a emisión.

<a id="calculo-4-1"></a>

### 4.1 Saldo predial ordinario

**De dónde sale:** `MON_SALDOPREDIAL_ORD` de SISMEPRE; se prepara como `FactSaldosPredial[SaldoOrdinario]`.

**Cómo se obtiene:**

1. Elegir el corte del concepto saldos, el año estadístico y las municipalidades.
2. Sumar SaldoOrdinario de esos registros.
3. Conservar un mismo corte por entidad: no acumular fotografías de varios meses.

**Ejemplo ficticio:** Para A: saldo ordinario = `S/ 300`.

**Cómo leerlo:** Es pendiente reportado por la vía ordinaria. No representa dinero cobrado.

<a id="calculo-4-2"></a>

### 4.2 Saldo predial coactivo

**De dónde sale:** `MON_SALDOPREDIAL_COAC` de SISMEPRE; en Gold es `FactSaldosPredial[SaldoCoactivo]`.

**Cómo se obtiene:**

1. Usar el mismo corte, año y municipalidades que para saldo ordinario.
2. Sumar SaldoCoactivo.
3. Distinguir importe cero reportado de entidad sin reporte.

**Ejemplo ficticio:** Para A: saldo coactivo = `S/ 100`.

**Cómo leerlo:** Es pendiente reportado en la vía coactiva; no es recaudación coactiva.

<a id="calculo-4-3"></a>

### 4.3 Saldo predial total

**De dónde sale:** Combina saldo ordinario de 4.1 y saldo coactivo de 4.2.

**Cómo se obtiene:**

1. Comprobar que ambos importes pertenecen al mismo corte.
2. Sumarlos según los componentes preparados por el pipeline.
3. No sumar el total de un mes con el de otro para representar un único saldo.

**Ejemplo ficticio:** Para A: `300 + 100 = S/ 400`.

**Cómo leerlo:** El pendiente reportado total es S/ 400. No es una brecha presupuestaria PIM − recaudado.

<a id="calculo-4-4"></a>

### 4.4 Participación del saldo coactivo

**De dónde sale:** Numerador: saldo coactivo de 4.2. Denominador: saldo predial total de 4.3.

**Cómo se obtiene:**

1. Obtener los dos importes para las mismas entidades y corte.
2. Dividir saldo coactivo entre saldo total.
3. Multiplicar por 100, sin resultado si el denominador falta o es cero.

**Ejemplo ficticio:** Para A: `100 / 400 × 100 = 25 %`.

**Cómo leerlo:** El 25 % del pendiente está en la vía coactiva. No indica qué porcentaje de los contribuyentes es moroso.

<a id="calculo-5-1"></a>

### 5.1 Personal exclusivo de administración tributaria

**De dónde sale:** RENAMU contiene `P32_2_T`: total observado el 31-03-2022. `VFI_P32` indica si informó; `P32` si tiene personal exclusivo. `P32_2_M` y `P32_2_H` sirven para comprobar el total.

**Cómo se obtiene:**

1. Conservar VFI_P32 = 1 y P32 = 1.
2. Verificar cantidad numérica no negativa y `P32_2_T = P32_2_M + P32_2_H`.
3. Sumar solo la columna total P32_2_T. No sumar total + mujeres + hombres.
4. Mantener aparte No tiene personal y No informó. No sumar el dato de marzo con P32_1_T de diciembre de 2021.

**Ejemplo ficticio:** A = 3, B = 1 y D = 2: `3 + 1 + 2 = 6 personas`. C declara no tener personal exclusivo. Si A tiene 1 mujer y 2 hombres, se verifica 3 = 1 + 2; no se calcula 3 + 1 + 2.

**Cómo leerlo:** Es una cantidad de personas en una fecha, no una suma de trabajadores mensuales ni personal total de la municipalidad.

<a id="calculo-5-2"></a>

### 5.2 Municipalidades con sistema de rentas

**De dónde sale:** RENAMU `P17_7`: código 7 significa Sí y 0 significa No, siempre comprobando `VFI_P17=1`.

**Cómo se obtiene:**

1. Numerador: contar UBIGEO diferentes con VFI_P17 = 1 y P17_7 = 7.
2. Denominador: contar UBIGEO diferentes con VFI_P17 = 1 y P17_7 en {0,7}; incluye respuestas Sí y No.
3. Dividir ambos conteos y multiplicar por 100. No sumar la columna de códigos: 7 no significa siete sistemas.

**Ejemplo ficticio:** A y C dicen Sí: numerador 2. A, B y C respondieron válidamente: denominador 3. D no informó y no entra. `2 / 3 × 100 = 66,67 %`.

**Cómo leerlo:** El porcentaje se refiere a quienes tienen respuesta válida dentro de la selección. No afirmar que una falta de respuesta es No.

<a id="calculo-5-3"></a>

### 5.3 Municipalidades que declaran SRTM

**De dónde sale:** RENAMU `P16_5`: código 5 = Sí y 0 = No, con `VFI_P16=1`.

**Cómo se obtiene:**

1. Numerador: contar UBIGEO con VFI_P16 = 1 y P16_5 = 5.
2. Denominador: contar UBIGEO con VFI_P16 = 1 y P16_5 en {0,5}.
3. Dividir y multiplicar por 100; excluir desconocidos del denominador.

**Ejemplo ficticio:** A declara SRTM; A, B y C tienen respuesta válida. `1 / 3 × 100 = 33,33 %`. No se suma 5 como si fueran cinco municipalidades.

**Cómo leerlo:** SRTM y sistema de rentas son atributos distintos que pueden coexistir. Sus conteos no se suman como grupos excluyentes.

<a id="calculo-5-4"></a>

### 5.4 Municipalidades con sistema de catastro

**De dónde sale:** RENAMU `P17_8`: código 8 = Sí y 0 = No, con `VFI_P17=1`.

**Cómo se obtiene:**

1. Numerador: contar UBIGEO con VFI_P17 = 1 y P17_8 = 8.
2. Denominador: contar UBIGEO con VFI_P17 = 1 y P17_8 en {0,8}.
3. Dividir y multiplicar por 100. Se cuenta una entidad por UBIGEO, no ocho por cada código 8.

**Ejemplo ficticio:** A declara sistema de catastro; A, B y C respondieron. `1 / 3 × 100 = 33,33 %`.

**Cómo leerlo:** Indica herramienta informática de catastro. No equivale a tener un área de catastro ni a demostrar que usa ese sistema para cobrar predial.

<a id="calculo-6-1"></a>

### 6.1 Predial por trabajador exclusivo observado

**De dónde sale:** Cruza el predial total de `FactPredialAnual` con el personal `P32_2_T` validado de RENAMU, mediante UBIGEO. `Personal2022` en los perfiles de validación procede de esa columna RENAMU.

**Cómo se obtiene:**

1. Elegir UBIGEO con reporte predial 2022 y personal válido mayor que cero. Este conjunto debe ser el mismo en ambos lados de la división.
2. Numerador: sumar el predial total de esas entidades.
3. Denominador: sumar sus trabajadores, no contar municipalidades.
4. Dividir el importe entre personas. No multiplicar por 100: la unidad es soles por trabajador observado.

**Ejemplo ficticio:** A tiene predial 900 y personal 3; B tiene predial 400 y personal 1. C no tiene personal positivo; D no tiene reporte financiero. Se usan A y B: `(900 + 400) / (3 + 1) = S/ 325 por trabajador`. No usar predial de C ni personal de D.

**Cómo leerlo:** Relaciona ingreso anual con una plantilla observada en marzo de 2022. No es un promedio de razones individuales ni una medida causal de productividad.

<a id="calculo-6-2"></a>

### 6.2 Predial promedio según sistema de rentas

**De dónde sale:** Cruza el predial total 2022 con `P17_7` y su informante. La nueva variable Grupo se obtiene de la respuesta: Sí si P17_7=7; No si P17_7=0; sin dato si no cumple la validez.

**Cómo se obtiene:**

1. Conservar entidades con reporte predial y respuesta válida al sistema de rentas.
2. Separarlas en los grupos Sí y No.
3. En cada grupo, sumar el predial y contar UBIGEO diferentes.
4. Dividir el importe de cada grupo entre su propio número de municipalidades. Mostrar ambos promedios y tamaños; no dividir entre trabajadores.

**Ejemplo ficticio:** Grupo Sí = A y C: `(900 + 300) / 2 = S/ 600 por municipalidad`. Grupo No = B: `400 / 1 = S/ 400 por municipalidad`. D no entra porque no tiene datos comparables.

**Cómo leerlo:** La diferencia es descriptiva. Comparar categorías y tamaños cuando sea posible; no demuestra que el sistema haya provocado mayor ingreso.

<a id="calculo-6-3"></a>

### 6.3 Saldo coactivo en entidades sin área declarada

**De dónde sale:** Cruza `FactSaldosPredial[SaldoCoactivo]` con RENAMU `P33A` y `VFI_P33`. P33A=3 identifica No tiene área; 1 o 2 identifican Tiene área. El código 3 no es una cantidad de áreas.

**Cómo se obtiene:**

1. Conservar entidades con saldo coactivo reportado al corte 2022 y VFI_P33=1, P33A en {1,2,3}.
2. Numerador: sumar el saldo coactivo solo de las entidades de ese conjunto con P33A=3.
3. Denominador: sumar el saldo coactivo de todas las entidades del conjunto, tengan o no área.
4. Dividir esos importes y multiplicar por 100. No usar como denominador la cantidad de entidades.

**Ejemplo ficticio:** B no tiene área y reporta saldo coactivo 200. El saldo coactivo comparable total es A 100 + B 200 + C 0 = 300. `200 / 300 × 100 = 66,67 %`.

**Cómo leerlo:** Es la participación de un importe dentro de otro. No es el porcentaje de municipios sin área y no prueba incumplimiento ni ausencia de toda acción de cobranza.

<a id="calculo-6-4"></a>

### 6.4 Cobertura del cruce RENAMU y SISMEPRE

**De dónde sale:** listas de UBIGEO diferentes de RENAMU 2022 y de FactPredialAnual para 2022. No necesita SIAF.

**Cómo se obtiene:**

1. Contar los UBIGEO del universo RENAMU seleccionado: denominador.
2. Buscar cuáles de ellos también tienen reporte predial 2022 en los cortes SISMEPRE utilizados.
3. Contar esos UBIGEO comunes: numerador.
4. Dividir los conteos y multiplicar por 100. No sumar los tamaños de ambas listas.

**Ejemplo ficticio:** RENAMU tiene A, B, C y D; SISMEPRE tiene A, B y C. `3 / 4 × 100 = 75 %`.

**Cómo leerlo:** disponibilidad para el cruce seleccionado. D no se transforma en cero ni desaparece de los indicadores RENAMU.

## Comprobaciones con tus datos reales

**A diferencia de los ejemplos A–D, estos importes y cantidades proceden de los archivos actuales del proyecto.** El sustento está en [ValidacionGestion.json](../calidad/indicadores/ValidacionGestion.json) y [PerfilesGestionParaValidacion.csv](../calidad/indicadores/PerfilesGestionParaValidacion.csv).

| Indicador | Variable del numerador | Variable del denominador | Operación con tus datos | Resultado aproximado |
|---|---|---|---|---|
| 2.1 Pago en efectivo en ventanilla | 1815 UBIGEO afirmativos. | 1874 UBIGEO con respuesta válida. | 1815 / 1874 × 100 | 96,85 %. |
| 2.2 Pago con tarjeta en ventanilla | 144 UBIGEO afirmativos. | 1874 UBIGEO con respuesta válida. | 144 / 1874 × 100 | 7,68 %. |
| 2.3 Pago por la página web municipal | 51 UBIGEO afirmativos. | 1874 UBIGEO con respuesta válida. | 51 / 1874 × 100 | 2,72 %. |
| 2.4 Pago mediante instituciones financieras | 407 UBIGEO afirmativos. | 1874 UBIGEO con respuesta válida. | 407 / 1874 × 100 | 21,72 %. |
| 5.1 Personal | No aplica: es una suma. | No aplica. | Sumar P32_2_T válido de RENAMU. | 10.020 personas observadas en marzo de 2022. |
| 5.2 Sistema de rentas | 849 UBIGEO con respuesta afirmativa. | 1.874 UBIGEO con respuesta válida. | 849 / 1.874 × 100 | 45,30 %. |
| 5.3 SRTM | 256 UBIGEO afirmativos. | 1.874 UBIGEO válidos. | 256 / 1.874 × 100 | 13,66 %. |
| 5.4 Catastro | 255 UBIGEO afirmativos. | 1.874 UBIGEO válidos. | 255 / 1.874 × 100 | 13,61 %. |
| 6.1 Predial por trabajador | S/ 2.253.563.249,05 de predial total, sumado en 505 entidades comparables. | 8.791 trabajadores válidos de esas mismas 505 entidades. | 2.253.563.249,05 / 8.791 | S/ 256.348,91 por trabajador observado. |
| 6.2 Promedio con sistema | S/ 2.037.441.945,83 de predial en el grupo Sí. | 423 municipalidades con reporte y atributo Sí válido. | 2.037.441.945,83 / 423 | S/ 4.816.647,63 por municipalidad. |
| 6.2 Promedio sin sistema | S/ 228.566.480,83 de predial en el grupo No. | 152 municipalidades con reporte y atributo No válido. | 228.566.480,83 / 152 | S/ 1.503.726,85 por municipalidad. |
| 6.3 Saldo sin área | S/ 7.424.298,54 de saldo coactivo del grupo que declara no tener área. | S/ 1.266.063.254,99 de saldo coactivo de las 740 entidades con datos comparables. | 7.424.298,54 / 1.266.063.254,99 × 100 | 0,59 %. |
| 6.4 Cobertura RENAMU/SISMEPRE | 575 UBIGEO comunes a RENAMU y predial SISMEPRE 2022. | 1.874 UBIGEO RENAMU. | 575 / 1.874 × 100 | 30,68 %. |

### Por qué aparecen 10.020 y 8.791 trabajadores

- **10.020** corresponde al total de personal validado en RENAMU, sin exigir que todas esas entidades tengan reporte financiero en el cruce.
- **8.791** corresponde solo a las entidades con predial 2022 y personal positivo válido para el indicador 6.1.
- **505** es el número de municipalidades de ese cruce. No es el denominador de soles por trabajador: dividir entre 505 produciría un promedio por municipalidad, que es otro indicador.

No se deben mezclar el predial de un subconjunto con el personal de todo RENAMU.

### En qué parte del proyecto se realizan estas operaciones

| Operación | Código o lugar |
|---|---|
| Lectura del CSV con esquema inicial de texto | `pipelines/spark/comun.py`, método `Context.read()`. |
| Conversiones, selección de cortes y dimensión municipal | `pipelines/spark/plata.py`. |
| Agrupaciones y nombres de columnas Gold | `pipelines/spark/oro.py`. |
| Medidas existentes de suma, acumulado y porcentajes | `powerbi/Medidas.dax` y modelo semántico. |
| Comprobación de códigos RENAMU y cruces nuevos | `pipelines/spark/validar_indicadores_gestion.py`. Sus resultados son evidencia; no publica atributos en Gold ni modifica Power BI. |

### Cómo escribir porcentajes en Power BI

En estas explicaciones usamos `numerador / denominador × 100` para mostrar el porcentaje como número. En DAX normalmente se escribe `DIVIDE(numerador, denominador)` y se aplica formato **Porcentaje**. Por ejemplo, el valor 0,80 se muestra como 80 %. No multiplicar además por 100 y aplicar ese mismo formato, porque se mostraría 8.000 %.

Las sumas monetarias se realizan en soles. Mostrar una tarjeta en miles o millones es una decisión de formato; no cambia el importe de origen ni debe alterar la unidad de la fórmula.
