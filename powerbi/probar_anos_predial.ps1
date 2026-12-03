param([string]$Server='localhost:51930',[string]$Database='Predial2022_Validacion_Codex')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Add-Type -Path 'C:/Users/MATEO/.cache/codex-analysis/powerbi-sdk/microsoft.analysisservices.adomdclient.retail.amd64/19.84.1/lib/net45/Microsoft.AnalysisServices.AdomdClient.dll'
$cn=New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=$Server;Initial Catalog=$Database")
$cn.Open()
function Query([string]$dax) {
    $cmd=$cn.CreateCommand();$cmd.CommandText=$dax;$cmd.CommandTimeout=120
    $reader=$cmd.ExecuteReader();$rows=@()
    try { while($reader.Read()) {
        $r=[ordered]@{}
        for($i=0;$i -lt $reader.FieldCount;$i++) {$v=$reader.GetValue($i);if($v -is [DBNull]){$v=$null};$r[$reader.GetName($i)]=$v}
        $rows+=[pscustomobject]$r
    }} finally {$reader.Close()}
    return $rows
}
$out=[ordered]@{}
try {
    foreach($year in 2017..2026) {
        $expr='"Ano",[Año seleccionado],"Universo",[Universo municipal],"I14",[I14 Cobertura utilizable],"I01",[I01 Brecha ejecución y cobro],"I02",[I02 PIM sobre emisión],"I03",[I03 Recaudado por afecto],"I04",[I04 PIM por afecto],"Nota",[Nota de periodo]'
        foreach($i in 1..16) {$label=('{0:00}' -f $i);$expr+=',"n'+$label+'",[n indicador '+$label+']'}
        $metrics=Query ('EVALUATE CALCULATETABLE(ROW('+$expr+'),TREATAS({'+$year+'},DimAno[Ano]))')
        $scopes=[ordered]@{}
        if($year -ge 2019) {
            foreach($level in @('Todos','Baja','Media','Alta')) {
                $q='EVALUATE CALCULATETABLE(ROW("n10",[n indicador 10],"n11",[n indicador 11],"n12",[n indicador 12],"I10",[I10 Brecha por área],"I11",[I11 Brecha Carga],"I12",[I12 Brecha conectividad]),TREATAS({'+$year+'},DimAno[Ano]),TREATAS({"'+$level+'"},TramoRecaudacion[Nivel]))'
                $scopes[$level]=Query $q
            }
        }
        $priorities=Query ('EVALUATE CALCULATETABLE(FILTER(SUMMARIZECOLUMNS(DimGestionMunicipal[UBIGEO],"Priorizar",[Priorizar municipio]),[Priorizar]=1),TREATAS({'+$year+'},DimAno[Ano]))')
        $coverage=Query ('EVALUATE CALCULATETABLE(ROW("Universo",[Universo municipal],"I14",[I14 Cobertura utilizable]),TREATAS({'+$year+'},DimAno[Ano]),TREATAS({"Con pago web"},DimGestionMunicipal[GrupoWeb]))')
        $out[$year.ToString()]=@{metricas=$metrics;tramos=$scopes;priorizar=$priorities;coberturaConWeb=$coverage}
    }
} finally {$cn.Close()}
$out | ConvertTo-Json -Depth 15 | Set-Content (Join-Path $root 'calidad/renamu_multianual/DAX_por_ano.json') -Encoding UTF8
Write-Output 'Diez ejercicios consultados correctamente en el motor nativo.'
