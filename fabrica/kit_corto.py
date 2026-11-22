"""Piezas comunes de los estilos «arena» y «cartel» (vídeos cortos dibujados fotograma a fotograma).

- linea_de_tiempo: rehace el audio con pausas cortas (voz rápida) y un respiro opcional antes de una frase.
- palabras / grupos: tiempos de cada palabra para los subtítulos palabra a palabra.
- pixel: Leo y Sofi en pixel art (a partir de fabrica/personajes.py), con boca al ritmo de la voz.
- sonidos: efectos 8-bit y música de fondo sintetizados aquí (originales, sin derechos de terceros).
- codificar: manda los fotogramas a ffmpeg sin guardarlos en disco y mezcla voz + efectos + música a -14 LUFS.
"""
from __future__ import annotations

import math
import re
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from podcast.render import F_BOLD, F_XBOLD
from radar.config import cfg

from . import estilo as E
from .personajes import dibujar

W, H, FPS, SR = 1080, 1920, 30, 24000
ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "assets" / "marca" / "perfil_v2_800.png"
MONO = [Path("/System/Library/Fonts/Menlo.ttc"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")]
QUIEN = {"A": "leo", "B": "sofia"}


# ------------------------------------------------------------------ letras
@lru_cache(maxsize=64)
def mono(size: int) -> ImageFont.FreeTypeFont:
    for p in MONO:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size, index=1 if p.suffix == ".ttc" else 0)  # Menlo Bold
            except OSError:
                continue
    return ImageFont.truetype(str(F_BOLD), size)


@lru_cache(maxsize=64)
def sans(size: int, gruesa: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(F_XBOLD if gruesa else F_BOLD), size)


def espaciado(d: ImageDraw.ImageDraw, xy, texto: str, f, fill, track: float = 0.12, anchor_centro=False) -> int:
    """Texto con separación entre letras (tracking). Devuelve el ancho."""
    sep = f.size * track
    ancho = sum(d.textlength(c, font=f) for c in texto) + sep * max(0, len(texto) - 1)
    x, y = xy
    if anchor_centro:
        x -= ancho / 2
    for c in texto:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + sep
    return int(ancho)


def ancho_espaciado(texto: str, f, track: float = 0.12) -> float:
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    return sum(d.textlength(c, font=f) for c in texto) + f.size * track * max(0, len(texto) - 1)


def limpiar(texto: str) -> str:
    return texto.replace("*", "")


def claves(texto: str) -> set[str]:
    """Palabras marcadas con *asteriscos* en el guion (van en el color de acento)."""
    return {re.sub(r"\W", "", w).lower() for w in re.findall(r"\*([^*]+)\*", texto) for w in w.split()}


# ------------------------------------------------------------------ tiempo
def linea_de_tiempo(lines: list[dict], salida: Path, hueco: float = 0.12, respiro: set[int] = frozenset(),
                    cola: float = 0.6) -> tuple[list[dict], float]:
    """Une las frases con pausas cortas (voz rápida). respiro: índices de frase con 0,5 s de silencio antes."""
    t = 0.15
    datos = bytearray()
    datos += b"\x00\x00" * int(t * SR)
    for i, ln in enumerate(lines):
        if i:
            pausa = hueco + (0.5 if i in respiro else 0.0)
            datos += b"\x00\x00" * int(pausa * SR)
            t += pausa
        with wave.open(ln["wav"]) as w:
            datos += w.readframes(w.getnframes())
        ln["start"], ln["end"] = t, t + ln["duration"]
        ln["abs_words"] = [(p, t + s, t + e) for p, s, e in ln["words"]]
        t += ln["duration"]
    datos += b"\x00\x00" * int(cola * SR)
    t += cola
    with wave.open(str(salida), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes(bytes(datos))
    return lines, t


def palabras(lines: list[dict], guion: dict) -> list[dict]:
    """[{w, t0, t1, linea, clave}] con la palabra tal como se ve (sin asteriscos)."""
    out = []
    for i, ln in enumerate(lines):
        texto = guion["lineas"][i]["texto"]
        cl = claves(guion["lineas"][i].get("texto_marcado") or texto)
        ws = ln.get("abs_words") or []
        vis = limpiar(texto).split()
        if len(ws) != len(vis):  # reparte por longitud si el TTS no da una marca por palabra
            pesos = [len(v) + 2 for v in vis]
            tot, t = sum(pesos), ln["start"]
            ws = []
            for v, p in zip(vis, pesos):
                d = (ln["end"] - ln["start"]) * p / tot
                ws.append((v, t, t + d))
                t += d
        for v, (_, a, b) in zip(vis, ws):
            out.append({"w": v, "t0": a, "t1": b, "linea": i, "clave": re.sub(r"\W", "", v).lower() in cl})
    return out


def grupos(ws: list[dict], maximo: int) -> list[list[dict]]:
    """Frases de subtítulo: hasta `maximo` palabras, cortando en puntuación y en cambio de frase."""
    out, g = [], []
    for w in ws:
        if g and (len(g) >= maximo or g[-1]["linea"] != w["linea"]):
            out.append(g)
            g = []
        g.append(w)
        if re.search(r"[.,;:!?…]$", w["w"]):
            out.append(g)
            g = []
    if g:
        out.append(g)
    return out


def grupo_en(gs: list[list[dict]], t: float):
    """(grupo, índice de la palabra actual) que se ve en t, o (None, -1)."""
    for g in gs:
        fin = g[-1]["t1"] + 0.25
        if g[0]["t0"] - 0.02 <= t <= fin:
            k = max((i for i, w in enumerate(g) if w["t0"] <= t), default=0)
            return g, k
    return None, -1


# ------------------------------------------------------------------ voz → boca
def envolvente(audio: Path) -> np.ndarray:
    with wave.open(str(audio)) as w:
        m = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        sr = w.getframerate()
    paso = sr // FPS
    n = len(m) // paso
    rms = np.sqrt((m[: n * paso].reshape(n, paso) ** 2).mean(axis=1)) if n else np.zeros(1)
    pico = np.percentile(rms, 97) if rms.size else 1
    return np.clip(rms / max(pico, 1e-4), 0, 1)


def boca(env: np.ndarray, j: int) -> int:
    v = float(env[j]) if j < len(env) else 0.0
    return 0 if v < 0.12 else 1 if v < 0.35 else (3 if v > 0.75 and j % 5 == 0 else 2)


# ------------------------------------------------------------------ Leo y Sofi en pixel art
@lru_cache(maxsize=512)
def pixel(quien: str, ancho: int, boca_: int = 0, pose: str = "escucha", ojos: bool = True,
          espejo: bool = False) -> Image.Image:
    """El personaje reducido a ~64 px de ancho, con 24 colores y ampliado sin suavizar: pixel art."""
    base = dibujar(quien, "contorno", boca_, ojos, "neutra", 0.6, pose, 0.0)
    if espejo:
        base = base.transpose(Image.FLIP_LEFT_RIGHT)
    pw = 64
    ph = round(base.height * pw / base.width)
    peq = base.resize((pw, ph), Image.NEAREST)
    alfa = peq.getchannel("A").point(lambda a: 255 if a > 110 else 0)
    rgb = peq.convert("RGB").quantize(24, method=Image.Quantize.MEDIANCUT).convert("RGB")
    peq = rgb.convert("RGBA")
    peq.putalpha(alfa)
    k = max(1, round(ancho / pw))
    return peq.resize((pw * k, ph * k), Image.NEAREST)


def narrador(guion: dict) -> str:
    return QUIEN.get(guion["lineas"][0]["habla"], "leo") if guion.get("lineas") else "leo"


def figura(guion: dict, lines: list[dict], env, t: float, j: int, ancho: int, celebra: bool = False,
           espejo: bool = False) -> Image.Image:
    quien = narrador(guion)
    habla = any(ln["start"] <= t <= ln["end"] for ln in lines)
    if celebra:
        pose = "rie" if (j // 8) % 2 else "senala"
    else:
        pose = "habla" if habla else "escucha"
    parpadeo = (j % 97) in (0, 1)
    return pixel(quien, ancho, boca(env, j) if habla else 0, pose, not parpadeo, espejo)


# ------------------------------------------------------------------ curvas y dibujo
def entre(t: float, a: float, d: float) -> float:
    return 0.0 if t <= a else 1.0 if t >= a + d else (t - a) / d


def sombra(img: Image.Image, caja, radio: int, desplaza: int = 10, alfa: int = 70) -> None:
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = caja
    ImageDraw.Draw(capa).rounded_rectangle((x0 + desplaza // 2, y0 + desplaza, x1 + desplaza // 2, y1 + desplaza),
                                           radio, fill=(0, 0, 0, alfa))
    img.alpha_composite(capa)


def pegar(base: Image.Image, im: Image.Image, cx: float, cy: float, escala: float = 1.0, alfa: float = 1.0) -> None:
    if escala <= 0.01 or alfa <= 0.01:
        return
    if abs(escala - 1) > 0.01:
        im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.BICUBIC)
    if alfa < 0.99:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda a: int(a * alfa)))
    E._comp(base, im, int(cx - im.width / 2), int(cy - im.height / 2))


@lru_cache(maxsize=4)
def logo(lado: int) -> Image.Image:
    im = Image.open(LOGO).convert("RGBA").resize((lado, lado), Image.LANCZOS)
    m = Image.new("L", (lado, lado), 0)
    ImageDraw.Draw(m).ellipse((0, 0, lado - 1, lado - 1), fill=255)
    im.putalpha(m)
    return im


def marca() -> str:
    return cfg()["canal"]["nombre"]


# ------------------------------------------------------------------ sonido (sintetizado, original)
def _tono(f: float, d: float, forma: str = "cuadrada", vol: float = 0.3, caida: float = 8.0) -> np.ndarray:
    t = np.arange(int(d * SR)) / SR
    fase = 2 * np.pi * (np.cumsum(np.full_like(t, f)) / SR if np.isscalar(f) else np.cumsum(f) / SR)
    onda = np.sign(np.sin(fase)) if forma == "cuadrada" else np.sin(fase)
    return (onda * np.exp(-caida * t) * vol).astype(np.float32)


def _barrido(f0: float, f1: float, d: float, forma="cuadrada", vol=0.25, caida=4.0) -> np.ndarray:
    n = int(d * SR)
    f = np.linspace(f0, f1, n)
    t = np.arange(n) / SR
    fase = 2 * np.pi * np.cumsum(f) / SR
    onda = np.sign(np.sin(fase)) if forma == "cuadrada" else np.sin(fase)
    return (onda * np.exp(-caida * t) * vol).astype(np.float32)


def _ruido(d: float, vol=0.25, caida=6.0, grave=False) -> np.ndarray:
    n = int(d * SR)
    r = np.random.default_rng(7).standard_normal(n).astype(np.float32)
    if grave:
        r = np.convolve(r, np.ones(40) / 40, mode="same")
    return (r * np.exp(-caida * np.arange(n) / SR) * vol).astype(np.float32)


def _sumar(*xs: np.ndarray) -> np.ndarray:
    out = np.zeros(max(x.size for x in xs), dtype=np.float32)
    for x in xs:
        out[: x.size] += x
    return out


def efecto(nombre: str) -> np.ndarray:
    if nombre == "pop":
        return _barrido(500, 1300, 0.06, vol=0.18, caida=30)
    if nombre == "tic":
        return _tono(2200, 0.025, vol=0.12, caida=80)
    if nombre == "tecla":
        return _ruido(0.03, vol=0.10, caida=90)
    if nombre == "golpe":
        return _sumar(_barrido(160, 40, 0.28, forma="seno", vol=0.75, caida=9), _ruido(0.12, vol=0.2, caida=30, grave=True))
    if nombre == "ding":
        return _sumar(_tono(1568, 0.35, "seno", 0.3, 9), _tono(2093, 0.35, "seno", 0.15, 11))
    if nombre == "whoosh":
        r = _ruido(0.35, vol=0.22, caida=3, grave=True)
        return r * np.sin(np.linspace(0, np.pi, r.size)).astype(np.float32)
    if nombre == "fanfarria":
        notas = [523, 659, 784, 1047]
        return np.concatenate([_tono(f, 0.14 if i < 3 else 0.5, vol=0.22, caida=3) for i, f in enumerate(notas)])
    if nombre == "sello":
        return _sumar(_barrido(220, 70, 0.18, vol=0.4, caida=14), _ruido(0.08, vol=0.25, caida=40))
    return np.zeros(1, dtype=np.float32)


def pista_efectos(eventos: list[tuple[float, str]], total: float) -> np.ndarray:
    out = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for t, n in eventos:
        e = efecto(n)
        a = int(t * SR)
        if a < out.size:
            out[a:a + e.size] += e[: out.size - a]
    return out[: int(total * SR)]


def musica(total: float, tipo: str) -> np.ndarray:
    """chiptune (arena): arpegio cuadrado a 140 ppm · suave (cartel): pad y pulso electrónico a 110 ppm."""
    n = int(total * SR)
    t = np.arange(n) / SR
    if tipo == "chiptune":
        ppm, acordes = 140, [(220, 277, 330), (196, 247, 294), (175, 220, 262), (196, 247, 294)]
        paso = 60 / ppm / 2
        idx = (t // paso).astype(int)
        compas = (t // (paso * 8)).astype(int) % len(acordes)
        f = np.array([acordes[c][i % 3] * (2 if (i // 3) % 2 else 1) for c, i in zip(compas, idx)], dtype=np.float32)
        onda = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5
        env = np.exp(-6 * (t % paso))
        bajo = np.sign(np.sin(2 * np.pi * np.array([acordes[c][0] / 2 for c in compas]) * t)) * 0.35
        return ((onda * env + bajo * np.exp(-3 * (t % (paso * 2)))) * 0.5).astype(np.float32)
    ppm = 110
    pulso = 60 / ppm
    fs = np.array([110, 110, 98, 130.8])[(t // (pulso * 4)).astype(int) % 4]
    pad = (np.sin(2 * np.pi * fs * t) + 0.5 * np.sin(2 * np.pi * fs * 1.5 * t) + 0.3 * np.sin(2 * np.pi * fs * 2 * t))
    bombo = np.sin(2 * np.pi * 55 * t) * np.exp(-14 * (t % pulso))
    hat = np.random.default_rng(3).standard_normal(n) * np.exp(-60 * ((t + pulso / 2) % pulso)) * 0.15
    return ((pad * 0.25 + bombo * 0.6 + hat) * 0.5).astype(np.float32)


def _escribir_wav(ruta: Path, x: np.ndarray) -> None:
    x = np.clip(x, -1, 1)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ vídeo
def codificar(dibujar_fotograma, total: float, voz: Path, eventos: list[tuple[float, str]], tipo_musica: str,
              salida: Path, musica_db: float = -24) -> Path:
    """dibujar_fotograma(j) → Image RGB 1080×1920. Mezcla voz + efectos + música con la voz por encima."""
    work = salida.parent
    mudo = work / "_video_mudo.mp4"
    n = int(math.ceil(total * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    try:
        for j in range(n):
            p.stdin.write(dibujar_fotograma(j).convert("RGB").tobytes())
    finally:
        p.stdin.close()
        p.wait()
    if p.returncode:
        raise RuntimeError("ffmpeg no pudo codificar los fotogramas")
    sfx, mus = work / "_efectos.wav", work / "_musica.wav"
    _escribir_wav(sfx, pista_efectos(eventos, total))
    _escribir_wav(mus, musica(total, tipo_musica) * 0.6)
    lufs = float(cfg().get("fabrica", {}).get("volumen_lufs", -14))
    fc = (f"[1:a]aresample=48000,apad,atrim=0:{total:.3f},asplit=2[voz][sc];"
          f"[2:a]aresample=48000,volume=-4dB[fx];"
          f"[3:a]aresample=48000,volume={musica_db}dB[mu];"
          f"[mu][sc]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=400[duck];"
          f"[voz][fx][duck]amix=inputs=3:duration=first:normalize=0,"
          f"afade=t=out:st={max(0, total - 0.5):.2f}:d=0.5,loudnorm=I={lufs}:TP=-1:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(voz), "-i", str(sfx), "-i", str(mus),
                    "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", str(salida)], check=True)
    for f in (mudo, sfx, mus):
        f.unlink(missing_ok=True)
    return salida
