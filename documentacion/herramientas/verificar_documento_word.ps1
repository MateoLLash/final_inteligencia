param(
    [string]$Archivo = 'documentacion/indicadores/Documentacion_indicadores_dashboards.docx',
    [string]$CarpetaSalida = 'revision_word'
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = 'C:\Users\MATEO\Desktop\final_inteligencia'
$target = Join-Path $root $Archivo
$out = Join-Path $root $CarpetaSalida
[void][System.IO.Directory]::CreateDirectory($out)
$app = New-Object -ComObject Word.Application
$app.Visible = $false
$app.DisplayAlerts = 0
$doc = $null
try {
    $doc = $app.Documents.Open($target,$false,$true)
    $doc.Repaginate()
    $window = $doc.ActiveWindow
    $window.View.Type = 3
    $pages = $window.Panes.Item(1).Pages
    $count = $pages.Count
    Write-Output "Paginas: $count"
    for ($i=1; $i -le $count; $i++) {
        [byte[]]$bits = $pages.Item($i).EnhMetaFileBits
        $memory = New-Object System.IO.MemoryStream(,$bits)
        $emf = [System.Drawing.Image]::FromStream($memory)
        $bitmap = New-Object System.Drawing.Bitmap(1240,1754)
        $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
        $graphics.Clear([System.Drawing.Color]::White)
        $graphics.DrawImage($emf,0,0,1240,1754)
        $bitmap.Save((Join-Path $out "page-$i.png"),[System.Drawing.Imaging.ImageFormat]::Png)
        $graphics.Dispose(); $bitmap.Dispose(); $emf.Dispose(); $memory.Dispose()
        Write-Output "Pagina $i renderizada"
    }
    Write-Output "Texto: $($doc.Content.Text.Length) caracteres"
} finally {
    if ($null -ne $doc) { $doc.Close(0) }
    try { $app.Quit() } catch { Write-Output 'Las paginas se conservaron; Word ya no respondio al cierre.' }
}
