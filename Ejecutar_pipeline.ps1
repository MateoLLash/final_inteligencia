<# Entrada principal vigente: PySpark dentro de Docker. Ver pipelines/spark/LEEME.md. #>
param([switch]$Ayuda,[switch]$SoloVerificar,[switch]$SinPublicar,[string]$Run,
      [ValidateSet('todo','dimension','sismepre','oro')][string]$Etapa='todo')
& (Join-Path $PSScriptRoot 'pipelines/spark/lanzar.ps1') @PSBoundParameters
