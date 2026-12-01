param([string]$Server='localhost:56396',[string]$Database='Predial2022_Validacion_Codex',[switch]$SoloIndicadores)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$out=Join-Path $root 'calidad/powerbi_predial'
$dll='C:/Users/MATEO/.cache/codex-analysis/powerbi-sdk/microsoft.analysisservices.adomdclient.retail.amd64/19.84.1/lib/net45/Microsoft.AnalysisServices.AdomdClient.dll'
Add-Type -Path $dll
$cn=New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=$Server;Initial Catalog=$Database")
$cn.Open()
function Invoke-Dax([string]$query) {
    $cmd=$cn.CreateCommand();$cmd.CommandText=$query;$cmd.CommandTimeout=120
    $reader=$cmd.ExecuteReader();$rows=New-Object System.Collections.Generic.List[object]
    try {
        while($reader.Read()) {
            $row=[ordered]@{}
            for($i=0;$i -lt $reader.FieldCount;$i++) {$value=$reader.GetValue($i);if($value -is [DBNull]){$value=$null};$row[$reader.GetName($i)]=$value}
            $rows.Add([pscustomobject]$row)
        }
    } finally {$reader.Close()}
    return @($rows.ToArray())
}
try {
    $bim=Get-Content (Join-Path $root 'powerbi/Predial2022/Predial2022.SemanticModel/model.bim') -Raw -Encoding UTF8 | ConvertFrom-Json
    $measures=@(($bim.model.tables | Where-Object name -eq FactPredialIntegrado).measures)
    $results=[ordered]@{};$errors=@()
    foreach($m in $measures) {
        try {$row=Invoke-Dax ('EVALUATE ROW("Valor", ['+$m.name+'])');$results[$m.name]=$row[0].'[Valor]'}
        catch {$errors+=@{medida=$m.name;error=$_.Exception.Message}}
    }
    $scopes=[ordered]@{}
    foreach($level in @('Todos','Baja','Media','Alta')) {
        $q='EVALUATE CALCULATETABLE(ROW("n10",[n indicador 10],"n11",[n indicador 11],"n12",[n indicador 12],"I10",[I10 Brecha por área],"I11",[I11 Brecha Carga],"I12",[I12 Brecha conectividad]), TREATAS({"'+$level+'"},TramoRecaudacion[Nivel]))'
        try {$scopes[$level]=Invoke-Dax $q} catch {$errors+=@{contexto=$level;error=$_.Exception.Message}}
    }
    $coverage=Invoke-Dax 'EVALUATE CALCULATETABLE(ROW("Universo",[Universo municipal],"Elegibles",[n básico sin filtro de capacidad],"Cobertura",[I14 Cobertura utilizable]), TREATAS({"Con pago web"},DimGestionMunicipal[GrupoWeb]))'
    $groups=Invoke-Dax 'EVALUATE SUMMARIZECOLUMNS(DimGestionMunicipal[GrupoWeb],"n",[n indicador 06],"cumplen",[n cumple referencias],"I06",[I06 Cumplimiento según web])'
    $priorizar=Invoke-Dax 'EVALUATE FILTER(SUMMARIZECOLUMNS(DimGestionMunicipal[UBIGEO],"Priorizar",[Priorizar municipio]),[Priorizar]=1)'
    $i13=Invoke-Dax 'EVALUATE SUMMARIZECOLUMNS(DimGestionMunicipal[Categoria],"Brecha",[I13 Brecha sistema por tramo])'
    $tableCounts=[ordered]@{}
    foreach($t in $bim.model.tables | Where-Object { (-not $_.isHidden) -and ((-not $SoloIndicadores) -or $_.name -in @('DimGestionMunicipal','FactPredialIntegrado','DimAno','DimMunicipalidad')) }) {
        $q="EVALUATE ROW(""Filas"", COUNTROWS('"+$t.name+"'))"
        $tableCounts[$t.name]=Invoke-Dax $q
    }
    $all=[ordered]@{estado=if($errors.Count -eq 0){'CORRECTO_NATIVO'}else{'CON_ERRORES'};medidas=$results;errores=$errors;tramos=$scopes;coberturaConFiltroWeb=$coverage;gruposWeb=$groups;priorizar=$priorizar;brechasSistema=$i13;filasGold=$tableCounts}
    $all | ConvertTo-Json -Depth 15 | Set-Content (Join-Path $out 'ResultadosDAX.json') -Encoding UTF8
    [pscustomobject]@{estado=$all.estado;medidas=$measures.Count;errores=$errors.Count;municipiosPriorizar=@($priorizar).Count} | ConvertTo-Json
    if($errors.Count){$errors | ConvertTo-Json -Depth 5;throw 'Existen medidas con error'}
} finally {$cn.Close()}
