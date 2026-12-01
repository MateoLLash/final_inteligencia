<# Lanzador vigente. Los procesos Python se ejecutan dentro de Docker.
   -Ayuda no procesa datos. -SoloVerificar lee Parquet publicado.
   -Run identificador -Etapa dimension|sismepre|oro continúa una ejecución.
   -SinPublicar deja resultados por ejecución para revisión.
#>
param(
    [switch]$Ayuda,[switch]$SoloVerificar,[switch]$SinPublicar,
    [string]$Run,
    [ValidateSet('todo','dimension','sismepre','oro')][string]$Etapa='todo'
)
$ErrorActionPreference='Stop'
function Invoke-DockerProyecto {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Argumentos)
    # Spark escribe mensajes INFO en stderr aunque termine correctamente.
    # Se comprueba el código nativo, no se confunde ese texto con una falla.
    $preferenciaAnterior=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        & docker @Argumentos
        $codigoDocker=$LASTEXITCODE
    } finally {$ErrorActionPreference=$preferenciaAnterior}
    if ($codigoDocker -ne 0) {throw "Docker terminó con código $codigoDocker."}
}
$raizProyecto=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
if ($Ayuda) {
    Write-Output '.\Ejecutar_pipeline.ps1 [-SoloVerificar] [-Run identificador -Etapa dimension|sismepre|oro] [-SinPublicar]'
    Write-Output 'Motor vigente: PySpark dentro de Docker. Salidas: medallion/silver y gold, exclusivamente Parquet.'
    Write-Output 'Guía: pipelines/spark/LEEME.md. No requiere usar .venv para ejecutar Spark.'
    return
}
if (!(Get-Command docker -ErrorAction SilentlyContinue)) {throw 'Instalar Docker Desktop y abrir su motor Linux.'}
Push-Location $raizProyecto
try {
    Invoke-DockerProyecto -Argumentos @('info','--format','{{.ServerVersion}}')
    if ($LASTEXITCODE -ne 0) {throw 'El motor Docker no está disponible. Abrir Docker Desktop.'}
    Invoke-DockerProyecto -Argumentos @('compose','up','-d','--build')
    if ($LASTEXITCODE -ne 0) {throw 'No se pudo iniciar el contenedor Spark.'}
    if ($SoloVerificar) {
        Invoke-DockerProyecto -Argumentos @('compose','exec','-T','spark','/opt/spark/bin/spark-submit','--master','local[2]','--driver-memory','1536m','--conf','spark.ui.showConsoleProgress=false','pipelines/spark/verificar.py')
        if ($LASTEXITCODE -ne 0) {throw 'Falló la verificación independiente de Parquet.'}
        return
    }
    if (!$Run) {
        if ($Etapa -ne 'todo') {throw 'Una continuación requiere -Run de una ejecución existente.'}
        $Run=(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH-mm-ssZ')+'_spark'
    }
    if ($Run -notmatch '^[a-zA-Z0-9_-]+$') {throw 'El identificador solo admite letras, números, guiones y guiones bajos.'}
    if ($Etapa -eq 'todo') {
        Invoke-DockerProyecto -Argumentos @('compose','exec','-T','spark','python3','pipelines/spark/ingesta.py','--run',$Run)
        if ($LASTEXITCODE -ne 0) {throw 'Falló la ingesta Bronze.'}
    }
    Invoke-DockerProyecto -Argumentos @('compose','exec','-T','spark','/opt/spark/bin/spark-submit','--master','local[2]','--driver-memory','1536m','--conf','spark.ui.showConsoleProgress=false','pipelines/spark/ejecutar.py','--run',$Run,'--etapa',$Etapa)
    if ($LASTEXITCODE -ne 0) {throw "Falló Spark. Revisar medallion/ejecuciones/$Run/ERROR_SPARK.json."}
    if ($SinPublicar) {Write-Output "Resultados validados en medallion/ejecuciones/$Run; no publicados.";return}
    Invoke-DockerProyecto -Argumentos @('compose','exec','-T','spark','python3','pipelines/spark/publicar.py','--run',$Run)
    if ($LASTEXITCODE -ne 0) {throw 'Falló la publicación local.'}
    Invoke-DockerProyecto -Argumentos @('compose','exec','-T','spark','/opt/spark/bin/spark-submit','--master','local[2]','--driver-memory','1536m','--conf','spark.ui.showConsoleProgress=false','pipelines/spark/verificar.py')
    if ($LASTEXITCODE -ne 0) {throw 'Fallaron las pruebas independientes; no actualizar Power BI.'}
    Invoke-DockerProyecto -Argumentos @('compose','exec','-T','spark','python3','pipelines/spark/publicar.py','--run',$Run,'--finalizar')
    Write-Output 'Pipeline Spark completado. Consultar calidad/spark. Actualizar Power BI para consumir los Parquet.'
} finally {Pop-Location}
