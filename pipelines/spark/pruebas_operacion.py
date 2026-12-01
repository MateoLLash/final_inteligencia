"""Pruebas de conservación de originales y recuperación de publicaciones.

Solo utiliza archivos de prueba en /tmp; no modifica los datos municipales.
Ejecutar con: docker compose exec -T spark python3 pipelines/spark/pruebas_operacion.py
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import ingesta
import publicar


# %% 1. Crear datos de prueba
def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value), encoding="utf-8")


# %% 2. Probar conservacion y recuperacion sin datos reales
class Conservacion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def preparar_publicacion(self):
        root = self.root
        stage = root / "medallion/ejecuciones/prueba"
        for base, text in [(root / "medallion", "anterior"), (stage, "nuevo")]:
            for name in ["silver", "gold"]:
                (base / name).mkdir(parents=True)
                (base / name / "muestra").write_text(text)
        save(
            stage / "calidad/ResumenSpark.json",
            {"estado": "DATOS_VALIDADOS", "fallas": 0, "anos": [2021]},
        )
        return stage

    def test_publicacion_mueve_sin_duplicar_y_finaliza(self):
        stage = self.preparar_publicacion()
        with patch.object(publicar, "ROOT", self.root):
            publicar.publish("prueba")
            self.assertFalse((stage / "silver").exists())
            self.assertEqual(
                (self.root / "medallion/gold/muestra").read_text(), "nuevo"
            )
            self.assertEqual(
                (
                    self.root / "medallion/.rollback_publicacion/gold/muestra"
                ).read_text(),
                "anterior",
            )
            save(
                self.root / "calidad/spark/PruebasSpark.json",
                {"run": "prueba", "estado": "CORRECTO"},
            )
            publicar.publish("prueba", True)
            self.assertFalse((self.root / "medallion/.rollback_publicacion").exists())

    def test_no_retira_recuperacion_sin_pruebas_de_la_misma_corrida(self):
        self.preparar_publicacion()
        with patch.object(publicar, "ROOT", self.root):
            publicar.publish("prueba")
            save(
                self.root / "calidad/spark/PruebasSpark.json",
                {"run": "otra", "estado": "CORRECTO"},
            )
            with self.assertRaises(AssertionError):
                publicar.publish("prueba", True)
            self.assertTrue((self.root / "medallion/.rollback_publicacion").exists())

    def test_falla_de_movimiento_restaura_ambas_capas(self):
        stage = self.preparar_publicacion()
        real_move = publicar.shutil.move

        def fallar(src, dest):
            if Path(src) == stage / "gold":
                raise OSError("Falla simulada")
            return real_move(src, dest)

        with patch.object(publicar, "ROOT", self.root), patch.object(
            publicar.shutil, "move", side_effect=fallar
        ):
            with self.assertRaises(OSError):
                publicar.publish("prueba")
        for name in ["silver", "gold"]:
            self.assertEqual(
                (self.root / "medallion" / name / "muestra").read_text(), "anterior"
            )
            self.assertEqual((stage / name / "muestra").read_text(), "nuevo")

    def preparar_fuente(self):
        root = self.root
        logical = "SIAF/2021-Ingreso.csv"
        data = b"ANO_DOC,MES_DOC\n2021,1\n"
        import hashlib

        sha = hashlib.sha256(data).hexdigest()
        bronze = root / "medallion/bronze/SIAF" / sha[:16] / "2021-Ingreso.csv"
        bronze.parent.mkdir(parents=True)
        bronze.write_bytes(data)
        save(
            root / "pipelines/spark/fuentes.json",
            [
                {
                    "Fuente": logical,
                    "Bronze": str(bronze.relative_to(root)),
                    "SHA256": sha,
                    "Bytes": len(data),
                }
            ],
        )
        save(
            root / "pipelines/spark/config.json",
            {"anos_siaf": [2021], "versiones_siaf": {}},
        )
        return bronze, data

    def test_original_bronze_alterado_bloquea_ingesta(self):
        bronze, data = self.preparar_fuente()
        bronze.write_bytes(data + b"2021,2\n")
        with patch.object(ingesta, "ROOT", self.root):
            with self.assertRaises(AssertionError):
                ingesta.main("prueba")

    def test_entrega_nueva_conserva_original_anterior(self):
        bronze, data = self.preparar_fuente()
        incoming = self.root / "entradas/SIAF/2021-Ingreso.csv"
        incoming.parent.mkdir(parents=True)
        incoming.write_bytes(data + b"2021,2\n")
        with patch.object(ingesta, "ROOT", self.root):
            ingesta.main("prueba")
        registry = json.loads((self.root / "pipelines/spark/fuentes.json").read_text())
        self.assertEqual(bronze.read_bytes(), data)
        self.assertNotEqual(self.root / registry[0]["Bronze"], bronze)
        self.assertFalse(incoming.exists())

    def test_no_reanuda_ingesta_publicada(self):
        self.preparar_fuente()
        save(
            self.root / "medallion/ejecuciones/prueba/estado.json",
            {"estado": "PUBLICADO_LOCAL"},
        )
        with patch.object(ingesta, "ROOT", self.root):
            with self.assertRaises(ValueError):
                ingesta.main("prueba")


if __name__ == "__main__":
    unittest.main(verbosity=2)
