"""Orquestador Spark. Uso: spark-submit ejecutar.py --run identificador.

--etapa plata/ dimension/ sismepre/ oro permite continuar sin repetir años ya
validados. Las salidas se mantienen por ejecución; no toca el informe activo.
"""

import argparse
import json
import shutil
from datetime import datetime, timezone
from comun import ROOT, Context, session
import plata
import oro
import predial


# %% 1. Seleccionar la etapa y coordinar transformaciones
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", required=True)
    p.add_argument(
        "--etapa",
        choices=["todo", "plata", "dimension", "sismepre", "oro", "auditoria"],
        default="todo",
    )
    args = p.parse_args()
    s = session()
    c = Context(s, args.run)
    checks = c.stage / "calidad/ControlesSpark.json"
    if checks.exists():
        c.checks = json.loads(checks.read_text())
    try:
        if args.etapa in ["todo", "plata"]:
            plata.main(c)
        if args.etapa == "dimension":
            plata.dimension(c)
            plata.sismepre(c)
        if args.etapa == "sismepre":
            plata.sismepre(c)
        if args.etapa == "auditoria":
            plata.auditoria(c)
        if args.etapa not in ["plata", "auditoria"]:
            oro.main(c)
        if args.etapa != "auditoria":
            # La extensión forma parte de las reconstrucciones futuras.
            # Mantiene intactos los hechos históricos y publica tablas adicionales.
            predial.silver(c)
            if args.etapa != "plata":
                from validar_propuesta_predial import main as perfilar_originales

                perfilar_originales()
                predial.gold(c)
                predial.verify(c)
                if (ROOT / 'calidad/renamu_multianual/Descargas.json').exists():
                    from preparar_multianual import preparar, perfilar_sismepre
                    import predial_multianual
                    stage_multi, sources_multi, catalog_multi = preparar(args.run)
                    c.catalog = catalog_multi
                    cuts_multi = perfilar_sismepre(stage_multi, catalog_multi)
                    predial_multianual.construir(c, sources_multi, cuts_multi)
                summary_path = c.stage / "calidad/ResumenSpark.json"
                summary = json.loads(summary_path.read_text())
                summary["extensionPredial"] = "VALIDADA_2022"
                if (c.stage / 'ResumenMultianual.json').exists():
                    summary['extensionMultianual'] = 'VALIDADA'
                    summary['tablasGold'].update({name:c.load(name,'gold').count() for name in predial_multianual.GOLD})
                summary["tablasGold"].update(
                    {name: c.load(name, "gold").count() for name in predial.GOLD}
                )
                summary["pruebas"] = len(c.checks)
                summary["fallas"] = sum(x["resultado"] == "FALLA" for x in c.checks)
                summary_path.write_text(
                    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
                )
        c.save_checks()
        previous = c.stage / "ERROR_SPARK.json"
        if previous.exists():
            history = c.stage / "intentos_previos"
            history.mkdir(exist_ok=True)
            shutil.move(
                str(previous),
                str(
                    history
                    / (
                        "ERROR_SPARK_superado_"
                        + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                        + ".json"
                    )
                ),
            )
    except Exception as exc:
        (c.stage / "ERROR_SPARK.json").write_text(
            json.dumps(
                {"error": str(exc), "etapa": args.etapa}, ensure_ascii=False, indent=2
            ),
            encoding="utf-8",
        )
        raise
    finally:
        s.stop()


if __name__ == "__main__":
    main()
