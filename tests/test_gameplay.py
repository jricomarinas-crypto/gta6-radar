"""Gameplay propio como fondo (assets/gameplay/): va primero, entra aunque se llame «gta» y lleva su crédito.

    python -m unittest tests.test_gameplay -v
"""
from __future__ import annotations

import json
import subprocess
import unittest
from unittest import mock

from tests.test_corte1 import RAIZ  # carpeta temporal

from fabrica import broll, exportar  # noqa: E402


def clip(ruta, color="red"):
    """Clip horizontal 1920×1080 de 1 s, como los que exporta la PS5."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=1920x1080:d=1:r=30",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(ruta)], check=True)
    return ruta


class Gameplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = RAIZ / "gameplay"
        cls.dir.mkdir(exist_ok=True)
        cls.persecucion = clip(cls.dir / "persecucion-gta.mp4", "red")
        cls.playa = clip(cls.dir / "playa-vice-city.mp4", "blue")

    def test_1_va_primero_y_coincide_por_nombre(self):
        with mock.patch.object(broll, "GAMEPLAY", self.dir), mock.patch.object(broll, "buscar_pexels") as pexels:
            clips, motivo = broll.elegir(3, "pieza", ["Persecución", None, "la playa"])
        pexels.assert_not_called()                      # con gameplay propio no se busca en Pexels
        self.assertEqual(motivo, "gameplay propio de GTA 6")
        self.assertEqual(clips[0], self.persecucion)
        self.assertEqual(clips[2], self.playa)
        self.assertTrue(broll.excluido(self.persecucion.name))  # en Pexels/assets/broll seguiría prohibido…
        self.assertIn(self.persecucion, clips)                  # …pero el tuyo entra

    def test_2_sin_gameplay_sigue_como_antes(self):
        with mock.patch.object(broll, "GAMEPLAY", RAIZ / "no-existe"), mock.patch.object(broll, "CARPETA", RAIZ / "nada"), \
                mock.patch.object(broll, "CACHE", RAIZ / "nada" / "_p"), mock.patch.object(broll, "env", return_value=None):
            clips, motivo = broll.elegir(2, "pieza")
        self.assertEqual(clips, [])
        self.assertIn("fondo gráfico", motivo)

    def test_3_credito_y_descripcion(self):
        with mock.patch.object(broll, "GAMEPLAY", self.dir):
            c = broll.credito(self.playa)
        self.assertEqual(c["fuente"], "gameplay propio")
        self.assertIn("© Rockstar Games", exportar._creditos_txt({"creditos": [c]}))

    def test_4_horizontal_a_vertical(self):
        out = broll.preparar_fondo([self.persecucion, self.playa], [1.0, 1.0], RAIZ / "fondo_gameplay.mp4")
        p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-show_entries", "format=duration", "-of", "json", str(out)], capture_output=True, text=True, check=True)
        info = json.loads(p.stdout)
        self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (1080, 1920))
        self.assertAlmostEqual(float(info["format"]["duration"]), 2.0, delta=0.15)  # el fundido no alarga el vídeo


if __name__ == "__main__":
    unittest.main()
