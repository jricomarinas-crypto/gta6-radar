"""Director de contenido y controles comunes (Fases 1 y 2 del prompt maestro)."""
import os
import shutil
import tempfile
import unittest
from datetime import date
from unittest import mock

from radar import config


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"PC_RAIZ_PRUEBAS": self.tmp})
        self.env.start()
        config.cfg.cache_clear()

    def tearDown(self):
        self.env.stop()
        config.cfg.cache_clear()
        shutil.rmtree(self.tmp, ignore_errors=True)


class Puntuacion(Base):
    def test_desglose_suma_y_riesgo_resta(self):
        from estudio import director
        p = director.PESOS_DEFECTO
        f = {k: 1.0 for k in p}
        total, des = director.puntuar(f, {k: float(v) for k, v in p.items()})
        self.assertEqual(total, round(sum(des.values()), 1))
        self.assertLess(des["riesgo"], 0)
        f["riesgo"] = 0
        self.assertGreater(director.puntuar(f, {k: float(v) for k, v in p.items()})[0], total)

    def test_sin_fuente_no_pasa(self):
        from estudio import director
        with config.usar_nicho("economia"):
            f = director.factores({"titulo": "x", "variante": "top", "duracion": 30, "ganchos": [], "fuente": {}},
                                  [], date(2026, 12, 8))
        self.assertEqual(f["evidencia"], 0)


class Plan(Base):
    def test_mezcla_canales_y_cada_idea_trae_fuente_y_desglose(self):
        from estudio import director
        plan = director.plan_del_dia(hoy=date(2026, 12, 8), guardar=False)
        canales = {i["nicho"] for i in plan["ideas"]}
        self.assertGreaterEqual(len(canales), 3)
        for i in plan["ideas"]:
            self.assertTrue(i["fuente"]["url"].startswith("https://"))
            self.assertTrue(i["fecha"])
            self.assertIn("riesgo", i["desglose"])
            self.assertLessEqual(sum(x["nicho"] == i["nicho"] for x in plan["ideas"]), 2)

    def test_canal_nuevo_desde_ficha_sin_codigo(self):
        from estudio import director
        nuevo = config.NICHOS_DIR / "prueba_tecno"
        nuevo.mkdir()
        try:
            (nuevo / "nicho.yaml").write_text(
                "id: prueba_tecno\nplantilla: tecnologia\nactivo: true\ncanal: {nombre: 'TECNO PRUEBA'}\n"
                "agenda:\n  - {titulo: 'Un chip nuevo explicado', formato: top, fuente: {titulo: t, url: 'https://example.org/x'},"
                " fecha: '2026-12-07', ganchos: ['Un chip nuevo', '¿Qué cambia?'], traccion: 0.99, esfuerzo: bajo}\n",
                encoding="utf-8")
            config.cfg.cache_clear()
            plan = director.plan_del_dia(hoy=date(2026, 12, 8), guardar=False)
            self.assertIn("prueba_tecno", {i["nicho"] for i in plan["ideas"]})
        finally:
            shutil.rmtree(nuevo)
            config.cfg.cache_clear()

    def test_fuente_caida_avisa_y_sigue(self):
        from estudio import director
        with mock.patch.object(director, "_del_radar_gta", side_effect=RuntimeError("sin red")):
            plan = director.plan_del_dia(hoy=date(2026, 12, 8), guardar=False)
        self.assertTrue(any("sin red" in a for a in plan["alertas"]))
        self.assertTrue(plan["ideas"])


class Cumplimiento(Base):
    def test_finanzas_bloquea_consejos_y_frases(self):
        from fabrica import cumplimiento
        with config.usar_nicho("economia"):
            errores, _ = cumplimiento.revisar_guion([{"texto": "Te recomiendo comprar acciones ya"},
                                                     {"texto": "Es dinero fácil"}])
            self.assertTrue(any("consejo" in e for e in errores))
            self.assertTrue(any("prohibidas" in e for e in errores))
            errores, _ = cumplimiento.revisar_guion([{"texto": "Sube un 4,1 por ciento"}])
            self.assertTrue(any("cifra" in e for e in errores))   # riesgo alto: cifra sin fuente
            self.assertTrue(cumplimiento.revision_reforzada())
        with config.usar_nicho("gta"):   # GTA sin cambios
            self.assertEqual(cumplimiento.revisar_guion([{"texto": "Sale el 19 de noviembre"}]), ([], []))
            self.assertFalse(cumplimiento.revision_reforzada())

    def test_infantil_revision_reforzada(self):
        from fabrica import cumplimiento
        with config.usar_nicho("infantil"):
            self.assertTrue(cumplimiento.revision_reforzada())

    def test_ai_disclosure(self):
        from fabrica.cumplimiento import ai_disclosure
        self.assertEqual(ai_disclosure({"voz": "propia"}), "ninguno")
        self.assertEqual(ai_disclosure({"voz": "sintetica"}), "voz_sintetica")
        self.assertEqual(ai_disclosure({"voz": "sintetica", "creditos": [{"ia": True}]}), "voz_e_imagen_sintetica")

    def test_variedad_avisa_y_bloquea(self):
        from estudio import db, flujo
        con = db.connect()
        with config.usar_nicho("economia"):
            for k in range(2):
                t = flujo.enviar_al_estudio(con, {"id": f"i{k}", "titulo": f"Tema distinto número {k} de economía"},
                                            "top", ["tiktok"])
            self.assertIn("aviso_variedad", t)
            t = flujo.enviar_al_estudio(con, {"id": "i7", "titulo": "Otra cosa sobre el euríbor"}, "top", ["tiktok"])
            self.assertIn("plantilla", t["aviso_variedad"])   # por defecto avisa y propone otro ángulo
            with mock.patch.dict(config._cfg("economia"), {"variedad": {"bloquear": True}}):
                with self.assertRaises(flujo.Bloqueado):
                    flujo.enviar_al_estudio(con, {"id": "i9", "titulo": "Y otra más"}, "top", ["tiktok"])
            flujo.enviar_al_estudio(con, {"id": "i8", "titulo": "Una guía distinta"}, "guia", ["tiktok"])


if __name__ == "__main__":
    unittest.main()
