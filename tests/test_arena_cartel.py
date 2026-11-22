"""Estilos «arena» y «cartel» (fabrica/arena.py, fabrica/cartel.py, fabrica/kit_corto.py). Voces simuladas.

    python -m unittest tests.test_arena_cartel -v
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from fabrica import arena, cartel, formatos, guion
from fabrica import kit_corto as K
from podcast import script
from tests.test_streams import voces_simuladas

RAIZ = Path(__file__).resolve().parent.parent
EJ = {v: json.loads((RAIZ / "examples" / f"guion_demo_{v}.json").read_text()) for v in ("duelo", "pistas")}


def _plano(v):
    return guion.plano(guion.validar(json.loads(json.dumps(EJ[v])))[0])


class Datos(unittest.TestCase):
    def test_estilo_por_variante_y_asteriscos(self):
        self.assertEqual(_plano("duelo")["estilo"], "arena")
        p = _plano("pistas")
        self.assertEqual(p["estilo"], "cartel")
        self.assertNotIn("*", p["lineas"][0]["texto"])          # la voz no lee los asteriscos
        self.assertIn("falso", K.claves(p["lineas"][0]["texto_marcado"]))

    def test_rondas_gana_la_mas_segura(self):
        ts = arena.teorias(_plano("duelo"))
        rs = arena.rondas(ts)
        self.assertEqual(len(rs), len(ts) - 1)
        self.assertEqual(ts[rs[-1][2]]["estado"], "CONFIRMADO")

    def test_papeles_por_orden(self):
        self.assertEqual(arena.papeles(_plano("duelo"))[:3], ["cementerio", "multiplica", "formato"])
        pp = cartel.papeles(_plano("pistas"))
        self.assertEqual((pp[0], pp[2], pp[-2], pp[-1]), ("gancho", "giro", "resultado", "cta"))

    def test_grupos_de_subtitulos(self):
        ws = [{"w": w, "t0": i * 0.3, "t1": i * 0.3 + 0.25, "linea": 0, "clave": False}
              for i, w in enumerate("uno dos tres cuatro, cinco seis".split())]
        self.assertTrue(all(len(g) <= 3 for g in K.grupos(ws, 3)))
        self.assertEqual(K.grupos(ws, 5)[0][-1]["w"], "cuatro,")   # corta en la coma

    def test_errores(self):
        g = json.loads(json.dumps(EJ["duelo"]))
        g["datos"]["teorias"] = g["datos"]["teorias"][:1]
        with self.assertRaises(guion.GuionNoValido):
            guion.validar(g)


class Montaje(unittest.TestCase):
    def _montar(self, v):
        p = _plano(v)
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            ep = {"segmentos": [{"lineas": [{"habla": ln["habla"], "texto": ln["texto"]} for ln in p["lineas"]]}]}
            lines = voces_simuladas(script.flatten(ep), work / "voces")
            video, portada = formatos.montar(p, lines, work / "audio.wav", 0.0, work / "render")
            info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                                              "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout)
            v_ = next(s for s in info["streams"] if s["codec_type"] == "video")
            self.assertEqual((v_["width"], v_["height"]), (1080, 1920))
            self.assertTrue(any(s["codec_type"] == "audio" for s in info["streams"]))
            self.assertTrue(portada.exists())
            m = json.loads(video.with_suffix(".montaje.json").read_text())
            self.assertEqual(m["estilo"], p["estilo"])
            for c in m["cajas"]:   # los subtítulos quedan dentro de la zona segura
                self.assertTrue(c[1] >= 210 and c[3] <= 1440, c)

    def test_arena(self):
        self._montar("duelo")

    def test_cartel(self):
        self._montar("pistas")


if __name__ == "__main__":
    unittest.main()
