@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0Configurar_proyecto.ps1"
if errorlevel 1 (
  echo No se ha abierto Power BI. Revisa el mensaje anterior.
  pause
  exit /b 1
)
start "" "%~dp0powerbi\Predial2022\Predial2022.pbip"
endlocal
