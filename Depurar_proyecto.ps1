<# Sin -Aplicar solo muestra el plan. El borrado debe ejecutarlo el usuario:
   la revisión automática bloqueó la eliminación desde la sesión del agente.
   Requiere Docker activo y no tener el proyecto abierto en Power BI/Word.
#>
param([switch]$Aplicar)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$raizProyecto=(Resolve-Path -LiteralPath '.').Path
$archivoPlan=Join-Path $raizProyecto 'calidad\spark\Depuracion.json'
$plan=Get-Content -LiteralPath $archivoPlan -Raw -Encoding UTF8 | ConvertFrom-Json
if ($plan.estado -eq 'ELIMINADO_Y_VERIFICADO') {Write-Output 'La depuracion ya fue completada.';return}
Write-Output "Plan: $($plan.archivos) archivos; $([math]::Round($plan.bytes/1GB,2)) GiB."
Write-Output 'Se conservan los 29 originales en Bronze, las salidas vigentes y el PBIP actual.'
if (!$Aplicar) {Write-Output 'Para aplicar desde tu PowerShell: .\Depurar_proyecto.ps1 -Aplicar';return}
if (Get-Process PBIDesktop,WINWORD -ErrorAction SilentlyContinue) {throw 'Cerrar Power BI y Word antes de depurar.'}
function Ruta-Segura([string]$relativa) {
    $destino=[IO.Path]::GetFullPath((Join-Path $raizProyecto $relativa))
    if (!$destino.StartsWith($raizProyecto+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) {throw 'Destino fuera del proyecto'}
    if (Test-Path -LiteralPath $destino) {
        $item=Get-Item -LiteralPath $destino -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {throw "Enlace no permitido: $destino"}
        if ($item.PSIsContainer) {
            $enlaces=@(Get-ChildItem -LiteralPath $destino -Recurse -Force | Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint})
            if ($enlaces.Count) {throw "Enlace dentro de $destino"}
        }
    }
    return $destino
}
function Docker-Seguro([string[]]$Argumentos) {
    $preferencia=$ErrorActionPreference
    try {$ErrorActionPreference='Continue'; & docker @Argumentos; $codigo=$LASTEXITCODE}
    finally {$ErrorActionPreference=$preferencia}
    if ($codigo -ne 0) {throw "Docker termino con codigo $codigo"}
}
foreach ($fuente in $plan.fuentesConservadas) {
    $original=Ruta-Segura $fuente.fuente
    $bronze=Ruta-Segura $fuente.conservado
    if (!(Test-Path -LiteralPath $bronze)) {throw "Falta original Bronze: $bronze"}
    $huella=(Get-FileHash -LiteralPath $bronze -Algorithm SHA256).Hash
    if ($huella -ne $fuente.sha256) {throw "Bronze modificado: $bronze"}
    if ((Test-Path -LiteralPath $original) -and (Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash -ne $huella) {throw "La entrada cambio; no borrar: $original"}
}
# No borrar nuevas modificaciones de los Parquet de la corrida publicada.
$corrida='2026-11-17_migracion_spark'
$vigente=Get-Content -LiteralPath 'medallion\ultima_ejecucion.json' -Raw -Encoding UTF8 | ConvertFrom-Json
if ($vigente.run -ne $corrida) {throw 'Cambio la corrida vigente; revisar el plan antes de borrar.'}
foreach ($capa in @('silver','gold')) {
    $copia=Ruta-Segura "medallion/ejecuciones/$corrida/$capa"
    $actual=Ruta-Segura "medallion/$capa"
    if (Test-Path -LiteralPath $copia) {
        $ficheros=@(Get-ChildItem -LiteralPath $copia -Recurse -File)
        $vigentes=@(Get-ChildItem -LiteralPath $actual -Recurse -File)
        if ($ficheros.Count -ne $vigentes.Count) {throw "Diferencia de archivos $capa"}
        foreach ($f in $ficheros) {
            $rel=$f.FullName.Substring($copia.Length+1)
            $otro=Join-Path $actual $rel
            if (!(Test-Path -LiteralPath $otro)) {throw "Falta $otro"}
            if ((Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $otro -Algorithm SHA256).Hash) {throw "Contenido diferente $rel"}
        }
    }
}
foreach ($entrada in $plan.eliminaciones) {[void](Ruta-Segura $entrada.ruta)}
foreach ($referencia in @('ControlAnualSIAF.csv','DimMunicipalidad.csv','FactPredialAnual.csv','FactSaldosPredial.csv')) {
    if (!(Test-Path -LiteralPath (Join-Path 'calidad/referencias' $referencia))) {throw "Falta control conservado: $referencia"}
}
# Primero regenerar auditoria con el manifiesto vigente, para que ningun dato
# activo dependa de los antecedentes que se retiraran.
Docker-Seguro -Argumentos @('compose','up','-d','--build')
Docker-Seguro -Argumentos @('compose','exec','-T','spark','/opt/spark/bin/spark-submit','--master','local[2]','--driver-memory','1536m','pipelines/spark/reconstruir_auditoria.py')
$plan.estado='BORRADO_EN_CURSO'
$plan | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $archivoPlan -Encoding UTF8
foreach ($entrada in $plan.eliminaciones) {
    $destino=Ruta-Segura $entrada.ruta
    if (Test-Path -LiteralPath $destino) {Remove-Item -LiteralPath $destino -Recurse -Force}
}
$plan.estado='ELIMINADO_PENDIENTE_VERIFICACION'
$plan | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $archivoPlan -Encoding UTF8
& '.\Ejecutar_pipeline.ps1' -SoloVerificar
if (!$?) {throw 'Revisar verificacion; fuentes originales conservadas en Bronze.'}
$plan.estado='ELIMINADO_Y_VERIFICADO'
$plan | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $archivoPlan -Encoding UTF8
Write-Output 'Depuracion terminada y Parquet verificado. Revisar calidad/spark/Depuracion.json.'
