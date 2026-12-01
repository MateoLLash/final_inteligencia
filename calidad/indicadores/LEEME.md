# Validación para cerrar los indicadores

La definición vigente para la reorganización propuesta está en `documentacion/Indicadores_municipales_un_dashboard_SIAF.docx`. Son 24 indicadores principales con fuentes y reglas identificadas. Esto no declara implementadas las nuevas medidas ni páginas Power BI.

- `ValidacionGestion.json`: distribución de códigos, consistencia de personal, conflictos SISMEPRE y coberturas de cruce con Gold.
- `PerfilesGestionParaValidacion.csv`: una fila por UBIGEO RENAMU, con atributos verificados y cifras financieras para los cruces de validación. No es una nueva tabla Gold ni una fuente ya cargada en Power BI.
- `ValidacionGestion.log`: ejecución de la comprobación.
- Las imágenes del diccionario y del Word son material de revisión visual.

El diccionario oficial está en `documentacion/fuentes/Diccionario_RENAMU_2022_INEI.pdf`. Las páginas físicas 5 y 21 respaldan los campos seleccionados. La codificación afirmativa depende del campo: P16_5=5, P17_7=7 y P17_8=8. No utilizar universalmente 1=Sí.

RENAMU valida 1.874 entidades. El cruce RENAMU y predial SISMEPRE 2022 comprende 575 entidades y no requiere SIAF. La razón de predial por personal de marzo 2022 usa solo 505 entidades con denominador positivo. Esas diferencias de universo deben mantenerse visibles.

SISMEPRE aplicación 2022, periodo 1, formulario 1: una entidad (SEC_EJEC 300440) tiene valores contradictorios para personal y herramienta; se excluye de esas características sin eliminar su información financiera. Las filas repetidas con el mismo valor no se suman como respuestas independientes. Los IDs de preguntas cambian por aplicación y periodo.

Para repetir la validación desde la raíz, con Docker iniciado y memoria disponible:

```powershell
docker compose exec -T spark /opt/spark/bin/spark-submit --master "local[1]" --driver-memory 768m --conf spark.ui.enabled=false pipelines/spark/validar_indicadores_gestion.py
```

El programa lee originales y Parquet Gold. Sus salidas están en calidad/indicadores y el mapeo documental; no publica cambios en Bronze, Silver, Gold ni Power BI.
