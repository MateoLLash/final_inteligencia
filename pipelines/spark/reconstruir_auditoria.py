"""Mantenimiento para la depuración manual: auditoría del manifiesto vigente.

No recalcula importes ni toca Bronze. Publica la auditoría solo después de
comprobar sus 29 rutas originales. Es llamado por Depurar_proyecto.ps1.
"""

import json
import shutil
from comun import session, Context, ROOT
from conceptos import role
from pyspark.sql import functions as F, types as T
import plata


# %% 1. Reconstruir auditoria durante mantenimiento
def main():
    latest = json.loads((ROOT / "medallion/ultima_ejecucion.json").read_text())
    run = latest["run"]
    stage = ROOT / "medallion/ejecuciones/_depuracion_auditoria"
    assert (
        not stage.exists()
    ), "Hay un mantenimiento pendiente: revisar antes de continuar"
    stage.mkdir()
    shutil.copy2(
        ROOT / "medallion/ejecuciones" / run / "catalogo_esquemas.json",
        stage / "catalogo_esquemas.json",
    )
    s = session()
    c = Context(s, stage.name)
    try:
        plata.auditoria(c, ROOT / "medallion/bronze/manifiestos" / (run + ".json"))
        rows = s.read.parquet(str(c.silver / "auditoria")).collect()
        registry = json.loads((ROOT / "pipelines/spark/fuentes.json").read_text())
        assert len(rows) == len(registry) == 29
        assert all(
            (ROOT / r["ruta_actual"]).exists() and r["tipo"] == "ORIGINAL" for r in rows
        )
        assert {r["ruta_actual"] for r in rows} == {r["Bronze"] for r in registry}
        titles = [
            "Recaudación del impuesto predial",
            "Saldos del impuesto predial",
            "Emisión inicial predial",
            "Otro",
        ]
        roles = [
            r[0]
            for r in s.createDataFrame([(x,) for x in titles], ["titulo"])
            .select(F.udf(role, T.StringType())("titulo"))
            .collect()
        ]
        assert roles == ["RECAUDACION", "SALDOS", "EMISION", "OTRO"], roles
        active = ROOT / "medallion/silver/auditoria"
        backup = stage / "auditoria_anterior"
        shutil.move(str(active), str(backup))
        try:
            shutil.move(str(c.silver / "auditoria"), str(active))
        except Exception:
            shutil.move(str(backup), str(active))
            raise
    finally:
        s.stop()
    shutil.rmtree(stage)
    print("Auditoría vigente: 29 originales; función worker comprobada.")


if __name__ == "__main__":
    main()
