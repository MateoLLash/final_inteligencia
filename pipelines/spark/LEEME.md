# Pipeline municipal con PySpark y Docker

Este es el proceso objetivo pedido por el profesor. Usa Apache Spark 3.5.7 y Python dentro de Docker. Las entradas son los CSV originales de SIAF, SISMEPRE, RENAMU y categorías. No depende de los CSV derivados de municipalidades/integracion ni de los auxiliares Node.

## Cómo leer el código

Los 13 programas Python tienen instrucciones separadas, sangría uniforme, llamadas largas distribuidas y encabezados numerados `# %%`. Las funciones principales incluyen explicaciones y los bloques de transformación indican sus pasos. Empieza por `ejecutar.py` para ver la coordinación, `plata.py` para Bronze → Silver y `oro.py` para Silver → Gold.

Los encabezados ayudan a navegar en el editor; la ejecución configurada sigue siendo mediante Docker. El notebook `notebooks/01_Recorrido_medallion.ipynb` añade explicaciones, consultas y muestras reutilizando estos módulos, sin duplicar las transformaciones. JupyterLab está configurado en localhost:8000; `Iniciar_notebook.ps1` inicia el servicio y muestra el enlace. Detener el kernel antes de ejecutar el pipeline completo para liberar memoria.

El cambio de presentación del código se comprobó por equivalencia estructural de las operaciones, compilación dentro de Docker y seis pruebas de conservación/publicación. El registro está en `calidad/spark/FormatoPipelines.json`.

## Archivos en el orden en que se ejecutan

| Programa | Qué hace | Resultado |
|---|---|---|
| ingesta.py | Inventaría encabezados, selecciona una versión SIAF por año, verifica SHA-256 y mide la ingesta | Bronze y manifiesto JSON de originales |
| comun.py | Crea SparkSession, define StructType explícito del aterrizaje y proporciona validaciones | Funciones comunes |
| plata.py auditoria | Lee manifiestos con multiLine=True; conserva tiempos ausentes como null | silver/auditoria Parquet |
| plata.py siaf | Filtra municipalidades, convierte tipos con Spark SQL y valida duplicados | silver/fact_siaf particionado por anio |
| plata.py dimension | Relaciona nombres normalizados con UBIGEO; integra RENAMU y genera trazabilidad | dim_municipalidad, trazabilidad y pendientes Parquet |
| plata.py sismepre | Interpreta títulos, elige cortes, evita anual + mensual y agrega por concepto | fact_sismepre y detalle Parquet |
| oro.py | Crea tablas para los seis dashboards y el agregado por categoría/año | Once conjuntos Gold Parquet |
| publicar.py | Mueve los datos validados a sus rutas; conserva recuperación temporal hasta verificar | Rutas vigentes sin copias completas por ejecución |
| verificar.py | Lee de nuevo los Parquet publicados y contrasta claves y montos | PruebasSpark.json |

ejecutar.py coordina las transformaciones. descargar.py permite descargar desde una URL directa o inspeccionar enlaces de una página; es opcional porque los CSV ya fueron entregados. También convierte una hoja Excel explícita a CSV sin borrar el original. No inventa URLs, columnas ni hojas.

`fuentes.json` registra los 29 originales canónicos en Bronze. `ingesta.py` los reutiliza sin requerir las carpetas originales de la raíz. Las entregas nuevas van a `entradas/<fuente>/`; después de verificar la copia Bronze y registrar el manifiesto, se retira la copia de la bandeja. `conceptos.py` clasifica los títulos prediales y se distribuye a los workers Spark. Los cuatro CSV de `calidad/referencias` conservan controles para conciliación, sin mantener toda la versión anterior.

## Cómo interpretar el esquema explícito

catalogo_esquemas.json registra la lista completa y ordenada de columnas reales, separador y codificación por archivo. Context.read construye un StructType de StringType para la lectura inicial y exige la cabecera. Después, Spark SQL convierte años y meses a enteros e importes a DECIMAL(24,2). Los identificadores se conservan como texto. No se usa inferSchema.

Los campos RENAMU codificados Pxx/Cxx permanecen como texto en la fuente; no se inventan descripciones ni indicadores de personal/software. Silver extrae únicamente identificación y tipo municipal codificado.

## Relación municipal

UBIGEO es un STRING de seis dígitos. SIAF lo forma con departamento + provincia + distrito; SISMEPRE y RENAMU lo incluyen. La PK de dim_municipalidad es ubigeo y los hechos tienen esa FK. SEC_EJEC se conserva como atributo de trazabilidad y para comparar con el proceso anterior.

El cruce de categorías es una transformación Silver: las abreviaturas y tildes se normalizan; los nombres provinciales pueden usar su alias sin sufijo. Solo una identidad y una categoría por nombre pueden asignar una letra. Un nombre genérico ambiguo no invalida automáticamente otra coincidencia específica unívoca. Las diferencias con las categorías anteriores se documentan en CambiosCategorias.json.

Una categoría pendiente no implica un huérfano: el municipio puede estar en la dimensión con UBIGEO válido y categoría “Sin categoria identificada”. Los LEFT JOIN conservan sus montos. Los huérfanos se cuentan con left_anti; no se eliminan para que pase la prueba.

## Cobertura y sumas

Se mantienen 2009–2026. Para 2025 se selecciona Mensual y para 2026 Diario. Las versiones alternativas se conservan en Bronze, pero no se concatenan. El corte 2026 es parcial hasta noviembre y la comparación interanual usa hasta octubre.

SISMEPRE prefiere resumen anual técnico 13, una aplicación y periodo; si falta, toma meses de una aplicación y el último periodo por entidad/mes. No suma anual con meses. En 2026 el formulario 8 es recaudación y el 7 emisión. Se valida por título, no solo por número.

Los ceros y ajustes no se borran. Los montos de las nuevas tablas se comparan exactamente con los controles anuales previos: no se interpreta un cambio tecnológico como autorización para cambiar cifras.

## Ejecución en Docker

```powershell
docker compose up -d --build
docker compose ps
docker compose exec -T spark python3 pipelines/spark/ingesta.py --run MI_EJECUCION
docker compose exec -T spark /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1536m pipelines/spark/ejecutar.py --run MI_EJECUCION
```

Durante el cálculo, cada ejecución tiene salidas temporales. Al publicar se mueven a medallion/silver y medallion/gold; la ejecución conserva manifiesto, catálogo y estado. La recuperación de la versión anterior se retira solo al aprobar la verificación independiente de esa misma corrida. Silver y Gold contienen Parquet y sus metadatos técnicos (_SUCCESS y CRC). Cada carpeta Parquet puede tener varios part-*.parquet: juntos forman una tabla, no son versiones repetidas.

Para continuar después de corregir un error operativo: ejecutar.py --run MI_EJECUCION --etapa dimension, sismepre u oro, según la última etapa completada. No usar una continuación para saltar validaciones o particiones faltantes. La publicación bloquea cualquier falla de calidad registrada.

docker compose down detiene el contenedor; los datos persisten porque el proyecto completo está montado en /workspace. No se necesita un servidor Spark externo ni iniciar sesión en la nube.

## Auditoría y límites

Los manifiestos antiguos no traen duración de descarga. No se inventa: segundos permanece null y se señala NO_REGISTRADO_EN_MANIFIESTO_ANTIGUO. La nueva ingesta mide lectura/hash/copia; no representa tiempo de descarga. descargar.py sí registra tiempo de red cuando se utiliza.

La depuración ejecutada con Depurar_proyecto.ps1 reconstruyó la auditoría desde el manifiesto vigente de 29 originales y retiró manifiestos, derivados, mapas y capas antiguos. Las nuevas ejecuciones regeneran categorías y pendientes en Silver y no utilizan los derivados antiguos. Depuracion.json conserva el inventario de lo retirado.

BD_Muestra_2022_0.xlsx no está presente. El pipeline no depende de sus columnas y lo registra como fuente ausente. Para usarlo se necesita el archivo, la hoja y su significado; instalar openpyxl no sustituye esos datos.

Referencias oficiales: https://spark.apache.org/docs/3.5.7/sql-data-sources-csv.html y https://spark.apache.org/docs/3.5.7/sql-data-sources-parquet.html. Imagen Apache: https://github.com/apache/spark-docker.

## Extensión predial integrada 2022

`predial.py` implementa nuevas tablas Silver/Gold para los 16 indicadores. `validar_propuesta_predial.py` es el perfil independiente de los originales que permite contrastarlas. Guía y comandos: `documentacion/Pipeline_predial_2022.md`. Las tablas históricas conservan su contrato; la extensión mantiene faltantes en lugar de imputarlos indiscriminadamente.
