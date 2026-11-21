"""Pruebas del estilo «impacto» (fabrica/estilo.py y fabrica/animar.py). Sin servicios externos: voces simuladas."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

for _p in ("/opt/homebrew/opt/ffmpeg-full/bin", "/opt/homebrew/bin"):
    if Path(_p).exists() and _p not in os.environ["PATH"]:
        os.environ["PATH"] = _p + os.pathsep + os.environ["PATH"]

from fabrica import animar, calidad, formatos, guion  # noqa: E402
from fabrica import estilo as E  # noqa: E402
from podcast import script, tts  # noqa: E402
from tests.test_streams import voces_simuladas  # noqa: E402

GUION = {
    "id": "prueba-estilo", "oportunidad_id": "prueba", "formato": "B", "variante": "comparacion",
    "plataformas": ["tiktok"], "duracion_objetivo_s": 30,
    "ganchos": ["GTA 5 VS GTA 6", "13 AÑOS DESPUÉS", "¿3 O 2?"], "gancho_elegido": 0,
    "escenas": [
        {"voz": "sofi", "texto": "¿Qué cambia de verdad entre GTA 5 y GTA 6?"},
        {"voz": "leo", "texto": "Te lo dejo en tres datos muy rápidos."},
        {"voz": "leo", "texto": "GTA 5 salió en septiembre de 2013.", "item": 0,
         "afirmaciones": [{"texto": "GTA V salió el 17-sep-2013", "etiqueta": "CONFIRMADO",
                           "fuente": "https://www.rockstargames.com/", "fecha": "2026-11-18"}]},
        {"voz": "sofi", "texto": "Antes eran tres protagonistas, ahora son dos.", "item": 1,
         "en_pantalla": "DE 3 A 2 PROTAGONISTAS"},
        {"voz": "leo", "texto": "Y volvemos a Vice City por fin.", "item": 2},
        {"voz": "sofi", "texto": "¿Qué cambia más para ti, de verdad?"},
    ],
    "cierre": "¿Qué cambia más para ti?", "titulos": {"tiktok": "t", "shorts": "s", "youtube": None},
    "descripcion": "d", "hashtags": ["#GTA6"], "aviso_spoilers": False, "fuente": "Rockstar Games",
    "datos": {"columna_a": "GTA 5", "columna_b": "GTA 6", "filas": [
        {"aspecto": "Salida", "a": "17-sep-2013", "b": "19-nov-2026"},
        {"aspecto": "Protagonistas", "a": "3 jugables", "b": "Jason y Lucia"},
        {"aspecto": "Ciudad", "a": "Los Santos", "b": "Vice City"}]},
}


def _afirmar_segura(test, cajas):
    x0, y0, x1, y1 = formatos.SEGURA
    fuera = [c for c in cajas if c[0] < x0 - 1 or c[1] < y0 - 1 or c[2] > x1 + 1 or c[3] > y1 + 1]
    test.assertEqual(fuera, [], f"cajas fuera de la zona segura: {fuera[:3]}")


class Curvas(unittest.TestCase):
    def test_golpe_termina_al_100(self):
        self.assertAlmostEqual(E.estado("golpe", 0)[0], 1.18, places=2)
        self.assertEqual(E.estado("golpe", 0)[2], 0.0)
        s, dy, a = E.estado("golpe", 1)
        self.assertAlmostEqual(s, 1.0, places=3)
        self.assertEqual((dy, a), (0.0, 1.0))
        self.assertLess(min(E.estado("golpe", p / 20)[0] for p in range(21)), 1.0)  # rebota un poco

    def test_zoom_visible_desde_el_principio(self):
        self.assertEqual(E.estado("zoom", 0)[2], 1.0)

    def test_subir_y_aparecer(self):
        self.assertGreater(E.estado("subir", 0)[1], 0)
        self.assertEqual(E.estado("subir", 1), (1.0, 0.0, 1.0))
        self.assertEqual(E.estado("aparecer", 0.5)[2], 0.5)


class Globo(unittest.TestCase):
    def test_busca_paises_por_nombre(self):
        self.assertEqual(E.buscar_paises("Argentina · Chile y Uruguay"), ["ARG", "CHL", "URY"])
        self.assertEqual(E.buscar_paises("México"), ["MEX"])
        self.assertEqual(E.buscar_paises("Narnia"), [])

    def test_resalta_el_pais(self):
        def amarillos(img):
            return sum(1 for r, g, b, a in img.getdata() if r > 230 and g > 190 and b < 80 and a > 200)
        mex = E.globo(*E.centro(["MEX"]), frozenset(["MEX"]), d=300)
        esp = E.globo(*E.centro(["MEX"]), frozenset(["ESP"]), d=300)
        self.assertGreater(amarillos(mex), 200)
        self.assertLess(amarillos(esp), amarillos(mex) / 4)  # España no se ve desde México


class Escenas(unittest.TestCase):
    def setUp(self):
        g, _ = guion.validar(json.loads(json.dumps(GUION)))
        self.p = guion.plano(g)
        self.lines = [{"start": i * 3.0, "speaker": ln["habla"]} for i, ln in enumerate(self.p["lineas"])]
        self.planos = formatos._planos(self.p, self.lines, 18.0)

    def test_primer_plano_solo_gancho_y_visible(self):
        pl = self.planos[0]
        self.assertEqual(pl["fase"], "gancho")
        esc = animar.construir(self.p, pl, 0, 1, len(self.planos), {}, False, 3.0, None)
        img = esc.frame(0.0)
        self.assertGreater(sum(1 for px in img.getdata() if px[3] > 200), 20000)  # gancho legible en el fotograma 0
        self.assertEqual(len(esc.piezas), 3)  # GTA 5 · VS · GTA 6

    def test_cierre_cambia_boton(self):
        ultimo = len(self.p["lineas"]) - 1
        pl = next(p for p in self.planos if p["linea"] == ultimo)
        esc = animar.construir(self.p, pl, ultimo, 9, 9, {}, False, 3.0, "cuerpo")
        self.assertNotEqual(esc.frame(0.6).tobytes(), esc.frame(2.9).tobytes())
        self.assertTrue(any(a > 0.5 for a, _ in esc.ventanas))

    def test_todas_las_plantillas_en_zona_segura(self):
        demos = {
            "lista_pais": {"lista": [{"nombre": "México", "valor": "JUE 00:00"},
                                     {"nombre": "Argentina · Chile", "valor": "JUE 03:00"}], "nota": "Hora de México"},
            "guia": {"pasos": ["Abre el menú", "Elige la opción", "Guarda la partida"]},
            "verdad_bulo": {"afirmacion": "Una afirmación de prueba", "veredicto": "BULO"},
            "ultima_hora": {"titular": "Titular de prueba", "detalle": "Detalle", "hora": "18:00"},
        }
        for var, datos in demos.items():
            p = {**self.p, "formato": var, **datos}
            for i in (0, 1, 2):
                for pl in ({"fase": "cuerpo", "item": i % 2, "titular": "UN TITULAR", "revelado": True, "linea": 2},
                           {"fase": "gancho", "item": None, "titular": None, "revelado": False, "linea": 1}):
                    esc = animar.construir(p, pl, pl["linea"], 2, 6, {}, True, 3.0, "gancho")
                    esc.frame(0.1)
                    esc.frame(2.0)
                    with self.subTest(var=var, pl=pl):
                        _afirmar_segura(self, esc.cajas)

    def test_capa_dura_lo_pedido(self):
        with tempfile.TemporaryDirectory() as td:
            items, cajas = animar.capa(self.p, self.planos, Path(td), velo=False)
            self.assertAlmostEqual(sum(d for _, d in items), 18.0, delta=1 / animar.FPS)
            self.assertLess(len(items), 18 * animar.FPS)  # los fotogramas quietos no se repiten
            _afirmar_segura(self, cajas)


@unittest.skipUnless(any((formatos.Path(__file__).resolve().parent.parent / "assets" / "oficial").glob("capturas/*")),
                     "sin material oficial descargado en assets/oficial/")
class Biblioteca(unittest.TestCase):
    def test_elige_la_imagen_de_lo_que_se_dice(self):
        from fabrica import biblioteca as B
        for frase, tema in [("Así es el primer atraco", "atraco"), ("Las armas nuevas", "armas"),
                            ("Los coches deportivos", "coches"), ("La ropa y los tatuajes", "ropa"),
                            ("Una persecución con la policía", "policia")]:
            ruta = B.elegir([frase], "t")[0]
            et = next(x["etiquetas"] for x in B.indice() if x["ruta"] == ruta)
            self.assertIn(tema, et, f"{frase} → {ruta.name}")

    def test_no_repite_seguidas_y_da_credito(self):
        from fabrica import biblioteca as B
        rutas = B.elegir(["Los coches"] * 4, "t")
        self.assertTrue(all(a != b for a, b in zip(rutas, rutas[1:])))
        self.assertEqual(B.credito(rutas[0])["credito"], B.CREDITO_OFICIAL)

    def test_sin_videos_cortos_ni_logos(self):
        from fabrica import biblioteca as B
        malos = [x for x in B.indice() if x["origen"] == "oficial" and x["tipo"] == "video" and x["ruta"].parent != B.PLANOS]
        self.assertEqual(malos, [])  # solo planos recortados del tráiler (sin logos ni rótulos)


class Montaje(unittest.TestCase):
    def test_video_completo(self):
        g, _ = guion.validar(json.loads(json.dumps(GUION)))
        p = guion.plano(g)
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            ep = {"segmentos": [{"lineas": [{"habla": ln["habla"], "texto": ln["texto"]} for ln in p["lineas"]]}]}
            lines = voces_simuladas(script.flatten(ep), work / "voces")
            lines, total = tts.build_timeline(lines, work / "audio.wav")
            video, portada = formatos.montar(p, lines, work / "audio.wav", total, work / "render")
            info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate",
                                   "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout
            streams = json.loads(info)["streams"]
            v = next(s for s in streams if s["codec_type"] == "video")
            self.assertEqual((v["width"], v["height"], v["r_frame_rate"]), (1080, 1920, "30/1"))
            self.assertTrue(any(s["codec_type"] == "audio" for s in streams))
            self.assertTrue(portada.exists())
            m = json.loads(video.with_suffix(".montaje.json").read_text(encoding="utf-8"))
            self.assertEqual(m["primer_fotograma"], "gancho")
            self.assertTrue(m["presentadores"])  # Leo y Sofi animados con sus voces
            avisos = calidad.avisos_viral(video, p, total)
            self.assertFalse([a for a in avisos if "zonas" in a or "primer fotograma" in a or "plano" in a], avisos)


if __name__ == "__main__":
    unittest.main()
