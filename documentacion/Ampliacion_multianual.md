# Ampliación multianual: RENAMU 2023–2026

Esta sección conserva la ampliación inicial del 1 de diciembre. La versión vigente incorpora también [RENAMU 2019–2021](RENAMU_2019_2021.md).

Publicación local: **1 de diciembre de 2026**. Ejecución: `2026-12-01`.

## Fuentes descargadas

Se descargaron las cuatro bases completas y sus diccionarios oficiales. Los originales y los resultados anteriores se conservan.

| Edición | Registros del CSV | Paquete oficial |
|---|---:|---|
| 2023 | 1 891 | [INEI 2023](https://www.inei.gob.pe/media/DATOS_ABIERTOS/RENAMU/DATA/2023.zip) |
| 2024 | 1 891 | [INEI 2024](https://www.inei.gob.pe/media/DATOS_ABIERTOS/RENAMU/DATA/2024.zip) |
| 2025 | 1 891 | [INEI 2025](https://proyectos.inei.gob.pe/iinei/srienaho/descarga/CSV/984-Modulo1963.zip) |
| 2026 | 1 892 | [INEI 2026](https://proyectos.inei.gob.pe/iinei/srienaho/descarga/CSV/1049-Modulo1963.zip) |

Las páginas de datos abiertos, URLs, tamaños y hashes están en `calidad/renamu_multianual/Descargas.json`. Los diccionarios se conservan en `documentacion/fuentes`.

## Recorrido por capas

1. **Bronze:** `descargar_renamu_multianual.py` descarga y extrae; `preparar_multianual.py` registra copias por hash y comprueba SHA-256. Hay 33 originales: los 29 anteriores y cuatro RENAMU nuevos. `entradas/RENAMU` es una caché; el pipeline utiliza los originales registrados en Bronze.
2. **Silver:** los CSV entran con esquema explícito de texto. Se convierten importes, códigos y fechas; se normaliza UBIGEO y se aplican reglas de respuestas/VFI del diccionario. Se conservan faltantes y procedencia. Se agregan `gestion_renamu_multianual`, `predial_siaf_multianual` y `predial_sismepre_multianual`.
3. **Periodos SISMEPRE:** se seleccionan aplicación y periodo válidos por año y concepto. No se suman versiones repetidas. Los reportes mensuales requieren todos los meses hasta el corte y sus componentes completos; los incompletos quedan sin agregado válido.
4. **Gold:** se agregan `DimGestionMunicipal`, `FactSiafPredial`, `FactSismeprePredial` y `FactPredialIntegrado`. Conectan las fuentes por UBIGEO **y año**. La clave `2024|150101` distingue Lima 2024 de Lima 2025. El hecho tiene 18 909 observaciones municipales anuales. Las quince tablas Gold anteriores permanecen.
5. **Power BI:** importa las 19 tablas Gold y aloja 91 medidas en `FactPredialIntegrado`. Las páginas 1–2 ofrecen 2017–2026 y las páginas 3–6, 2022–2026. No se trasladan capacidades de 2022 a otros ejercicios.

## Comparabilidad y límites

- El personal RENAMU corresponde al 31 de marzo del ejercicio. El total de procesadores incorpora i9 cuando existe en la edición.
- Se mantienen cuatro canales de pago comunes. Billetera digital se conserva aparte para no cambiar el denominador.
- `#¡NULO!` y respuestas inválidas quedan nulas. Cero no sustituye un faltante. Las inconsistencias VFI se documentan en `ObservacionesRenamu.json`; afectan especialmente la cobertura del área coactiva de 2024.
- En 2026 SISMEPRE llega hasta junio. La caja SIAF comparable se limita también a junio; `CajaSiafTotal` conserva el importe del corte disponible. El PIM sigue siendo el reportado de noviembre: el informe indica ambos cortes.
- No hay saldo SISMEPRE 2026 compatible: I08 queda vacío. No se arrastra el saldo de 2025. La recaudación coactiva sí puede analizarse cuando existe.
- En 2025 aparecen definiciones de insoluto y de insoluto más reajuste. Debe considerarse al comparar ejercicios.
- En 2017 hay emisión y contribuyentes, pero no recaudación SISMEPRE compatible para I01.
- Las categorías del CSV son una referencia sin vigencia anual demostrada. El universo y la cobertura cambian por año; una variación de medianas puede responder también a cambios en los municipios observados.

## Validación y evidencias

La regresión confirma que los resultados comunes de 2022 no cambian. La lectura independiente con DuckDB y referencias CSV/Decimal pasó **718 227 comparaciones**. Power BI procesó las 24 tablas y ejecutó las 91 medidas sin errores. Diez ejercicios y sus terciles pasaron **380 controles**; los resultados 2022, otros **60**. La revisión estática pasó **1 263 controles**.

La apariencia e interacción completas en Desktop requieren revisión visual; el control del escritorio sigue sin estar disponible.

- `calidad/renamu_multianual/ResumenMultianual.json`: poblaciones y coberturas de los 16 indicadores por año.
- `ContrasteIndependiente.json`, `DAX_por_ano.json`, `ContrasteDAXporAno.json`: cálculos independientes y consultas del motor.
- `medallion/ejecuciones/2026-12-01`: catálogo, manifiesto y estado.
- `medallion/ultima_extension_multianual.json`: ampliación vigente.

Para reconstruir todo, extrae `Fuentes_Bronze.zip` y `RENAMU_2023_2026.zip` de las entregas de GitHub en la raíz. `pipelines/spark/fuentes.json` contiene los 33 hashes. El pipeline habitual incorpora la ampliación. La descarga puede repetirse con `python pipelines/spark/descargar_renamu_multianual.py`.

Para abrir Power BI basta Silver/Gold del repositorio; no hace falta reconstruir los datos.
