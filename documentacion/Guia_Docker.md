# Docker explicado con este proyecto

## Para qué lo usamos

Docker proporciona un entorno Linux con Python, Java y Apache Spark ya preparados. Así no dependemos de tener las mismas instalaciones en cada computadora. **Los programas Python realizan el ETL/ELT; Docker proporciona el entorno donde se ejecutan.** Docker no interpreta las municipalidades ni calcula indicadores por sí mismo.

El recorrido es: archivos originales en Bronze → PySpark limpia y relaciona en Silver → PySpark agrega en Gold → Power BI lee Gold. Power BI Desktop se ejecuta en Windows, fuera del contenedor.

## Conceptos y lo que verás en Docker Desktop

| Concepto | En este proyecto | Qué significa |
|---|---|---|
| Imagen | `municipalidades-spark:3.5.7` | Plantilla de software: Spark, Python, Java y dependencias. No contiene una segunda copia de tus CSV. |
| Imagen base | `apache/spark:3.5.7-python3` | Entorno Apache sobre el que construimos nuestra imagen. |
| Contenedor | `final_inteligencia-spark-1` | Instancia de la imagen que puede ejecutar nuestros programas. |
| Servicio Compose | `spark` | Nombre corto usado en los comandos `docker compose exec`. |
| Montaje de carpeta | `.:/workspace` | La carpeta Windows del proyecto aparece dentro de Linux como `/workspace`. Son los mismos archivos, no una copia adicional. |
| Motor Docker | Motor Linux de Docker Desktop | Ejecuta y administra los contenedores. Debe estar iniciado. |

En **Containers** puedes expandir `final_inteligencia` y abrir `spark`. Verás estado, uso de recursos, terminal y archivos, según la versión de Desktop. En **Images** aparecen las plantillas descargadas o construidas. La sección **Volumes** se centra en volúmenes administrados: este proyecto usa un montaje de carpeta, por lo que no necesita un volumen con nombre propio.

Si aparecen contenedores de PostgreSQL o pgAdmin de otros trabajos, no son componentes de este pipeline. No necesitas iniciarlos ni borrarlos para ejecutar este proyecto.

## Qué contiene cada archivo de configuración

`docker/Dockerfile` es la receta para construir la imagen:

- `FROM apache/spark:3.5.7-python3`: parte de Spark con Python y Java compatibles.
- `USER root`: permite instalar dependencias dentro de Linux.
- `RUN ... requests==2.32.4 openpyxl==3.1.5`: agrega descarga HTTP y lectura opcional de Excel. No descarga automáticamente las fuentes municipales.
- `WORKDIR /workspace`: establece la carpeta de trabajo dentro del contenedor.

`compose.yml` define cómo ejecutar esa imagen:

| Parte | Explicación |
|---|---|
| `services: spark` | Declara nuestro único servicio. |
| `build` y `dockerfile` | Indican dónde está la receta de construcción. |
| `image` | Nombre de la imagen resultante. |
| `user: "0:0"` | Usuario y grupo Linux del contenedor; no es una contraseña. |
| `working_dir: /workspace` | Hace que las rutas de los comandos comiencen en el proyecto. |
| `entrypoint: []` | Permite usar nuestro comando de arranque en lugar del arranque predeterminado de la imagen. |
| `command: jupyter lab ...` | Inicia JupyterLab para consultar y explicar el proyecto. **No ejecuta automáticamente el pipeline.** |
| `ports: 127.0.0.1:8000:8888` | Hace accesible Jupyter desde localhost:8000 únicamente en este equipo. |
| `ports: 127.0.0.1:4040:4040` | Publica Spark UI mientras una aplicación Spark esté activa y escuche en ese puerto. |
| `PYTHONPATH` | Permite que el kernel Python encuentre PySpark y Py4J de la imagen Spark. |
| `PYSPARK_SUBMIT_ARGS` | Configura el Spark iniciado desde el kernel con dos hilos y memoria del driver; también permite consultar Spark UI. |
| `PYSPARK_PYTHON: python3` | Python que utilizarán los procesos Spark. |
| `PYTHONUNBUFFERED: "1"` | Muestra mensajes Python sin esperar a llenar un búfer. |
| `SPARK_LOCAL_HOSTNAME: localhost` | Identifica el driver local dentro del contenedor sin limitar Spark UI a su interfaz de loopback interna. |
| `volumes: .:/workspace` | Comparte fuentes, código, resultados y controles con Windows. |
| `mem_limit: 4g` | Límite de memoria del contenedor; no significa que use siempre 4 GB. |
| `cpus: 2` | Limita el uso de CPU del servicio. |
| `shm_size: 512m` | Tamaño disponible para memoria compartida de Linux. |

`.dockerignore` excluye los datos del proceso de construcción de la imagen. Los datos se acceden mediante el montaje, por lo que reconstruir la imagen no implica empaquetar los casi 8 GB de originales.

## Comandos y qué producen

Ejecutar desde la raíz `final_inteligencia` en PowerShell:

```powershell
docker compose up -d --build
docker compose ps
docker compose exec -T spark python3 --version
docker compose exec -T spark python3 pipelines/spark/ingesta.py --inventario
.\Ejecutar_pipeline.ps1 -SoloVerificar
```

El primer comando construye la imagen si hace falta e inicia el servicio. `-d` lo deja en segundo plano. `ps` muestra si está activo. `exec` ejecuta un programa dentro del contenedor; `-T` evita requerir una terminal interactiva. El inventario solo lee cabeceras y rutas, no vuelve a procesar todos los años. `-SoloVerificar` lee las salidas Parquet vigentes y comprueba sus claves y cifras.

Para procesar de nuevo todas las fuentes:

```powershell
.\Ejecutar_pipeline.ps1
```

El lanzador inicia Docker, prepara Bronze, llama a `spark-submit`, publica Silver/Gold, verifica y retira la recuperación temporal. No es necesario ejecutar por separado todos esos pasos. El procesamiento completo tarda bastante más que iniciar el contenedor o verificar los resultados.

`spark-submit --master "local[2]" --driver-memory 1536m` inicia una aplicación Spark con dos hilos de trabajo locales y 1536 MB asignados al driver. No significa que haya dos computadoras ni un clúster remoto.

## Archivos y resultados dentro del contenedor

En la terminal del contenedor puedes consultar:

```sh
pwd
ls /workspace
ls /workspace/medallion
ls /workspace/medallion/gold
```

| Ruta Linux | Lo que contiene |
|---|---|
| `/workspace/medallion/bronze` | CSV originales y manifiestos de ingesta. |
| `/workspace/medallion/silver` | Datos limpios, relaciones, categorías pendientes, trazabilidad y auditoría. |
| `/workspace/medallion/gold` | Tablas preparadas para los seis dashboards. |
| `/workspace/pipelines/spark` | Programas Python y configuración. |
| `/workspace/calidad/spark` | Resultados de pruebas y conciliaciones. |
| `/workspace/powerbi` | Archivos del informe; Desktop los abre desde Windows. |

Las carpetas Parquet contienen `part-*.parquet`, `_SUCCESS` y archivos CRC. Las partes pueden contener filas diferentes de una misma tabla; no deben borrarse como si fueran copias duplicadas.

## Estado, registros y apagado

Un contenedor **Up** significa que está disponible. Su proceso principal es JupyterLab, por lo que puede estar activo aunque ningún pipeline esté procesando datos. El pipeline completo se inicia desde el lanzador; el notebook ejecuta las consultas que seleccionas por celdas.

`docker compose logs spark` muestra los mensajes de JupyterLab. Los mensajes del pipeline ejecutado con `compose exec` aparecen en la consola donde lo iniciaste; los resultados duraderos están en `calidad/spark` y en los metadatos de la ejecución. Los resultados de las consultas del notebook se muestran bajo cada celda.

JupyterLab está en `http://localhost:8000`; el token local configurado es `municipalidades`. El notebook está en `notebooks/01_Recorrido_medallion.ipynb`. Spark UI está en `http://localhost:4040` mientras la sesión Spark del kernel esté activa. La interfaz Spark muestra trabajos y etapas, no es un visor permanente de tablas. El servidor no es una base de datos relacional.

Para iniciar y obtener el enlace, ejecutar `./Iniciar_notebook.ps1` en PowerShell. Ejecutar el notebook de arriba hacia abajo. Antes de ejecutar el pipeline completo, utilizar **Kernel → Shut Down Kernel**: cerrar solo la pestaña no garantiza liberar memoria. Jupyter y Spark comparten el límite de 4 GB del contenedor.

```powershell
docker compose stop
docker compose start
docker compose down
```

`stop` detiene el contenedor y `start` lo vuelve a iniciar. `down` retira el contenedor y su red Compose. Los archivos del proyecto permanecen en Windows gracias al montaje. Al volver a usar `up`, se crea un contenedor si hace falta. **Borrar una carpeta dentro de `/workspace` sí borra esa misma carpeta en Windows.** Docker no es una copia de seguridad.

## Nuevos datos sin duplicar originales

`pipelines/spark/fuentes.json` registra las 29 fuentes canónicas guardadas en Bronze. El pipeline puede volver a procesarlas sin tener una segunda copia en las carpetas antiguas de la raíz. Una entrega nueva se coloca en `entradas/SIAF`, `entradas/SISMEPRE`, `entradas/RENAMU` o `entradas/municipalidades`.

La ingesta calcula la huella SHA-256, conserva el contenido en Bronze, registra el manifiesto y actualiza el registro de fuentes. Solo después retira la copia transitoria de `entradas`. Si cambia el contenido del mismo archivo, Bronze conserva la versión anterior y guarda otra versión con una huella distinta. Las entregas Excel originales se conservan; su conversión se incorpora únicamente con esquema y significado confirmados.

Las versiones SIAF Diario y Mensual con contenido diferente permanecen en Bronze. La configuración elige una por año; no las concatena ni suma ambas.
