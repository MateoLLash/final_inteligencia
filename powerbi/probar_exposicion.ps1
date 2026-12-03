param([string]$Server='localhost:57400')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$out=Join-Path $root 'calidad/powerbi_predial/exposicion'
New-Item -ItemType Directory -Force -Path $out | Out-Null
Add-Type -Path 'C:/Users/MATEO/.cache/codex-analysis/powerbi-sdk/microsoft.analysisservices.adomdclient.retail.amd64/19.84.1/lib/net45/Microsoft.AnalysisServices.AdomdClient.dll'
$cn=New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=$Server;Initial Catalog=Predial2022_Validacion_Codex")
$cn.Open()
function Query([string]$dax){
    $cmd=$cn.CreateCommand();$cmd.CommandText=$dax
    $r=$cmd.ExecuteReader();$rows=@()
    try{while($r.Read()){$row=[ordered]@{};for($i=0;$i -lt $r.FieldCount;$i++){$v=$r.GetValue($i);if($v -is [DBNull]){$v=$null};$row[$r.GetName($i)]=$v};$rows+=[pscustomobject]$row}}finally{$r.Close()}
    return $rows
}
$results=[ordered]@{}
try{
    foreach($year in @(2019,2020,2021,2022,2023,2026)){
        $groups=Query ('EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(DimGestionMunicipal[GrupoWeb],"n",[n indicador 06],"porcentaje",[I06 Cumplimiento según web]),TREATAS({'+$year+'},DimAno[Ano]))')
        $levels=Query ('EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(NivelCobro[Nivel],"n06",[Municipios por nivel 06],"n11",[Municipios por nivel 11]),TREATAS({'+$year+'},DimAno[Ano]))')
        $totals=Query ('EVALUATE CALCULATETABLE(ROW("n06",[n indicador 06],"n11",[n indicador 11],"saldo",[Saldo disponible tarjeta],"cobertura08",[Cobertura visible 08]),TREATAS({'+$year+'},DimAno[Ano]))')
        foreach($i in 1..6){
            $name=('Lectura página {0:00} SVG' -f $i)
            $value=Query ('EVALUATE CALCULATETABLE(ROW("SVG",['+$name+']),TREATAS({'+$year+'},DimAno[Ano]))')
            $uri=$value.'[SVG]';$svg=[Uri]::UnescapeDataString($uri.Substring($uri.IndexOf(',')+1))
            $xml=[xml]$svg
            if($xml.svg.g.text.Count -ne 3){throw 'El panel no tiene tres frases'}
            [IO.File]::WriteAllText((Join-Path $out ([string]$year+'_pagina_'+$i+'.svg')),$svg,[Text.UTF8Encoding]::new($false))
        }
        $results[$year.ToString()]=@{grupos=$groups;tramos=$levels;totales=$totals}
    }
}finally{$cn.Close()}
$results | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $out 'Consultas.json') -Encoding UTF8
'Paneles y consultas guardados.'
