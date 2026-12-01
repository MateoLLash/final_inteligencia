"""Publicación sin copias permanentes; recuperación temporal hasta verificar."""

import argparse
import json
import shutil
from ingesta import ROOT, json_save


# %% 1. Publicar o finalizar la recuperacion temporal
def publish(run, finalizar=False):
    """Mueve las capas validadas y exige pruebas de la misma corrida para finalizar."""
    stage = ROOT / "medallion/ejecuciones" / run
    rollback = ROOT / "medallion/.rollback_publicacion"
    # Finalizar solo despues de verificar la misma corrida publicada.
    if finalizar:
        result = json.loads((ROOT / "calidad/spark/PruebasSpark.json").read_text())
        current = json.loads((ROOT / "medallion/ultima_ejecucion.json").read_text())
        assert (
            result["run"] == run == current["run"] and result["estado"] == "CORRECTO"
        ), "Falta verificar esta publicación"
        if rollback.exists():
            assert (
                json.loads((rollback / "transaccion.json").read_text())["run"] == run
            ), "Respaldo de otra publicación"
            shutil.rmtree(rollback)
        print("Publicación verificada; recuperación temporal retirada.")
        return
    summary = json.loads((stage / "calidad/ResumenSpark.json").read_text())
    assert not (
        stage / "ERROR_SPARK.json"
    ).exists(), "La corrida conserva un error no resuelto"
    state = stage / "estado.json"
    assert (
        not state.exists()
        or json.loads(state.read_text()).get("estado") != "PUBLICADO_LOCAL"
    ), "Esta corrida ya fue publicada"
    assert (
        summary["estado"] == "DATOS_VALIDADOS" and summary["fallas"] == 0
    ), "No publicar resultados fallidos"
    assert all(
        (stage / n).is_dir() for n in ["silver", "gold"]
    ), "Faltan resultados por publicar"
    assert (
        not rollback.exists()
    ), "Hay una publicación pendiente de verificar; conservar su recuperación"
    rollback.mkdir()
    json_save(rollback / "transaccion.json", {"run": run})
    # Mantener recuperacion temporal si se interrumpe el movimiento de capas.
    moved = []
    previous = []
    try:
        for name in ["silver", "gold"]:
            dest = ROOT / "medallion" / name
            if dest.exists():
                shutil.move(str(dest), str(rollback / name))
                previous.append(name)
            shutil.move(str(stage / name), str(dest))
            moved.append(name)
    except Exception:
        for name in reversed(moved):
            shutil.move(str(ROOT / "medallion" / name), str(stage / name))
        for name in previous:
            shutil.move(str(rollback / name), str(ROOT / "medallion" / name))
        shutil.rmtree(rollback)
        raise
    json_save(
        ROOT / "medallion/ultima_ejecucion.json",
        {
            "run": run,
            "motor": "PySpark",
            "estado": "PUBLICADO_LOCAL",
            "directorio": str(stage.relative_to(ROOT)),
            "silver": "medallion/silver",
            "gold": "medallion/gold",
            "formato": "Parquet",
            "pkMunicipal": "ubigeo",
            "anos": summary["anos"],
        },
    )
    quality = ROOT / "calidad/spark"
    quality.mkdir(parents=True, exist_ok=True)
    for file in (stage / "calidad").glob("*.json"):
        shutil.copy2(file, quality / file.name)
    json_save(
        stage / "estado.json",
        {"estado": "PUBLICADO_LOCAL", "run": run, "formato": "Parquet"},
    )
    if summary.get("extensionPredial") == "VALIDADA_2022":
        from predial import SILVER, GOLD

        json_save(
            ROOT / "medallion/ultima_extension_predial.json",
            {
                "run": run,
                "estado": "PUBLICADO_LOCAL",
                "tipo": "EXTENSION_PREDIAL_2022",
                "silver": SILVER,
                "gold": GOLD,
            },
        )
    if summary.get('extensionMultianual') == 'VALIDADA':
        from predial_multianual import SILVER as SILVER_MULTI, GOLD as GOLD_MULTI
        info=json.loads((stage/'ResumenMultianual.json').read_text())
        json_save(ROOT/'medallion/ultima_extension_multianual.json',{
            'run':run,'estado':'PUBLICADO_LOCAL','tipo':'EXTENSION_MULTIANUAL',
            'silver':SILVER_MULTI,'gold':GOLD_MULTI,'anos_financieros':info['anos_financieros'],'anos_gestion':info['anos_gestion']})
    print("Silver y Gold publicados. Verificar antes de finalizar.", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--finalizar", action="store_true")
    a = p.parse_args()
    publish(a.run, a.finalizar)
