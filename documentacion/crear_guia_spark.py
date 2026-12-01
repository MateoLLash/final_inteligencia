"""Crea la guía Word de la versión Spark con evidencia real, después de validar."""
from pathlib import Path
import json
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
ROOT=Path(__file__).resolve().parents[1]
Q=json.loads((ROOT/'calidad/spark/ResumenSpark.json').read_text(encoding='utf-8'))
P=json.loads((ROOT/'calidad/spark/PruebasSpark.json').read_text(encoding='utf-8'))
D=Document();s=D.sections[0]
s.page_width=Inches(8.27);s.page_height=Inches(11.69)
s.top_margin=s.bottom_margin=Inches(.7);s.left_margin=s.right_margin=Inches(.75)
for name in ['Normal','Title','Heading 1','Heading 2']:
    st=D.styles[name];st.font.name='Calibri';st.font.color.rgb=RGBColor(0,0,0)
    st.font.size=Pt(11 if name=='Normal' else 25 if name=='Title' else 19 if name=='Heading 1' else 13)
D.styles['Normal'].paragraph_format.space_after=Pt(8)
for st in D.styles:
    for el in list(st.element.iter(qn('w:pBdr'))):el.getparent().remove(el)
footer=s.footer.paragraphs[0];footer.alignment=2;footer.add_run('Proyecto municipal PySpark  |  ')
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
def p(t):D.add_paragraph(t)
def h(t):D.add_heading(t,1)
def sub(t):D.add_heading(t,2)
def page():D.add_page_break()
def table(head,rows):
    t=D.add_table(rows=1,cols=len(head));t.style='Table Grid'
    for cell,v in zip(t.rows[0].cells,head):
        cell.text=v;shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E4F0E3');cell._tc.get_or_add_tcPr().append(shade)
    for row in rows:
        for cell,v in zip(t.add_row().cells,row):cell.text=str(v)
    for row in t.rows:
        no=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no)
        for cell in row.cells:
            for par in cell.paragraphs:
                par.paragraph_format.space_after=Pt(3)
                for run in par.runs:run.font.size=Pt(10)

D.add_heading('Pipeline municipal con PySpark y Docker',0)
p('Arquitectura Medallion con Parquet y esquema estrella por UBIGEO')
p('Versión del proyecto adaptada a los requisitos del profesor  |  17 de noviembre de 2026')
p('Este documento explica el procesamiento que conserva las fuentes municipales en Bronze, las prepara con Spark SQL en Silver y genera Gold exclusivamente en Parquet. Sustituye la ejecución principal con DuckDB; se conservan cuatro CSV de referencia para conciliar cifras y categorías, sin mantener las capas anteriores completas.')
table(['Requisito','Implementación'],[
('Python y PySpark en Docker','compose.yml utiliza la imagen Apache Spark 3.5.7 y un volumen persistente del proyecto.'),
('Bronze crudo y auditoría','Manifiestos con huellas y tiempos de ingesta. Los tiempos históricos ausentes no se inventan.'),
('Silver Parquet','Esquemas explícitos, limpieza SQL, dimensión municipal, hechos y trazabilidad de categorías.'),
('Esquema estrella','UBIGEO de seis dígitos como PK municipal y FK de los hechos; año como clave temporal.'),
('Gold Parquet','Diez tablas para los dashboards y un agregado adicional por categoría y año.'),
('Calidad',f"{Q['pruebas']} controles en la carga y {P['pruebasAprobadas']} pruebas independientes. Fallas registradas: {Q['fallas']}.")])
sub('Cobertura real')
p('SIAF mantiene los ejercicios 2009–2026. En 2025 se usa Mensual y en 2026 Diario, sin concatenar versiones. El corte 2026 es parcial hasta noviembre. SISMEPRE conserva sus propios cortes y cobertura. RENAMU corresponde a 2022; las categorías A–G son las recibidas sin atribuirles una vigencia anual.')
sub('Power BI')
p('El proyecto editable conserva las seis páginas. Las consultas se adaptan para combinar archivos Parquet y las relaciones municipales utilizan UBIGEO. La actualización del modelo y la prueba de filtros dentro de Desktop se registran por separado; los controles de datos no sustituyen esa revisión.')

page();h('Ejecución del pipeline')
p('El comando principal es .\\Ejecutar_pipeline.ps1. PowerShell solo coordina Docker: los programas de ingesta y procesamiento corren dentro del contenedor.')
table(['Archivo','Función dentro del proceso'],[
('compose.yml y docker/Dockerfile','Definen servicio, versión de Spark, dependencias y volumen /workspace.'),
('pipelines/spark/ingesta.py','Inventaría fuentes, comprueba copias Bronze y genera manifiesto y catálogo de esquemas.'),
('pipelines/spark/comun.py','Configura SparkSession, lectura explícita, escritura Parquet y validaciones comunes.'),
('pipelines/spark/plata.py','Construye auditoría, fact_siaf, dim_municipalidad, trazabilidad y fact_sismepre.'),
('pipelines/spark/oro.py','Agrupa hechos, crea dimensiones de consumo y reconcilia importes.'),
('pipelines/spark/publicar.py','Mueve resultados validados; retira la recuperación temporal tras verificar.'),
('pipelines/spark/verificar.py','Lee de nuevo los Parquet vigentes y comprueba sus claves y montos.')])
sub('Comandos para explicar en clase')
p('docker compose up -d --build inicia el contenedor. docker compose ps muestra su estado. docker compose exec -T spark permite ejecutar Python o spark-submit dentro de ese servicio. docker compose down lo detiene; los datos permanecen porque están en el volumen del proyecto.')
sub('Cómo se reanuda')
p('Una ejecución tiene un identificador. Las particiones SIAF terminadas y con control guardado pueden reutilizarse. Las etapas dimension, sismepre y oro permiten continuar tras corregir un error operativo. No se utiliza la reanudación para ocultar fallas de calidad ni para declarar completos años que faltan.')
sub('Herramientas opcionales de ingesta')
p('descargar.py utiliza requests para una URL directa o para inspeccionar enlaces. También permite convertir una hoja Excel explícita a CSV con openpyxl. Estas rutas son opcionales: la carga efectuada parte de los CSV ya entregados y no se presenta como una nueva descarga del MEF.')

page();h('Bronze y lectura controlada')
p('Bronze conserva los originales con una carpeta identificada por los primeros caracteres de SHA-256. Si el contenido no cambia, la copia se reutiliza. Si cambia, se conserva una versión distinta. El manifiesto registra qué insumos alimentaron la ejecución.')
table(['Control','Interpretación'],[
('Fuente y ruta Bronze','Identifican el archivo original y la copia utilizada.'),
('SHA-256 y bytes','Permiten verificar identidad de contenido y tamaño.'),
('Segundos de ingesta','Miden lectura, hash y copia de esta ejecución. No se confunden con tiempo de descarga.'),
('Tiempos antiguos ausentes','Se mantienen null y se identifican como no registrados.'),
('Auditoría Spark','Lee manifiestos JSON con multiLine=True y guarda silver/auditoria en Parquet.')])
sub('Esquemas explícitos y tipos')
p('catalogo_esquemas.json conserva nombres y orden reales de columnas. La lectura inicial usa StructType con columnas de texto; Spark SQL convierte años y meses a enteros e importes a DECIMAL(24,2). Los identificadores permanecen como STRING. No se utiliza inferSchema para adivinar tipos.')
p('SIAF tiene 36 columnas y usa coma. SISMEPRE estadístico tiene 42 columnas y usa coma. RENAMU tiene 1368 columnas y usa punto y coma. Categorías tiene dos columnas. Se declara UTF-8 y se exige la cabecera. Los archivos SIAF se comprobaron sin saltos de línea internos para permitir lectura paralela; las otras fuentes usan lectura multilínea.')
sub('Depuración de los derivados históricos')
p('La depuración retiró copias, derivados y capas antiguos después de comprobar los originales. La auditoría se reconstruyó con el manifiesto vigente de 29 fuentes. Depuracion.json registra lo retirado. Las relaciones, categorías y pendientes se regeneran en Silver.')
sub('Fuente ausente')
p('BD_Muestra_2022_0.xlsx no está en los archivos disponibles. Se registra esa limitación. No se crean columnas o indicadores supuestos a partir de un Excel inexistente.')

page();h('Silver y esquema estrella')
p('UBIGEO es una cadena de seis dígitos. SIAF lo construye con los códigos territoriales de la ejecutora; SISMEPRE y RENAMU lo proporcionan. La dimensión incluye las entidades territoriales observadas y RENAMU. SEC_EJEC se conserva como atributo de trazabilidad.')
table(['Tabla Silver','Granularidad o finalidad'],[
('dim_municipalidad','Una fila por UBIGEO; nombre, territorio, categoría y estado del cruce.'),
('dim_anio','Una fila por ejercicio y su corte SIAF.'),
('fact_siaf','Detalle municipal de ingresos y presupuesto; particionado por anio.'),
('fact_sismepre','Una fila por ejercicio, UBIGEO y concepto seleccionado; particionado por anio.'),
('sismepre_detalle y cortes_sismepre','Detalle y claves que sustentan la selección temporal.'),
('trazabilidad_categorias','Fila original, nombre normalizado, candidatos y resultado.'),
('candidatos_pendientes','Posibilidades de relación que todavía requieren revisión.'),
('municipalidades_sin_categoria','Una fila por entidad que finalmente no recibió categoría.')])
sub('Categorías regeneradas en Spark')
p('Se normalizan nombres y se comparan con los observados en las fuentes. Solo una identidad y una categoría por nombre pueden asignar una letra. Un nombre ambiguo se conserva como candidato, sin forzar una asignación. Una coincidencia específica unívoca puede resolver una entidad aunque otro nombre genérico sea ambiguo; los cambios respecto al proceso anterior se documentan.')
p(f"Resultado de la ejecución: {Q['municipalidadesSinCategoria']} entidades sin categoría y {Q['cambiosCategorias']} {'diferencia' if Q['cambiosCategorias']==1 else 'diferencias'} respecto a la dimensión previa. Consultar CambiosCategorias.json antes de interpretar un cambio en los filtros por categoría.")
sub('Relaciones y huérfanos')
p('dim_municipalidad 1 → N fact_siaf y fact_sismepre, por ubigeo. dim_anio 1 → N hechos, por anio. Los LEFT JOIN con broadcast conservan importes. Una consulta left_anti cuenta huérfanos. Categoría pendiente no significa FK inválida: puede existir UBIGEO correcto con categoría sin identificar.')

page();h('Gold y los seis dashboards')
p('Gold contiene tablas Parquet de consumo. Un directorio con varios part-*.parquet representa una sola tabla distribuida; no son copias repetidas del mismo archivo. Power Query combina esos archivos. Las tablas de hechos y dimensiones permanecen separadas.')
table(['Conjunto Gold','Filas'],[(k,f'{v:,}') for k,v in Q['tablasGold'].items()])
sub('Páginas e indicadores conservados')
table(['Página','Indicadores principales'],[
('Presupuesto y ejecución','PIA, PIM, recaudado y avance recaudado/PIM.'),
('Evolución mensual e interanual','Mensual, acumulado, variación comparable y participación del mes.'),
('Composición de ingresos','Ingreso por fuente y rubro, participación del rubro y de impuestos.'),
('Territorio y brechas','Ingreso municipal, avance, brecha PIM−recaudado y conteo con ingresos.'),
('Predial','Cobranza actual, anterior, total reportado y participación anterior.'),
('Saldos prediales','Ordinario, coactivo, total y participación coactiva.')])
p('El agregado ingreso_categoria_anio permite consultar importes por categoría y ejercicio sin eliminar las entidades pendientes. No sustituye los hechos detallados necesarios para los filtros mensuales y municipales.')

page();h('Calidad y evidencia de la migración')
p(f"Ejecución: {Q['run']}. Resultado de la construcción: {Q['estado']}. Pruebas independientes aprobadas: {P['pruebasAprobadas']}.")
table(['Prueba','Qué demuestra'],[
('Claves e importes SIAF','Meses válidos, UBIGEO correcto, identificadores y montos convertibles. Se bloquean duplicados detectados.'),
('PK y FK','Dimensión sin UBIGEO repetido, hechos sin municipios huérfanos y años válidos.'),
('Conciliación SIAF','54 comparaciones exactas: PIA, PIM y recaudado para cada uno de los 18 ejercicios.'),
('Conciliación SISMEPRE','Importes actuales, anteriores y saldos por ejercicio frente al proceso previo.'),
('Categorías','Las diferencias de asignación se presentan separadas de los totales monetarios.'),
('Persistencia y formato','Silver y Gold sin CSV; los hechos Silver conservan particiones por anio.')])
sub('Dónde está la evidencia')
p('calidad/spark contiene ResumenSpark.json, ControlesSpark.json, ComparacionMonetaria.json, CambiosCategorias.json y PruebasSpark.json. Los manifiestos y el catálogo están en la carpeta de la ejecución. medallion/ultima_ejecucion.json identifica las rutas vigentes.')
sub('Interpretación y límites')
p('Los ceros no se rellenan con importes supuestos y los ajustes negativos se conservan. Los saldos de balance están incluidos en SIAF: el total no equivale exclusivamente a nuevos impuestos cobrados a vecinos. Las fuentes prediales no representan automáticamente a todo el país. Una conciliación verifica la transformación, no certifica la exactitud del registro original del MEF.')
sub('Verificación en Power BI Desktop')
p('Tras cambiar las consultas a Parquet y las relaciones a UBIGEO, hay que reabrir el proyecto, actualizar datos y probar los seis dashboards y sus filtros. Esta validación nativa permanece separada de la evidencia Spark; no se declara realizada solo por generar los archivos del modelo.')
sub('Referencias oficiales')
p('Apache Spark 3.5.7: spark.apache.org/docs/3.5.7/sql-data-sources-csv.html y sql-data-sources-parquet.html. Microsoft: learn.microsoft.com/power-query/connectors/parquet y power-bi/developer/projects/projects-dataset.')

out=ROOT/'documentacion/Proyecto_municipal_PySpark.docx';D.save(out);print(out)
