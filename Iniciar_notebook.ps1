<# Inicia Jupyter en el mismo entorno Docker del pipeline y muestra el enlace. #>
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    $preferencia=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        & docker compose up -d --build
        $codigo=$LASTEXITCODE
    } finally {$ErrorActionPreference=$preferencia}
    if ($codigo -ne 0) {throw 'No se pudo iniciar Docker/Jupyter. Abrir Docker Desktop.'}
    Write-Output ''
    Write-Output 'Abre este enlace en tu navegador:'
    Write-Output 'http://localhost:8000/lab/tree/notebooks/01_Recorrido_medallion.ipynb?token=municipalidades'
    Write-Output 'Si solicita token: municipalidades'
    Write-Output 'Ejecuta de arriba hacia abajo con Shift+Enter o Run > Run All Cells.'
    Write-Output 'Deten el kernel antes de ejecutar el pipeline completo, para liberar memoria.'
} finally {Pop-Location}
