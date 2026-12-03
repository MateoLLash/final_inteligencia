# Ingresos municipales y gestión predial del Perú

Proyecto académico con arquitectura Medallion, pipelines **Python/PySpark**, datos **Parquet**, **Docker/JupyterLab** y seis páginas en **Power BI Desktop**.

## Abrir en otra computadora

1. Descarga o clona **todo el repositorio** y extrae el ZIP si corresponde.
2. Cierra Power BI Desktop y ejecuta **`Preparar_y_abrir.cmd`**.
3. El configurador adapta la ruta de Gold y abre [Predial2022.pbip](powerbi/Predial2022/Predial2022.pbip).
4. Aplica los cambios pendientes de consultas y pulsa **Actualizar**. La primera carga tarda varios minutos.

No abras el PBIP dentro del ZIP ni descargues solamente ese archivo. **Silver y Gold están incluidos**: para ver el informe no necesitas ejecutar Docker ni reconstruir los datos.

Instrucciones y solución de errores: [Compartir y configurar](documentacion/COMPARTIR_PROYECTO.md).

Repositorio: [MateoLLash/final_inteligencia](https://github.com/MateoLLash/final_inteligencia).
La [entrega del proyecto](https://github.com/MateoLLash/final_inteligencia/releases/tag/entrega-2026-12-01) incluye el paquete verificado de los 29 originales de Bronze.
El repositorio está configurado como público: tus compañeros pueden descargarlo mediante su enlace.

## Informe vigente

Las páginas **1–2 permiten seleccionar 2017–2026**, con información predial compatible de SIAF y SISMEPRE. Las páginas **3–6 permiten seleccionar 2019–2026**, incorporando el RENAMU del ejercicio elegido. El SIAF general 2009–2026 se conserva, pero no todos sus años tienen componentes SISMEPRE para estos indicadores.

El modelo contiene **19 tablas visibles de Gold**, seis auxiliares ocultas y **104 medidas** dentro de `FactPredialIntegrado`. Las tablas terminadas en `2022` conservan la instantánea original. Consulta [la guía](powerbi/Predial2022/GUIA.md), [la ampliación multianual](documentacion/Ampliacion_multianual.md) y [la validación](powerbi/Predial2022/EstadoValidacion.json).

**2026 es parcial:** caja hasta junio, PIM reportado hasta noviembre y sin saldos SISMEPRE 2026 para I08. En 2017 I01 no tiene recaudación SISMEPRE compatible, aunque I02–I04 sí tienen componentes. El pie del informe informa los cortes.

| Carpeta | Contenido |
|---|---|
| `medallion/bronze` | Originales y manifiestos de trazabilidad. Los CSV grandes se distribuyen en un paquete descargable separado. |
| `medallion/silver` | Datos limpios e integrados en Parquet. |
| `medallion/gold` | Dimensiones, hechos y resumen para análisis. |
| `medallion/ejecuciones` | Estados y metadatos de ejecución. |
| `pipelines/spark` | Procesamiento y validación con PySpark. |
| `notebooks` | Recorrido explicado de las capas y consultas. |
| `powerbi` | Proyectos PBIP, visuales y scripts de construcción. |
| `documentacion` | Arquitectura, fuentes, indicadores, diccionarios y guías. |
| `calidad` | Evidencia de calidad y pruebas. |
| `docker` | Entorno de ejecución reproducible. |

## Ejecutar desde Bronze

Para reconstruir todo, descarga el paquete de 29 fuentes de la **entrega inicial de GitHub** y el paquete adicional RENAMU_2023_2026.zip de la [actualizacion multianual](https://github.com/MateoLLash/final_inteligencia/releases/tag/actualizacion-multianual-2026-12-01) y extráelo en la raíz, conservando `medallion/bronze/...`. [fuentes.json](pipelines/spark/fuentes.json) identifica los 73 originales, tamaños y SHA-256. Los archivos grandes se distribuyen fuera del historial Git; no se han eliminado del proyecto original.

Con Docker Desktop iniciado:

```powershell
.\Ejecutar_pipeline.ps1 -Ayuda
.\Ejecutar_pipeline.ps1
.\Ejecutar_pipeline.ps1 -SoloVerificar
.\Iniciar_notebook.ps1
```

Guías: [pipeline](pipelines/spark/LEEME.md), [Docker](documentacion/Guia_Docker.md) y [notebook](notebooks/LEEME.md).

## Interpretación

SIAF aporta presupuesto y recaudación; SISMEPRE, información predial; RENAMU, capacidades municipales. SISMEPRE y RENAMU no explican cómo se gasta todo el ingreso municipal. Las categorías proceden del CSV entregado y no tienen una vigencia anual demostrada.

UBIGEO conecta las municipalidades. Los faltantes no se convierten automáticamente en cero y no se asignan categorías a homónimos sin evidencia. La cobertura cambia por indicador. Las diferencias entre grupos describen asociaciones, no causalidad.

## Archivos locales excluidos

No se versionan cachés `.pbi`, checkpoints de Jupyter, entornos virtuales, secretos, logs, respaldos ni binarios PBIX. Esto no elimina los archivos de tu computadora. Silver y Gold sí están incluidos.

## RENAMU desde 2019

La [ampliación 2019–2021](documentacion/RENAMU_2019_2021.md) incorpora las tres ediciones antiguas y sus equivalencias. Para reconstruir desde Bronze descarga también [RENAMU_2019_2021.zip](https://github.com/MateoLLash/final_inteligencia/releases/download/renamu-2019-2021-2026-12-02/RENAMU_2019_2021.zip). Hay 73 originales registrados: 45 archivos RENAMU de ocho ediciones, 20 SIAF, 7 SISMEPRE y categorías. Gold conserva los importes financieros y los resultados anteriores de 2022–2026.
