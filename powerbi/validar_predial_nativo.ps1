param([string]$Server='localhost:56396',[switch]$SoloIndicadores)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$out=Join-Path $root 'calidad/powerbi_predial'
$sdk='C:/Users/MATEO/.cache/codex-analysis/powerbi-sdk/microsoft.analysisservices.retail.amd64/19.84.1/lib/net45'
Add-Type -Path "$sdk/Microsoft.AnalysisServices.Core.dll"
Add-Type -Path "$sdk/Microsoft.AnalysisServices.Tabular.dll"
Add-Type -Path "$sdk/Microsoft.AnalysisServices.Tabular.Json.dll"
$srv=New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("Data Source=$Server")
$id='Predial2022_Validacion_Codex'
if($srv.Databases.FindByName($id)){throw 'Ya existe la base de validación; revisar antes de crear otra.'}
$db=[Microsoft.AnalysisServices.Tabular.JsonSerializer]::DeserializeDatabase((Get-Content (Join-Path $root 'powerbi/Predial2022/Predial2022.SemanticModel/model.bim') -Raw -Encoding UTF8))
$db.ID=$id
$db.Name=$id
if($SoloIndicadores){
    $core=@('DimGestionMunicipal','FactPredialIntegrado','DimAno','DimMunicipalidad')
    $remove=@($db.Model.Tables | Where-Object {(-not $_.IsHidden) -and $_.Name -notin $core})
    $names=@($remove | ForEach-Object {$_.Name})
    foreach($rel in @($db.Model.Relationships)){
        if($rel.FromTable.Name -in $names -or $rel.ToTable.Name -in $names){$db.Model.Relationships.Remove($rel)}
    }
    foreach($table in $remove){$db.Model.Tables.Remove($table)}
}
$plan=[ordered]@{target=$Server;newDatabase=$id;originalDatabases=@($srv.Databases | ForEach-Object {$_.ID});operation='Crear exclusivamente base temporal de validación';rollback='Eliminar exclusivamente Predial2022_Validacion_Codex; ningún objeto de otras bases se modifica.'}
$plan['alcance']=if($SoloIndicadores){'Solo tablas de indicadores, dimensiones y auxiliares; hechos historicos sin cambios no reprocesados.'}else{'Modelo completo'}
$plan | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $out 'PlanMotorNativo.json') -Encoding UTF8
try {
    $srv.Databases.Add($db)
    $db.Update([Microsoft.AnalysisServices.UpdateOptions]::ExpandFull)
    'Modelo temporal creado.'
    $db.Model.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
    $db.Model.SaveChanges()
    'Modelo procesado con consultas Parquet.'
    @{estado='MODELO_NATIVO_PROCESADO';server=$Server;database=$id} | ConvertTo-Json | Set-Content (Join-Path $out 'MotorNativo.json') -Encoding UTF8
} catch {
    @{estado='REVISION_NATIVA_INCOMPLETA';error=$_.Exception.ToString();server=$Server;database=$id} | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $out 'MotorNativo.json') -Encoding UTF8
    throw
} finally {$srv.Disconnect()}
