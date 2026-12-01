param([string]$Server='localhost:64667',[string]$Database='Predial2022_Validacion_Codex',[int]$Year=2022)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$out=Join-Path $root 'calidad/powerbi_predial/figuras_capacidad'
New-Item -ItemType Directory -Path $out -Force | Out-Null
Add-Type -Path 'C:/Users/MATEO/.cache/codex-analysis/powerbi-sdk/microsoft.analysisservices.adomdclient.retail.amd64/19.84.1/lib/net45/Microsoft.AnalysisServices.AdomdClient.dll'
$cn=New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=$Server;Initial Catalog=$Database")
$cn.Open()
if($Year -ne 2022){$out=Join-Path $root ('calidad/powerbi_predial/figuras_capacidad/'+$Year);New-Item -ItemType Directory -Path $out -Force | Out-Null}
$scenarios=@{
    Nacional=''
    Lima=', TREATAS({"LIMA"}, DimGestionMunicipal[Departamento]), TREATAS({"LIMA"}, DimGestionMunicipal[Provincia])'
    UnMunicipio=', TOPN(1, ALL(DimGestionMunicipal), DimGestionMunicipal[UBIGEO], ASC)'
}
$names=@('Carga comparada SVG','Conectividad comparada SVG','Peso personal comparado SVG')
$checks=@()
try {
    foreach($scenario in $scenarios.Keys) {
        foreach($name in $names) {
            $cmd=$cn.CreateCommand()
            $cmd.CommandText='EVALUATE CALCULATETABLE(ROW("SVG", ['+$name+'])'+', TREATAS({'+$Year+'}, DimAno[Ano])'+$scenarios[$scenario]+')'
            $reader=$cmd.ExecuteReader()
            try {
                if(-not $reader.Read()){throw 'No se obtuvo figura'}
                $uri=$reader.GetString(0)
            } finally {$reader.Close()}
            if(-not $uri.StartsWith('data:image/svg+xml;utf8,')){throw 'URI no válida'}
            $svg=[Uri]::UnescapeDataString($uri.Substring($uri.IndexOf(',')+1))
            $xml=[xml]$svg
            if($xml.DocumentElement.LocalName -ne 'svg'){throw 'XML sin raíz SVG'}
            if($svg -notmatch 'rgb\('){throw 'Falta codificación de color rgb'}
            if($scenario -eq 'UnMunicipio' -and $svg -notmatch 'Sin comparación suficiente'){throw 'Debe avisar de la muestra insuficiente'}
            $file=$scenario+'_'+$name.Replace(' ','_')+'.svg'
            [IO.File]::WriteAllText((Join-Path $out $file),$svg,[Text.UTF8Encoding]::new($false))
            $checks+=@{escenario=$scenario;figura=$name;xml='CORRECTO';archivo=$file}
        }
    }
} finally {$cn.Close()}
@{estado='CORRECTO';pruebas=$checks} | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $out 'PruebasFiguras.json') -Encoding UTF8
@{estado='CORRECTO';figuras=$checks.Count} | ConvertTo-Json
