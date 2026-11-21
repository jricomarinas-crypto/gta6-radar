"""Leo y Sofi animados encima del vídeo: comentan lo que se ve, con la boca sincronizada con la voz.

- La boca sigue el volumen real de la voz (audio.wav del montaje), 15 veces por segundo.
- El que escucha mira al que habla, parpadea y reacciona: cejas de duda ante una pregunta, sorpresa ante «!»
  o un veredicto, y se ríe con un «jaja». No se mueve al azar.
- El que habla se ve entero y un poco más grande; el que escucha, algo más pequeño y apagado: siempre se sabe quién habla.
- Solo con las voces de Leo y Sofi (voz sintética): con la voz de Javier no aparecen.

Devuelve una pista (png, duración) para el concat de ffmpeg y la posición donde va, igual que la capa de texto.
"""
from __future__ import annotations

import math
import wave
from array import array
from pathlib import Path

from PIL import Image, ImageEnhance

from podcast.render import rgb
from radar.config import cfg

from . import estilo as E
from .personajes import ALTO, ANCHO, dibujar

FPS = 15
Y = 1030                         # franja entre el contenido y los subtítulos (dentro de la zona segura)
ALTO_FRANJA = 310
ESCALA_HABLA, ESCALA_ESCUCHA = 0.68, 0.58
X_LEO, X_SOFI = 60, 940          # Leo pegado a la izquierda, Sofi a la derecha
QUIEN = {"A": "leo", "B": "sofia"}


def activo(guion: dict) -> bool:
    modo = str(cfg().get("fabrica", {}).get("presentadores", "animados")).lower()
    return modo == "animados" and guion.get("voz") != "propia"


def _envolvente(audio: Path, fps: int = FPS) -> list[float]:
    """Volumen (RMS 0..1) de la voz en cada fotograma."""
    with wave.open(str(audio)) as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        datos = w.readframes(n)
    if sw != 2:
        return []
    m = array("h", datos)
    if ch > 1:
        m = m[::ch]
    paso = max(1, sr // fps)
    out = []
    for i in range(0, len(m), paso):
        trozo = m[i:i + paso]
        out.append(math.sqrt(sum(x * x for x in trozo) / max(1, len(trozo))) / 32768 if trozo else 0.0)
    pico = sorted(out)[int(len(out) * 0.97)] if out else 1.0
    return [min(1.0, v / max(pico, 1e-4)) for v in out]


def _boca(nivel: float, j: int) -> int:
    if nivel < 0.12:
        return 0
    if nivel < 0.35:
        return 1
    return 3 if (nivel > 0.75 and j % 5 == 0) else 2


def _reaccion(texto: str) -> tuple[str, str]:
    """(cejas, pose) del que escucha según lo que dice el otro."""
    t = texto.lower()
    if "jaja" in t or "jeje" in t:
        return "neutra", "rie"
    if "!" in t or any(p in t for p in ("bulo", "verdad", "increíble", "brutal", "confirmado")):
        return "sorpresa", "escucha"
    if t.rstrip().endswith("?"):
        return "duda", "escucha"
    return "neutra", "escucha"


def _parpadea(j: int, semilla: int) -> bool:
    ciclo = int(FPS * (3.1 + semilla * 0.7))
    return (j + semilla * 11) % ciclo in (0, 1)


def _etiqueta(nombre: str, color) -> Image.Image:
    return E.pastilla([(nombre.upper(), color, E.BLANCO)], 30)


def _nombres() -> dict:
    return {QUIEN.get(h["id"], h["id"]): (h["nombre"], rgb(h["color"])) for h in cfg()["podcast"]["presentadores"]}


def _figura(quien: str, habla: bool, estado: dict, etiquetas: dict) -> Image.Image:
    img = dibujar(quien, "contorno", estado["boca"], estado["ojos"], estado["cejas"], estado["mirada"],
                  estado["pose"], estado["inclinacion"])
    if quien == "sofia":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)   # mira hacia el centro, hacia Leo
    esc = ESCALA_HABLA if habla else ESCALA_ESCUCHA
    img = img.resize((int(ANCHO * esc), int(ALTO * esc)), Image.LANCZOS)
    if not habla:
        img = ImageEnhance.Brightness(img).enhance(0.72)
    if habla:  # el nombre, sobre el pecho del que habla
        et = etiquetas[quien]
        img = img.copy()
        img.alpha_composite(et, ((img.width - et.width) // 2, img.height - et.height - 8))
    return img


def _fotograma(estados: dict, habla: str | None, etiquetas: dict) -> Image.Image:
    franja = Image.new("RGBA", (1080, ALTO_FRANJA), (0, 0, 0, 0))
    for quien in ("leo", "sofia"):
        fig = _figura(quien, habla == quien, estados[quien], etiquetas)
        y = ALTO_FRANJA - fig.height - (6 if habla == quien and estados[quien]["boca"] >= 2 else 0)
        x = X_LEO if quien == "leo" else X_SOFI - fig.width
        franja.alpha_composite(fig, (x, y))
    return franja


def pista(guion: dict, lines: list[dict], audio: Path, total: float, workdir: Path) -> tuple[list[tuple[Path, float]], list]:
    """Fotogramas (png, duración) de la franja de 1080×ALTO_FRANJA que va en y=Y, y las cajas de texto (etiquetas)."""
    workdir.mkdir(parents=True, exist_ok=True)
    env = _envolvente(audio)
    nombres = _nombres()
    etiquetas = {q: _etiqueta(n, c) for q, (n, c) in nombres.items()}
    n = int(math.ceil(total * FPS))
    cache: dict[tuple, Path] = {}
    items: list[tuple[Path, float]] = []
    for j in range(n):
        t = j / FPS
        actual = next((ln for ln in lines if ln["start"] - 0.05 <= t <= ln["end"] + 0.05), None)
        previa = next((ln for ln in reversed(lines) if ln["start"] <= t), None)
        habla = QUIEN.get(actual["speaker"]) if actual else None
        ref = actual or previa
        cejas_r, pose_r = _reaccion(ref.get("text", "")) if ref else ("neutra", "escucha")
        estados = {}
        for k, quien in enumerate(("leo", "sofia")):
            mira_centro = 0.8   # las dos figuras quedan mirando hacia el centro (Sofi va en espejo)
            if habla == quien:
                idx = lines.index(actual)
                pose = "senala" if (guion["lineas"][idx].get("item") is not None and idx % 2 == 0) else "habla"
                inclin = (-3, 0, 3, 0)[(j // (FPS // 2)) % 4]
                estados[quien] = {"boca": _boca(env[j] if j < len(env) else 0, j), "ojos": not _parpadea(j, k),
                                  "cejas": "sorpresa" if "!" in actual.get("text", "") else "neutra",
                                  "mirada": 0.0 if (j // FPS) % 3 == 1 else mira_centro, "pose": pose,
                                  "inclinacion": inclin}
            else:
                reacciona = ref is not None and QUIEN.get(ref["speaker"]) != quien
                estados[quien] = {"boca": 0, "ojos": not _parpadea(j, k), "cejas": cejas_r if reacciona else "neutra",
                                  "mirada": mira_centro, "pose": pose_r if reacciona else "escucha",
                                  "inclinacion": 4 if (reacciona and cejas_r == "duda") else 0}
        clave = (habla, tuple(sorted((q, tuple(sorted(e.items()))) for q, e in estados.items())))
        if clave not in cache:
            p = workdir / f"p{len(cache):05d}.png"
            _fotograma(estados, habla, etiquetas).save(p, compress_level=1)
            cache[clave] = p
        ruta = cache[clave]
        if items and items[-1][0] == ruta:
            items[-1] = (ruta, items[-1][1] + 1 / FPS)
        else:
            items.append((ruta, 1 / FPS))
    resto = total - sum(d for _, d in items)
    if items and resto > 0:
        items[-1] = (items[-1][0], items[-1][1] + resto)
    alto_et = max(e.height for e in etiquetas.values())
    ancho = int(ANCHO * ESCALA_HABLA)
    cajas = [[X_LEO, Y + ALTO_FRANJA - alto_et - 8, X_LEO + ancho, Y + ALTO_FRANJA - 8],
             [X_SOFI - ancho, Y + ALTO_FRANJA - alto_et - 8, X_SOFI, Y + ALTO_FRANJA - 8]]
    return items, cajas


def muestra(salida: Path) -> Path:
    """Imagen de prueba con los dos personajes (para elegir diseño en el Estudio)."""
    et = {q: _etiqueta(n, c) for q, (n, c) in _nombres().items()}
    base = {"boca": 2, "ojos": True, "cejas": "neutra", "mirada": 0.8, "pose": "habla", "inclinacion": 0}
    oye = {**base, "boca": 0, "pose": "escucha", "cejas": "duda"}
    img = Image.new("RGBA", (1080, ALTO_FRANJA + 10), (30, 30, 44, 255))
    img.alpha_composite(_fotograma({"leo": base, "sofia": oye}, "leo", et))
    img.convert("RGB").save(salida)
    return salida
