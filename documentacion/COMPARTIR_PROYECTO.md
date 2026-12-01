# Descargar y abrir el proyecto completo

## Para ver los dashboards

1. Descarga el repositorio con **Code → Download ZIP**, o clónalo con Git.
2. Extrae todas las carpetas en una ubicación corta, por ejemplo `C:\Proyectos\municipalidades`. No abras el PBIP dentro del ZIP.
3. Cierra Power BI Desktop si ya está abierto.
4. Ejecuta `Preparar_y_abrir.cmd`. Este configura `FolderGold` para tu computadora y abre el informe.
5. En Power BI Desktop, aplica los cambios de consultas si se solicita y pulsa **Actualizar**. La primera carga puede tardar varios minutos.

También puedes ejecutar `Configurar_proyecto.ps1` desde PowerShell y abrir manualmente `powerbi/Predial2022/Predial2022.pbip`.

Necesitas Power BI Desktop para Windows compatible con el formato del proyecto. La versión de construcción fue noviembre de 2026. No necesitas Docker ni ejecutar los pipelines para ver el informe: Gold ya está incluido.

## Qué incluye el repositorio

- Power BI: PBIP, definición de las seis páginas y modelo semántico.
- Gold y Silver: datos Parquet listos para consultar.
- Pipelines Python/PySpark, Docker Compose y Dockerfile.
- Notebook del recorrido Medallion y documentación.
- Manifiestos de las 29 fuentes originales y evidencia de calidad.

No se distribuyen cachés locales de Power BI, checkpoints de Jupyter, dependencias instaladas ni copias de respaldo. No forman parte de los datos analíticos.

## Para ejecutar todo desde Bronze

Los CSV originales ocupan varios GB y algunos superan el límite de archivos de GitHub. Se entregan comprimidos en un paquete de Bronze, separado del código. Descarga ese paquete en la entrega de GitHub y extráelo **en la raíz del proyecto**, conservando `medallion/bronze/...`. Esto completa los datos originales sin cambiar Silver ni Gold.

Descarga: [Fuentes_Bronze.zip](https://github.com/MateoLLash/final_inteligencia/releases/download/entrega-2026-12-01/Fuentes_Bronze.zip). Su tamaño y SHA-256 están en [Fuentes_Bronze_entrega.json](Fuentes_Bronze_entrega.json). Para abrir Power BI no necesitas este paquete: Gold ya está en el repositorio.

Con Docker Desktop iniciado, sigue `pipelines/spark/LEEME.md` para ejecutar `Ejecutar_pipeline.ps1`. Para explorar el notebook, sigue `notebooks/LEEME.md` e inicia `Iniciar_notebook.ps1`.

## Sobre los años y las medidas

Las seis páginas actuales corresponden al análisis predial integrado de **2022**. Los hechos históricos de SIAF 2009–2026 también están en el modelo, pero las dos primeras páginas todavía no tienen un selector histórico habilitado.

Las medidas están dentro de `FactPredialIntegrado2022`; no existe una tabla independiente Medidas. Las dimensiones y los hechos mantienen sus nombres de Gold. Consulta `powerbi/Predial2022/GUIA.md` para interpretar los indicadores y las figuras.

## Si aparece un error

- **No se encuentra una ruta:** vuelve a ejecutar el configurador con Power BI cerrado.
- **Falta un archivo del proyecto:** descarga todas las carpetas, no solo el `.pbip`.
- **No hay datos tras la primera apertura:** pulsa Actualizar; no se incluye la caché local de otra computadora.
- **PowerShell bloquea el script:** configura manualmente `FolderGold` en Transformar datos → Administrar parámetros para que apunte a `medallion\gold` de tu descarga.
