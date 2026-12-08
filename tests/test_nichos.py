"""Configuración por canal (nichos/): GTA sigue igual y cada canal tiene su ficha (Megaprompt 3.0, fase F0)."""
import os
import unittest
from unittest import mock

from radar import config


class TestNichos(unittest.TestCase):
    def setUp(self):
        config.cfg.cache_clear()

    def tearDown(self):
        config.cfg.cache_clear()

    def test_gta_por_defecto(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PC_NICHO", None)
            c = config.cfg()
        self.assertEqual(c["nicho"], "gta")
        # Lo que antes estaba en config.yaml sigue llegando igual
        self.assertEqual(c["canal"]["nombre"], "PUNTO DE CONTROL")
        self.assertIn("GTA 6", c["radar"]["palabras_clave"])
        self.assertEqual(c["fabrica"]["carpeta_base"], "~/Movies/Punto de Control")
        self.assertEqual(c["ia"]["modo"], "suscripcion")      # lo común sigue en config.yaml
        self.assertTrue(c["streams"]["activo"])

    def test_variable_pc_nicho(self):
        with mock.patch.dict(os.environ, {"PC_NICHO": "economia"}):
            self.assertEqual(config.cfg()["canal"]["nombre"], "RICHONOMY")

    def test_cada_canal_tiene_su_carpeta_y_no_hereda_gta(self):
        ids = {n["id"] for n in config.nichos()}
        self.assertTrue({"gta", "economia", "educacion", "extremadura", "infantil"} <= ids)
        for n in ids - {"gta", "glorieta"}:
            c = config.cfg(n)
            self.assertEqual(c["nicho"], n)
            self.assertNotIn("Punto de Control", c["fabrica"]["carpeta_base"])
            self.assertNotIn("radar", c, f"{n} no debe heredar el Radar de GTA")
            self.assertFalse(c["fabrica"].get("material_oficial"), f"{n} no puede usar material de Rockstar")

    def test_infantil_sin_tiktok(self):
        c = config.cfg("infantil")
        self.assertTrue(c["legal"]["made_for_kids"])
        self.assertEqual(c["fabrica"]["plataformas_por_defecto"], [])

    def test_canal_inexistente(self):
        with self.assertRaises(SystemExit):
            config.cfg("no-existe")


if __name__ == "__main__":
    unittest.main()
