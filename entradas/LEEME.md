# Bandeja de nuevas entregas

Los originales vigentes están en `medallion/bronze` y sus rutas se registran en `pipelines/spark/fuentes.json`. No modificarlos allí.

Colocar nuevos CSV en `SIAF/`, `SISMEPRE/`, `RENAMU/` o `municipalidades/`, dentro de esta carpeta. La ingesta comprueba el contenido, guarda una versión Bronze, registra su huella y solo entonces retira la copia de esta bandeja. No colocar aquí tablas Silver/Gold ni exportaciones de categorías pendientes.

Un cambio de esquema o un año adicional requiere revisar también `pipelines/spark/config.json`, los esquemas y los controles; no se incorpora silenciosamente por copiar el archivo.
