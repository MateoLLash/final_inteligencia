# Propuesta predial integrada 2022 corregida

Estado: nuevas tablas Silver y Gold publicadas y verificadas en la ejecución `2026-11-30`; medidas y páginas Power BI pendientes. Este cierre acompaña el documento entregado por el usuario y prevalece sobre sus reglas contradictorias. No cambia por sí solo los indicadores anteriores implementados.

## Variables comunes

`Caja` = suma MONTO_RECAUDADO SIAF 2022, filtro municipal y clasificador predial. `PIM` = suma MONTO_PIM en el mismo alcance. Código comprobado GENÉRICA/SUBGENÉRICA/SUBGENÉRICA_DET/ESPECÍFICA = 1/2/1/1; detalles 1 PREDIAL y 2 PREDIAL - REGULARIZACIÓN TRIBUTARIA. No llamar deuda anterior al detalle 2.

`Actual` = MON_RECAUDACTUAL_ORDIN + MON_RECAUDACTUAL_COAC. `Anterior` = MON_RECAUDANTER_ORDI + MON_RECAUDANTER_COAC. `Coactiva` = MON_RECAUDACTUAL_COAC + MON_RECAUDANTER_COAC. `Saldo` = MON_SALDOPREDIAL_ORD + MON_SALDOPREDIAL_COAC. `Emisión` = MON_EMISIONPREDIAL_AFECTO. `Afectos` = NUM_EMISIONPREDIAL_AFECTO. Todos SISMEPRE, concepto y corte elegidos antes de sumar.

`Ejecución` = 100×Caja/PIM. `CobroEmisión` = 100×Actual/Emisión. Denominadores positivos; faltantes NULL.

## Los 16 indicadores

| ID | Dashboard | Indicador | Cálculo corregido | n elegible 2022 |
|---|---|---|---|---:|
| 1 | 1 | Brecha entre ejecución y cobro de emisión inicial | Ejecución − CobroEmisión (pp) | 469 |
| 2 | 1 | Presupuesto frente a emisión inicial | 100 × PIM / Emisión | 470 |
| 3 | 2 | Recaudación SIAF por contribuyente afecto | Caja / Afectos (S/ por afecto) | 470 |
| 4 | 2 | Presupuesto por contribuyente afecto | PIM / Afectos (S/ por afecto) | 470 |
| 5 | 3 | Diferencia entre SIAF y cobranza SISMEPRE | 100 × (Caja − Actual − Anterior) / Caja | 573 |
| 6 | 3 | Cumplimiento de referencias según pago web | 100 × municipios con Ejecución ≥ 100 y CobroEmisión ≥ mediana / elegibles del grupo web | 469 |
| 7 | 3 | Cobranza ordinaria corriente relativa a SIAF | 100 × OrdinariaActual / Caja | 573 |
| 8 | 4 | Saldo predial respecto a recaudación anual | Saldo / Caja (veces) | 739 |
| 9 | 4 | Cobranza anterior relativa a SIAF | 100 × Anterior / Caja | 573 |
| 10 | 4 | Peso de la cobranza coactiva | 100 × Coactiva / (Actual + Anterior); brecha con/sin área | 557 |
| 11 | 5 | Brecha de cobro por carga del personal | Mediana(CobroEmisión, carga alta) − mediana(carga baja) | 423 |
| 12 | 5 | Brecha de cobro según conectividad | Mediana(CobroEmisión, conectividad 100 %) − mediana(parcial) | 470 |
| 13 | 6 | Brecha de cobro según sistema de rentas | Mediana(CobroEmisión, con sistema) − mediana(sin sistema), por tramo de ejecución | 469 |
| 14 | 6 | Cobertura utilizable del diagnóstico básico | 100 × elegibles básicos / universo RENAMU filtrado | 469 |
| 15 | 6 | Municipios a revisar que solicitan asistencia | 100 × municipios a revisar con solicitud / municipios a revisar con solicitud informada | 469 |
| 16 | 5 | Brecha de cobro por peso del personal tributario | Mediana(CobroEmisión, peso alto) − mediana(peso bajo) | 419 |

Los conteos son previos a filtros de Power BI, subdivisión por categoría y aplicación de n mínimo por grupo. No son resultados finales de las brechas. En I14, 469 es el numerador utilizable; el universo es 1.874 (25,03 %).

## Reglas que sustituyen las de la propuesta

- **periodo:** Integración 2022; personal al 31/03/2022. Serie SIAF histórica solo contexto separado.
- **identidad:** UBIGEO texto de seis dígitos como clave integrada; SEC_EJEC conservado para validación. No unir hechos sin agregación previa.
- **clasificacion:** Categoría CSV y ClasificacionSIS2022 separadas. No aplicar bloques A–C / D–E como equivalencias sin sustento. Categoría pendiente permanece en universo.
- **mediana:** Calcular razón por municipio antes de mediana del grupo. No equivale a razón de totales. Empates no se reparten artificialmente.
- **pares:** Tramos de recaudación baja/media/alta por terciles, no tamaño municipal. Empates comparten tramo; si no hay variación no crear tres grupos ficticios.
- **brecha:** Brecha solo con n≥10 en ambos grupos; sin respaldo automático ni cambio semántico de grupos. Mostrar medianas y n insuficiente. Comparación general solo como visual separado y rotulado.
- **conectividad:** Mantener completa=100 %, parcial<100 %. VFI informado; P13_i=2 permite cero estructural si cantidad vacía/0; P13_i=1 exige cantidad válida. Mismo criterio P14. Denominador>0, proporción 0–100 %.
- **faltantes:** Vacío real permanece NULL; cero declarado se conserva. No imputar municipios sin reporte. Los ceros estructurales requieren respuesta padre explícita y válida.
- **cobro:** CobroEmisión=100×Actual/Emisión inicial: referencia descriptiva, no eficiencia ajustada. No recortar >100 %; señalarlos para revisar cortes/actualizaciones.
- **referencias:** Ejecución≥100 %=alcanza PIM, no prueba de buena gestión. Percentiles describen posición relativa; no son metas oficiales.
- **elegibilidad:** Cada indicador tiene su propia bandera. I14 no exige todos los campos de I11/I12/I16. Filtros de capacidad no reducen el universo del denominador de cobertura.
- **categoria_historia:** No asignar vigencia anual a la categoría CSV. SISMEPRE clasificación 2022 es atributo distinto cuya semántica requiere respaldo antes de agrupar.
- **umbrales:** n mínimo=10 y 100 % son parámetros/reglas explícitas; sí pueden estar en configuración. Conteos, medianas y cortes observados nunca se fijan como constantes.
- **fuentes_comparadas:** Las razones SIAF/SISMEPRE son comparaciones entre fuentes; no asumir participaciones contables, causalidad ni igualdad exacta de conceptos.

## Evidencia y decisiones pendientes

Se reconocen 469 elegibles del diagnóstico básico; pago web: 49 sí y 420 no dentro de I6. En I12 hay 470 elegibles: 311 conectividad completa y 159 parcial. Esto permite comparación general, pero no garantiza n≥10 dentro de cada filtro.

Hay 14 casos con personal tributario mayor que personal total: el cociente de peso queda inválido, sin eliminar sus importes ni otros indicadores. Se detectan 35 razones de cobro/emisión superiores a 100 % en el universo con ambos datos; no se recortan ni se declaran erróneas automáticamente.

Cortes anuales: recaudación y emisión estadística 2022, aplicación 2023 periodo 1, formularios 7 y 6; saldos estadística 2022, aplicación 2024 periodo 2, formulario 8. La aplicación posterior es recopilación/actualización, no otro ejercicio monetario.

Clasificación SISMEPRE 2022 observada A–E: A=74, B=117, C=42, D=129, E=295; 1.217 entidades RENAMU sin clasificación encontrada en ese archivo/año. Presencia no prueba equivalencia con la categoría A–G del CSV.

## Trabajo necesario en el modelo

1. Silver: conservar indicadores de ausencia, separar cero estructural y faltante; preparar conteos afectos y atributos RENAMU con reglas validadas.
2. Gold: crear hechos prediales anuales específicos y atributos con fecha de referencia. El Gold actual SIAF agrega a genérica, por lo que no permite aislar predial por medida.
3. Calidad: comparar sumas antes/después, cardinalidad y cobertura; registrar observaciones y elegibilidad por indicador. El cambio de vacíos a NULL puede cambiar resultados: documentar, no forzar conciliación con la imputación antigua.
4. Power BI: implementar nuevas medidas y seis páginas; n por visual, parámetros n mínimo y referencias, filtros de cobertura protegidos.

## Cómo reproducir

```powershell
docker compose exec -T spark python3 pipelines/spark/validar_propuesta_predial.py
```

Evidencia: `calidad/indicadores/propuesta_predial_2022/Validacion.json` y `Perfiles.csv`. No se escriben capas publicadas. Los campos RENAMU nuevos se contrastaron con el diccionario oficial local, páginas físicas 3–4 (equipos), 8 (personal total), 9 (asistencia) y 21 (personal tributario/canales/área).

## Estado de implementación

Las siete tablas de la extensión se construyeron con PySpark desde Bronze y se verificaron con 89.952 comparaciones de valores y elegibilidad frente al perfil independiente. Los 125 archivos Parquet históricos conservaron tamaño y fecha de modificación. Guía: `Pipeline_predial_2022.md`. El trabajo de Power BI todavía no se considera implementado.
