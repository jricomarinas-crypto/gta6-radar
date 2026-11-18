"""Módulo streams, corte S0: permisos, spoilers, proporción y montaje completo con un clip sintético.

    python -m unittest tests.test_streams -v

Carpeta temporal (PC_RAIZ_PRUEBAS). Sin red: la voz y la transcripción se simulan.
"""
from __future__ import annotations

import json
import subprocess
import unittest
import wave
from pathlib import Path
from unittest import mock

from tests.test_corte1 import RAIZ  # carpeta temporal

from estudio import db  # noqa: E402
from fabrica import streams  # noqa: E402
from podcast import tts  # noqa: E402


def clip(ruta, segundos=30):
    """Clip 1920×1080 con audio, como uno de Twitch."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=1920x1080:d={segundos}:r=30",
                    "-f", "lavfi", "-i", f"sine=frequency=220:duration={segundos}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(ruta)], check=True)
    return ruta


def voces_simuladas(lineas, cache):
    cache.mkdir(parents=True, exist_ok=True)
    out = []
    for i, ln in enumerate(lineas):
        dur = 0.3 * len(ln["text"].split()) + 0.3
        wav = cache / f"v{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=440:duration={dur:.2f}",
                        "-ac", "1", "-ar", str(tts.SR), str(wav)], check=True)
        with wave.open(str(wav)) as w:
            d = w.getnframes() / w.getframerate()
        out.append({**ln, "wav": str(wav), "duration": d, "words": tts._align(ln["text"], [], d)})
    return out


GUION = {"formato": "S1", "gancho": {"voz": "sofi", "texto": "En México aún faltan horas, mira esto.", "en_pantalla": "EN MÉXICO AÚN NO SE JUEGA"},
         "tramo": {"desde_s": 2.0, "hasta_s": 20.0},
         "giro": {"en_s": 10.0, "voz": "leo", "texto": "Fíjate en el coche de la izquierda.", "en_pantalla": "MIRA EL COCHE", "punto": [0.3, 0.6]},
         "cierre": {"voz": "sofi", "texto": "¿Tú harías lo mismo?", "en_pantalla": "¿TÚ HARÍAS LO MISMO?"},
         "etiqueta": None, "titulos": {"tiktok": "En México aún no se juega y en los directos pasa esto", "shorts": "GTA 6 en directo"},
         "descripcion": "Momento del directo con explicación de Punto de Control.", "hashtags": ["#GTA6", "#GTAVI"],
         "idea_central": "Este vídeo muestra un coche que se estrella y resulta interesante porque nadie vio el detalle del fondo.",
         "clasificacion": "gameplay_verificado", "ganchos_alternativos": ["a", "b", "c"],
         "puntuacion": {k: 4 for k in ("claridad", "interes", "fuerza_visual", "audio", "aporte_propio", "desenlace", "vertical", "diferente")},
         "motivo_seleccion": "prueba"}


class Streams(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = db.connect()
        cls.video = clip(RAIZ / "momento.mp4")

    def test_1_sin_permiso_no_se_descarga(self):
        lista = RAIZ / "lista1.txt"
        lista.write_text(f"{self.video} | desconocido\n", encoding="utf-8")
        with mock.patch.object(streams, "descargar") as baja:
            r = streams.procesar(lista)
        baja.assert_not_called()
        self.assertIn("BLOQUEADO", r[0]["estado"])
        with self.assertRaises(ValueError):  # P1 exige la prueba del permiso
            streams.poner_permiso(self.con, "alguien", "P1", "")

    def test_2_p2_desactivado_y_limites(self):
        streams.poner_permiso(self.con, "cita", "P2")
        with self.assertRaises(streams.Bloqueado):  # permitir_cita: false (decisión de Javier)
            streams.comprobar_permiso(self.con, "cita")
        with mock.patch.object(streams, "conf", return_value={**streams.conf(), "permitir_cita": True}):
            streams.comprobar_permiso(self.con, "cita")
            with self.assertRaises(streams.Bloqueado):
                streams.comprobar_proporcion("P2", 21, 60)      # más de 20 s seguidos
            with self.assertRaises(streams.Bloqueado):
                streams.comprobar_proporcion("P2", 18, 30)      # más del 50 %
            streams.comprobar_proporcion("P2", 15, 40)

    def test_3_spoilers_y_tiktok(self):
        self.assertEqual(streams.spoiler("Reacciono al FINAL de la historia"), "final")
        self.assertIsNone(streams.spoiler("Persecución por Vice City"))
        with self.assertRaises(streams.Bloqueado):
            streams.metadatos("https://www.tiktok.com/@x/video/1")

    def test_5_reglas_editoriales(self):
        malo = {**GUION, "clasificacion": "recreacion"}
        self.assertTrue(any("no se publica" in e for e in streams.validar_guion(malo, 30)))
        sin_idea = {**GUION, "idea_central": "…"}
        self.assertTrue(any("idea central" in e for e in streams.validar_guion(sin_idea, 30)))
        cebo = {**GUION, "gancho": {"voz": "sofi", "texto": "No vas a creer lo que pasa", "en_pantalla": "X"}}
        self.assertTrue(any("prohibidas" in e for e in streams.validar_guion(cebo, 30)))
        self.assertEqual(streams.validar_guion(GUION, 30), [])
        self.assertEqual(streams.nota_editorial(GUION), 4.0)

    def test_6_simular_no_descarga(self):
        streams.poner_permiso(self.con, "sim_ok", "P1", "https://x.com/sim_ok/status/1")
        base = RAIZ / "base_sim"
        (base / "entrada").mkdir(parents=True, exist_ok=True)
        v = clip(base / "entrada" / "persecucion-coche.mp4", 3)
        lista = RAIZ / "lista3.txt"
        lista.write_text(f"{v} | sim_ok\n", encoding="utf-8")
        with mock.patch.object(streams, "BASE", base), mock.patch.object(streams, "descargar") as baja:
            r = streams.procesar(lista, simular=True)
        baja.assert_not_called()
        self.assertIn("simulación", r[0]["estado"])

    def test_4_plantilla_y_montaje_completo(self):
        streams.poner_permiso(self.con, "streamer_ok", "P1", "https://twitter.com/streamer_ok/status/1")
        lista = RAIZ / "lista2.txt"
        lista.write_text(f"{self.video} | streamer_ok\n", encoding="utf-8")
        with mock.patch.object(streams, "transcribir", return_value=[("¡Qué", 4.0, 4.3), ("locura!", 4.3, 4.9), ("Mira", 12.0, 12.4)]):
            r1 = streams.procesar(lista, fecha="2099-01-01", prueba=True)
            self.assertIn("falta el guion", r1[0]["estado"])  # 1.ª vez: deja la plantilla
            ruta = streams.carpeta("guiones") / "local-momento.json"
            ruta.write_text(json.dumps({**json.loads(ruta.read_text()), **GUION}, ensure_ascii=False), encoding="utf-8")
            with mock.patch("fabrica.voces.sintetizar", side_effect=voces_simuladas):
                r2 = streams.procesar(lista, fecha="2099-01-01", prueba=True)
                r3 = streams.procesar(lista, fecha="2099-01-01", prueba=True)  # repetir no duplica
        self.assertEqual(r2[0]["estado"], "exportado", r2)
        mp4 = [p for p in r2[0]["archivos"] if "TikTok" in p][0]
        info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                          "stream=width,height", "-of", "json", mp4], capture_output=True, text=True).stdout)
        self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (1080, 1920))
        txt = Path(mp4.replace(".mp4", ".txt")).read_text(encoding="utf-8")
        self.assertIn("@streamer_ok", txt)
        self.assertIn("Contenido generado por IA", txt)
        man = json.loads(Path(mp4.replace(".mp4", ".manifiesto.json")).read_text(encoding="utf-8"))
        self.assertEqual((man["clip"]["segundos_usados"], man["clip"]["permiso"]), (18.0, "P1"))
        self.assertEqual([s[0] for s in man["segmentos"]], ["gancho", "clip", "giro", "clip", "cierre"])
        self.assertEqual(r2[0]["archivos"], r3[0]["archivos"])
        self.assertIn("pruebas_tecnicas", mp4)                          # nunca en la carpeta de publicación
        self.assertEqual(man["estado"], "PRUEBA TÉCNICA (no publicable)")
        self.assertFalse(man["aprobado_por_javier"])
        self.assertTrue(man["controles_automaticos"]["reproducible"])
        self.assertEqual(man["controles_automaticos"]["fotogramas_negros"], 0)


class Produccion(unittest.TestCase):
    """En producción el material de prueba se bloquea; un clip auténtico en la carpeta de entrada sí sale."""

    @classmethod
    def setUpClass(cls):
        cls.con = db.connect()
        cls.base = RAIZ / "streams_base"
        (cls.base / "entrada").mkdir(parents=True, exist_ok=True)

    def test_bloquea_material_de_prueba(self):
        streams.poner_permiso(self.con, "streamer_de_prueba", "P1", "permiso de prueba")
        v = clip(RAIZ / "barras.mp4", 6)
        lista = RAIZ / "prod1.txt"
        lista.write_text(f"{v} | streamer_de_prueba\n", encoding="utf-8")
        with mock.patch.object(streams, "BASE", self.base), mock.patch.object(streams, "descargar") as baja:
            r = streams.procesar(lista)
        baja.assert_not_called()
        self.assertIn("material de prueba en producción", r[0]["estado"])
        self.assertIn("Falta material auténtico", r[0]["estado"])

    def test_archivo_fuera_de_las_carpetas_reales(self):
        streams.poner_permiso(self.con, "canal_real", "P1", "https://x.com/canal_real/status/9")
        meta = streams.metadatos(str(clip(RAIZ / "suelto.mp4", 3)), "canal_real")
        with mock.patch.object(streams, "BASE", self.base):
            self.assertIn("fuera de las carpetas", streams.es_material_de_prueba(meta, streams.streamer(self.con, "canal_real")))
            dentro = streams.metadatos(str(clip(self.base / "entrada" / "persecucion.mp4", 3)), "canal_real")
            self.assertIsNone(streams.es_material_de_prueba(dentro, streams.streamer(self.con, "canal_real")))


if __name__ == "__main__":
    unittest.main()
