"""Leo y Sofi animados (fabrica/presentadores.py) y formatos «mapa» y «top». Sin internet.

    python -m unittest tests.test_presentadores -v
"""
from __future__ import annotations

import json
import math
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from fabrica import animar, formatos, guion, mapa, presentadores
from tests.test_estilo import _afirmar_segura

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = {v: json.loads((RAIZ / "examples" / f"guion_demo_{v}.json").read_text()) for v in ("mapa", "top")}


def _audio(ruta: Path, tramos: list[tuple[float, float]], total: float, sr: int = 24000) -> None:
    """Silencio con un tono que sube y baja de volumen en cada tramo (como una voz)."""
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        datos = bytearray()
        for k in range(int(total * sr)):
            t = k / sr
            habla = any(a <= t <= b for a, b in tramos)
            amp = (0.5 + 0.5 * math.sin(2 * math.pi * 4 * t)) * 20000 if habla else 0
            datos += struct.pack("<h", int(amp * math.sin(2 * math.pi * 220 * t)))
        w.writeframes(bytes(datos))


class Formatos(unittest.TestCase):
    def test_ejemplos_validos(self):
        for v, g in EJEMPLOS.items():
            with self.subTest(v=v):
                ok, _ = guion.validar(g)
                self.assertEqual(ok["variante"], v)

    def test_errores_claros(self):
        g = json.loads(json.dumps(EJEMPLOS["mapa"]))
        g["datos"]["lugares"] = g["datos"]["lugares"][:1]
        with self.assertRaises(guion.GuionNoValido) as ctx:
            guion.validar(g)
        self.assertTrue(any("mapa necesita" in e for e in ctx.exception.errores))
        g = json.loads(json.dumps(EJEMPLOS["top"]))
        g["datos"]["top"][0]["stats"][0]["valor"] = 14
        with self.assertRaises(guion.GuionNoValido) as ctx:
            guion.validar(g)
        self.assertTrue(any("fuera de 0-10" in e for e in ctx.exception.errores))

    def test_zonas_de_leonida(self):
        self.assertEqual(mapa.punto({"nombre": "Vice City"}), mapa.ZONAS["vice city"])
        self.assertEqual(mapa.punto({"zona": "Leonida Keys"}), mapa.ZONAS["leonida keys"])
        self.assertEqual(mapa.punto({"nombre": "x", "lon": -81.0, "lat": 27.0}), (-81.0, 27.0))

    def test_escenas_animadas_en_zona_segura(self):
        for v, g in EJEMPLOS.items():
            p = guion.plano(guion.validar(g)[0])
            lines = [{"start": i * 3.0, "speaker": ln["habla"]} for i, ln in enumerate(p["lineas"])]
            planos = formatos._planos(p, lines, 3.0 * len(lines))
            ctx: dict = {}
            for k, pl in enumerate(planos):
                esc = animar.construir(p, pl, pl["linea"], k + 1, len(planos), ctx, True, 3.0, None)
                a, b = esc.frame(0.05), esc.frame(1.5)
                with self.subTest(v=v, plano=k):
                    _afirmar_segura(self, esc.cajas)
                    if pl.get("item") is not None:   # el mapa hace zoom / las barras se llenan
                        self.assertNotEqual(a.tobytes(), b.tobytes())


class Presentadores(unittest.TestCase):
    def test_boca_sigue_la_voz_y_dura_lo_pedido(self):
        lines = [{"start": 0.3, "end": 2.0, "speaker": "A", "text": "Hola, esto es una prueba."},
                 {"start": 2.3, "end": 4.0, "speaker": "B", "text": "¿De verdad?"}]
        g = {"lineas": [{"item": None}, {"item": None}]}
        with tempfile.TemporaryDirectory() as td:
            audio = Path(td) / "a.wav"
            _audio(audio, [(0.3, 2.0), (2.3, 4.0)], 5.0)
            items, cajas = presentadores.pista(g, lines, audio, 5.0, Path(td) / "pj")
            self.assertAlmostEqual(sum(d for _, d in items), 5.0, delta=0.01)
            self.assertGreater(len({p for p, _ in items}), 6)   # la boca y la mirada cambian
            self.assertLess(len(items), 5.0 * presentadores.FPS + 1)
            for c in cajas:
                self.assertTrue(formatos.SEGURA[1] <= c[1] and c[3] <= formatos.SEGURA[3], c)

    def test_solo_con_las_voces_de_leo_y_sofi(self):
        self.assertTrue(presentadores.activo({}))
        self.assertFalse(presentadores.activo({"voz": "propia"}))


if __name__ == "__main__":
    unittest.main()
