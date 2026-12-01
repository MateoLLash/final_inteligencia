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
El repositorio es privado: el propietario debe invitar a sus compañeros para que puedan descargarlo con sus cuentas de GitHub.

## Informe vigente

Las seis páginas analizan **2022**, cruzando SIAF, SISMEPRE y RENAMU. El modelo contiene las **15 tablas de Gold**, incluidos los hechos históricos de SIAF 2009–2026. El selector histórico de las dos primeras páginas es una ampliación pendiente.

Las medidas están dentro de `FactPredialIntegrado2022`, organizadas por indicador. Consulta [la guía del informe](powerbi/Predial2022/GUIA.md) y [su estado de validación](powerbi/Predial2022/EstadoValidacion.json). El proyecto anterior se conserva en `powerbi/InformeMunicipal` como antecedente.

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

Para reconstruir todo, descarga el paquete de fuentes de la **entrega de GitHub** y extráelo en la raíz, conservando `medallion/bronze/...`. [fuentes.json](pipelines/spark/fuentes.json) identifica los 29 originales, tamaños y SHA-256. Los archivos grandes se distribuyen fuera del historial Git; no se han eliminado del proyecto original.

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
