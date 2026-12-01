# Pipeline predial integrado de 2022

Esta extensión prepara los datos de los 16 indicadores definidos en `Propuesta_predial_2022_corregida.md`. Usa PySpark, lectura explícita STRING desde el catálogo y conversiones declaradas; no consume el CSV de perfiles para construir las tablas.

## Tablas y granos

| Capa | Tabla | Grano y contenido |
|---|---|---|
| Silver | gestion_renamu_2022 | Un UBIGEO RENAMU, atributos declarados y banderas de validez; personal al 31/03/2022. |
| Silver | predial_siaf_2022 | Año 2022 y UBIGEO, PIM y recaudado exclusivamente predial, detalles 1 y 2, procedencia y ejecutoras observadas. |
| Silver | predial_sismepre_2022 | Año 2022 y UBIGEO, componentes de emisión/afectos, cobranza y saldos con aplicación y periodo separados por concepto. |
| Gold | DimGestion2022 | Universo RENAMU con atributos, categoría CSV y estado del cruce. |
| Gold | FactSiafPredial2022 | Hecho anual SIAF de la extensión. |
| Gold | FactSismeprePredial2022 | Hecho anual SISMEPRE de la extensión. |
| Gold | FactPredialIntegrado2022 | Universo RENAMU conservado por LEFT JOIN; importes por fuente, razones municipales, Elegible01–16 y MotivoNoBasico. |

## Reglas principales

- Faltante real sigue NULL. Respuesta No informada en la pregunta padre de equipos permite cero estructural; respuesta Sí exige cantidad válida. La no respuesta no se imputa.
- SIAF: predial municipal 2022, código 1/2/1/1, nombre PREDIAL. Incluye detalle PREDIAL y REGULARIZACIÓN TRIBUTARIA. Regularización no se etiqueta automáticamente como deuda anterior.
- SIAF se agrupa antes del cruce. Las sumas incompletas se invalidan: Spark no debe ocultar un NULL sumando solo las otras filas.
- SISMEPRE: título predial sin arbitrios; resumen 13 más reciente por concepto. Si no hay anual, esta ejecución se detiene para definir una alternativa compatible; no sustituye cortes silenciosamente. Recaudación y emisión proceden de aplicación 2023/periodo 1; saldos de 2024/periodo 2, todos ejercicio estadístico 2022.
- Conflictos dentro del mismo corte bloquean; repeticiones con valores idénticos se resuelven sin sumar dos veces. Las claves quedan únicas por año y UBIGEO.
- Personal tributario mayor que total invalida el peso del personal; no borra ingresos ni otros indicadores. Cobro mayor que emisión se señala y no se recorta.
- Cada indicador tiene elegibilidad propia. Los percentiles, medianas por filtros, referencias y brechas entre grupos se implementarán en DAX. Los cocientes municipales guardados no son el resultado final de esas brechas.
- La categoría del CSV sigue sin vigencia anual declarada. No se convierte en la clasificación SISMEPRE ni se le aplican automáticamente bloques de letras.

## Ejecutar y verificar

Con Docker iniciado y sin otro procesamiento Spark completo simultáneo:

```powershell
docker compose exec -T spark python3 pipelines/spark/validar_propuesta_predial.py
docker compose exec -T spark /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1536m pipelines/spark/predial.py --run NUEVA_CORRIDA
```

El primer comando vuelve a leer originales y produce un perfil independiente de referencia. El segundo crea tablas temporales y contrasta cada celda y cada bandera de elegibilidad con ese perfil. No se publica si hay diferencias.

Para publicar una corrida ya construida:

```powershell
docker compose exec -T spark /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1536m pipelines/spark/predial.py --run NUEVA_CORRIDA --solo-publicar
```

La publicación aditiva mueve únicamente las siete tablas enumeradas y vuelve a leerlas. Si falla, revierte esos movimientos. No sustituye los hechos históricos ni `ultima_ejecucion.json`; registra `ultima_extension_predial.json`. Si existía una versión anterior de estas siete tablas, queda recuperación temporal dentro de la corrida.

Para comprobar lo publicado:

```powershell
docker compose exec -T spark /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1536m pipelines/spark/predial.py --run CORRIDA_PUBLICADA --solo-verificar
```

`ejecutar.py` incluye la extensión en las reconstrucciones completas futuras y `verificar.py` reconoce la extensión publicada. La comprobación independiente usa 1.874 filas del perfil, valores NULL exactos, números con tolerancia 0,00001 y banderas booleanas exactas.

## Presentación y límites

El notebook tiene secciones 15.1–15.2 que leen las tablas nuevas y muestran coberturas y motivos de exclusión. No llama a publicación. Las tablas originales mantienen la imputación histórica de algunos vacíos SISMEPRE a cero; las tablas nuevas mantienen NULL. No sumar ambas para el mismo indicador.

Los siete conjuntos nuevos son datos preparados. La reorganización de Power BI y sus medidas se realiza después; el reporte anterior sigue apuntando a sus tablas originales hasta que se cambie el modelo.
