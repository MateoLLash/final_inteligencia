<# Configura las rutas de Gold para esta computadora. No cambia los Parquet. #>
param(
    [string]$RaizProyecto = $PSScriptRoot,
    [switch]$Comprobar
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $RaizProyecto).Path
$gold = Join-Path $root 'medallion/gold'
if (-not (Test-Path -LiteralPath $gold -PathType Container)) {
    throw 'No se encuentra medallion/gold. Extrae el proyecto completo antes de configurarlo.'
}
$goldTables = @(Get-ChildItem -LiteralPath $gold -Directory)
foreach ($table in $goldTables) {
    if (-not (Get-ChildItem -LiteralPath $table.FullName -Filter '*.parquet' -Recurse -File | Select-Object -First 1)) {
        throw "La tabla Gold $($table.Name) no contiene Parquet. Comprueba la descarga."
    }
}
$models = @(Get-ChildItem -LiteralPath (Join-Path $root 'powerbi') -Filter model.bim -Recurse -File)
if (-not $models.Count) { throw 'Faltan los modelos de Power BI.' }
if (-not $Comprobar -and (Get-Process PBIDesktop -ErrorAction SilentlyContinue)) {
    throw 'Cierra Power BI Desktop y ejecuta otra vez Configurar_proyecto.ps1. Esto evita sobrescribir una sesión abierta.'
}
foreach ($file in $models) {
    $model = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    $parameters = @($model.model.expressions | Where-Object name -eq 'FolderGold')
    if ($parameters.Count -ne 1) { throw "Se esperaba un parámetro FolderGold en $($file.FullName)." }
    if (-not $Comprobar) {
        $parameters[0].expression = '"' + $gold.Replace('"','""') + '" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
        $json = $model | ConvertTo-Json -Depth 100
        [IO.File]::WriteAllText($file.FullName, $json + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
    }
    Write-Host ('Modelo: ' + $file.Directory.Parent.Name)
}
Write-Host ('Tablas Gold disponibles: ' + $goldTables.Count)
Write-Host ('Ruta Gold: ' + $gold)
if ($Comprobar) {
    Write-Host 'Comprobación correcta. No se modificó ningún archivo.'
} else {
    Write-Host 'Configuración terminada. Abre powerbi/Predial2022/Predial2022.pbip y pulsa Actualizar.'
}
