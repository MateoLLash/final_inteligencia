# Diccionario de las tablas Parquet vigentes

Inventario obtenido por lectura de Spark despu?s de la depuraci?n. Cada directorio representa una tabla; sus archivos part-*.parquet son partes del conjunto. Los importes DECIMAL(24,2) son cantidades num?ricas con dos decimales; STRING conserva identificadores y ceros iniciales.

## silver/auditoria

Filas: 29

| Columna | Tipo |
|---|---|
| fuente | string |
| archivo_bronze | string |
| sha256 | string |
| bytes | bigint |
| carga_utc | timestamp |
| segundos | double |
| estado | string |
| errores | string |
| origen_tiempo | string |
| tipo | string |
| manifiesto | string |
| ruta_actual | string |

## silver/candidatos_pendientes

Filas: 702

| Columna | Tipo |
|---|---|
| nombre_clave | string |
| Municipalidad | string |
| Categoria | string |
| fila_origen | bigint |
| n_categorias | bigint |
| ubigeo | string |
| n_candidatos | bigint |
| estado | string |

## silver/cortes_sismepre

Filas: 65

| Columna | Tipo |
|---|---|
| ANO_ESTADISTICA | string |
| ANO_APLICACION | string |
| PERIODO | string |
| FORMULARIO_ID | string |
| MES_ESTADISTICA | string |
| rol_seleccionado | string |
| modo | string |

## silver/dim_anio

Filas: 18

| Columna | Tipo |
|---|---|
| anio | int |
| mes_corte | int |

## silver/dim_municipalidad

Filas: 1,894

| Columna | Tipo |
|---|---|
| ubigeo | string |
| sec_ejec | string |
| municipalidad | string |
| departamento | string |
| provincia | string |
| distrito | string |
| anio | int |
| filas_categoria_origen | string |
| categoria | string |
| estado_categoria | string |
| presente_renamu_2022 | string |

## silver/fact_siaf

Filas: 12,725,126

| Columna | Tipo |
|---|---|
| mes | int |
| nivel_gobierno | string |
| nivel_gobierno_nombre | string |
| sector | string |
| sector_nombre | string |
| pliego | string |
| pliego_nombre | string |
| sec_ejec | string |
| ejecutora | string |
| ejecutora_nombre | string |
| departamento_ejecutora | string |
| departamento_ejecutora_nombre | string |
| provincia_ejecutora | string |
| provincia_ejecutora_nombre | string |
| distrito_ejecutora | string |
| distrito_ejecutora_nombre | string |
| fuente_financiamiento | string |
| fuente_financiamiento_nombre | string |
| rubro | string |
| rubro_nombre | string |
| tipo_recurso | string |
| tipo_recurso_nombre | string |
| generica | string |
| generica_nombre | string |
| subgenerica | string |
| subgenerica_nombre | string |
| subgenerica_det | string |
| subgenerica_det_nombre | string |
| especifica | string |
| especifica_nombre | string |
| especifica_det | string |
| especifica_det_nombre | string |
| monto_pia | decimal(24,2) |
| monto_pim | decimal(24,2) |
| monto_recaudado | decimal(24,2) |
| ubigeo | string |
| _source_file | string |
| _ingest_ts | timestamp |
| anio | int |

## silver/fact_sismepre

Filas: 22,404

| Columna | Tipo |
|---|---|
| ubigeo | string |
| rol | string |
| mon_recaudactual_ordin | decimal(24,2) |
| mon_recaudactual_coac | decimal(24,2) |
| mon_recaudanter_ordi | decimal(24,2) |
| mon_recaudanter_coac | decimal(24,2) |
| mon_saldopredial_ord | decimal(24,2) |
| mon_saldopredial_coac | decimal(24,2) |
| mon_emisionpredial_afecto | decimal(24,2) |
| sec_ejec | string |
| ano_aplicacion | int |
| periodo | int |
| formulario | string |
| definicion | string |
| modo | string |
| mes_corte | int |
| _source_file | string |
| _ingest_ts | timestamp |
| meses_reportados | bigint |
| corte | string |
| anio | int |

## silver/municipalidades_sin_categoria

Filas: 271

| Columna | Tipo |
|---|---|
| ubigeo | string |
| sec_ejec | string |
| municipalidad | string |
| departamento | string |
| provincia | string |
| distrito | string |
| anio | int |
| filas_categoria_origen | string |
| categoria | string |
| estado_categoria | string |
| presente_renamu_2022 | string |

## silver/renamu_identificacion_2022

Filas: 1,874

| Columna | Tipo |
|---|---|
| ubigeo | string |
| departamento | string |
| provincia | string |
| distrito | string |
| tipo_municipal_codigo | string |

## silver/sismepre_detalle

Filas: 42,582

| Columna | Tipo |
|---|---|
| ubigeo | string |
| mes | int |
| ano_aplicacion | int |
| periodo | int |
| sec_ejec | string |
| formulario | string |
| rol | string |
| modo | string |
| definicion | string |
| _source_file | string |
| _ingest_ts | timestamp |
| mon_recaudactual_ordin | decimal(24,2) |
| mon_recaudactual_coac | decimal(24,2) |
| mon_recaudanter_ordi | decimal(24,2) |
| mon_recaudanter_coac | decimal(24,2) |
| mon_saldopredial_ord | decimal(24,2) |
| mon_saldopredial_coac | decimal(24,2) |
| mon_emisionpredial_afecto | decimal(24,2) |
| anio | int |

## silver/trazabilidad_categorias

Filas: 2,325

| Columna | Tipo |
|---|---|
| nombre_clave | string |
| Municipalidad | string |
| Categoria | string |
| fila_origen | bigint |
| n_categorias | bigint |
| ubigeo | string |
| n_candidatos | bigint |
| estado | string |

## gold/DimAno

Filas: 18

| Columna | Tipo |
|---|---|
| Ano | int |
| MesCorteSIAF | int |
| MesComparacion | int |
| EstadoSIAF | string |

## gold/DimFecha

Filas: 6,574

| Columna | Tipo |
|---|---|
| Fecha | date |
| Ano | int |
| Mes | int |
| MesNombre | string |
| AnoMes | string |

## gold/DimFuente

Filas: 4

| Columna | Tipo |
|---|---|
| Fuente | string |
| Nombre | string |

## gold/DimGenerica

Filas: 9

| Columna | Tipo |
|---|---|
| Generica | string |
| Nombre | string |

## gold/DimMunicipalidad

Filas: 1,894

| Columna | Tipo |
|---|---|
| UBIGEO | string |
| SEC_EJEC | string |
| Municipalidad | string |
| Departamento | string |
| Provincia | string |
| Distrito | string |
| AnoReferencia | int |
| Categoria | string |
| EstadoCategoria | string |
| PresenteRENAMU2022 | string |

## gold/DimRubro

Filas: 6

| Columna | Tipo |
|---|---|
| Rubro | string |
| Nombre | string |

## gold/FactPredialAnual

Filas: 8,763

| Columna | Tipo |
|---|---|
| Ano | int |
| UBIGEO | string |
| SEC_EJEC | string |
| AnoAplicacion | int |
| Periodo | string |
| Corte | string |
| Formulario | string |
| MesesReportados | int |
| MesCorte | int |
| Definicion | string |
| ActualOrdinaria | decimal(24,2) |
| ActualCoactiva | decimal(24,2) |
| AnteriorOrdinaria | decimal(24,2) |
| AnteriorCoactiva | decimal(24,2) |

## gold/FactPresupuesto

Filas: 421,897

| Columna | Tipo |
|---|---|
| Ano | int |
| UBIGEO | string |
| SEC_EJEC | string |
| Fuente | string |
| Rubro | string |
| Generica | string |
| PIA | decimal(24,2) |
| PIM | decimal(24,2) |

## gold/FactRecaudacion

Filas: 3,156,198

| Columna | Tipo |
|---|---|
| Ano | int |
| Mes | int |
| UBIGEO | string |
| SEC_EJEC | string |
| Fuente | string |
| Rubro | string |
| Generica | string |
| Fecha | date |
| Recaudado | decimal(24,2) |

## gold/FactSaldosPredial

Filas: 7,354

| Columna | Tipo |
|---|---|
| Ano | int |
| UBIGEO | string |
| SEC_EJEC | string |
| AnoAplicacion | int |
| Periodo | string |
| Corte | string |
| Formulario | string |
| MesesReportados | int |
| MesCorte | int |
| Definicion | string |
| SaldoOrdinario | decimal(24,2) |
| SaldoCoactivo | decimal(24,2) |

## gold/ingreso_categoria_anio

Filas: 144

| Columna | Tipo |
|---|---|
| categoria | string |
| recaudado | decimal(24,2) |
| pia | decimal(24,2) |
| pim | decimal(24,2) |
| anio | int |

## Tablas adicionales prediales 2022

Desde la extensión `2026-11-30` hay tres tablas Silver y cuatro Gold adicionales. Sus nombres, granos, reglas de faltantes y fecha de referencia están documentados en [Pipeline predial 2022](Pipeline_predial_2022.md). El Gold integrado conserva 1.874 UBIGEO; los hechos por fuente tienen su propia cobertura y no se suman con los hechos históricos equivalentes.
