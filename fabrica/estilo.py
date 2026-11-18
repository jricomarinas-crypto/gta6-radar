"""Estilo «impacto» de los vídeos cortos (a partir de las referencias de Javier, 18-nov-2026).

Kit visual: letra Anton (condensada, gruesa, SIL OFL), amarillo + rojo sobre negro, pastillas dobles («RONDA 1 | SALIDA»),
tarjetas con borde, círculo VS, botones Seguir/Enviar dibujados por nosotros (sin logos de nadie) y un globo con los
contornos de Natural Earth (dominio público). Curvas de animación deterministas: misma entrada → mismo fotograma.

Se copia el estilo, no el material: nada de fotogramas de tráilers ni de otros creadores (AGENTS.md).
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from podcast.render import F_BLACK

ROOT = Path(__file__).resolve().parent.parent
ANTON = ROOT / "assets" / "fonts" / "Anton-Regular.ttf"
MAPA = ROOT / "assets" / "mapas" / "paises.json"
W, H = 1080, 1920

AMARILLO = (255, 212, 0, 255)
ROJO = (229, 32, 46, 255)
BLANCO = (255, 255, 255, 255)
NEGRO = (11, 11, 15, 255)
GRIS = (190, 190, 205, 255)
CIAN = (25, 211, 218, 255)
ROSA_SEGUIR = (254, 44, 85, 255)
OSCURO = (18, 18, 26, 240)

DUR = {"golpe": 0.32, "subir": 0.30, "aparecer": 0.22, "zoom": 0.40}


# ------------------------------------------------------------------ letra y texto
@lru_cache(maxsize=512)
def letra(size: int, ruta: str = str(ANTON)) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(ruta, size)


_D = ImageDraw.Draw(Image.new("RGBA", (1, 1)))


def _partir(texto: str, f, ancho: int) -> list[str]:
    lineas, cur = [], ""
    for w in texto.split():
        t = (cur + " " + w).strip()
        if _D.textlength(t, font=f) <= ancho or not cur:
            cur = t
        else:
            lineas.append(cur)
            cur = w
    if cur:
        lineas.append(cur)
    return lineas


def ajustar(texto: str, ancho: int, lineas: int, tam: int, minimo: int, ruta: str = str(ANTON)):
    """Como render.fit, pero también encoge si una palabra sola no cabe a lo ancho."""
    size = tam
    while True:
        f = letra(size, ruta)
        ls = _partir(texto, f, ancho)
        if (len(ls) <= lineas and all(_D.textlength(ln, font=f) <= ancho for ln in ls)) or size <= minimo:
            return f, ls[:lineas]
        size -= 4


def colores_titulo(n: int) -> list:
    """Las primeras líneas en blanco y la última (la palabra que pega) en amarillo; una sola línea, amarilla."""
    return [AMARILLO] if n == 1 else [BLANCO] * (n - 1) + [AMARILLO]


def bloque(texto: str, ancho: int, lineas: int, tam: int, minimo: int, colores=None, trazo: int = 6,
           interlinea: float = 1.06, ruta: str = str(ANTON), mayus: bool = True) -> Image.Image:
    """Bloque de texto centrado con borde negro, recortado a su contenido. colores: lista (una por línea) o None."""
    f, ls = ajustar(texto.upper() if mayus else texto, ancho, lineas, tam, minimo, ruta)
    cols = colores if colores else colores_titulo(len(ls))
    lh = int(f.size * interlinea)
    img = Image.new("RGBA", (ancho + 4 * trazo, lh * len(ls) + int(f.size * 0.6) + 4 * trazo), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(ls):
        d.text((img.width / 2, 2 * trazo + i * lh), ln, font=f, fill=cols[min(i, len(cols) - 1)], anchor="ma",
               stroke_width=trazo, stroke_fill=(0, 0, 0, 255))
    return img.crop(img.getbbox() or (0, 0, 1, 1))


def pastilla(partes: list[tuple], size: int = 44, max_w: int = 880) -> Image.Image:
    """Pastilla de varios tramos pegados: [(texto, fondo, color), …], p. ej. RONDA 1 (rojo) | SALIDA (blanco)."""
    while True:
        f = letra(size)
        pad = int(size * 0.32)
        anchos = [int(_D.textlength(t.upper(), font=f)) + 2 * pad for t, _, _ in partes]
        if sum(anchos) <= max_w or size <= 24:
            break
        size -= 2
    h = int(size * 1.32)
    img = Image.new("RGBA", (sum(anchos), h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 0
    for (t, fondo, color), w in zip(partes, anchos):
        d.rectangle((x, 0, x + w - 1, h - 1), fill=fondo)
        d.text((x + w / 2, h / 2 + 1), t.upper(), font=f, fill=color, anchor="mm")
        x += w
    return img


def tarjeta(w: int, h: int, borde=AMARILLO, fondo=OSCURO, grosor: int = 6, radio: int = 22) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w - 1, h - 1), radio, fill=fondo, outline=borde, width=grosor)
    return img


def encima(base: Image.Image, im: Image.Image, cx: float, cy: float) -> Image.Image:
    """Pega im centrado en (cx, cy) dentro de base (con recorte si se sale)."""
    _comp(base, im, round(cx - im.width / 2), round(cy - im.height / 2))
    return base


def circulo_vs(d: int = 140) -> Image.Image:
    img = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    dr.ellipse((3, 3, d - 4, d - 4), fill=ROJO, outline=BLANCO, width=max(4, d // 22))
    dr.text((d / 2, d / 2 + 2), "VS", font=letra(int(d * 0.42)), fill=BLANCO, anchor="mm")
    return img


def banda(texto: str, ancho: int = 880, color=ROJO) -> Image.Image:
    """Rótulo rojo con letra blanca (p. ej. «DE 3 A 2 PROTAGONISTAS»)."""
    f, ls = ajustar(texto.upper(), ancho - 48, 2, 60, 34)
    lh = int(f.size * 1.08)
    img = Image.new("RGBA", (int(max(_D.textlength(ln, font=f) for ln in ls)) + 48, lh * len(ls) + 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, img.width - 1, img.height - 1), fill=color)
    for i, ln in enumerate(ls):
        d.text((img.width / 2, 13 + i * lh), ln, font=f, fill=BLANCO, anchor="ma")
    return img


def boton(texto: str, fondo, icono: str | None = None, ancho: int = 440, size: int = 50) -> Image.Image:
    """Botón redondeado de llamada a la acción (dibujo propio, sin logos): icono «mas», «check» o «flecha»."""
    f = letra(size, str(F_BLACK))
    h = int(size * 1.9)
    img = Image.new("RGBA", (ancho, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, ancho - 1, h - 1), 18, fill=fondo, outline=(255, 255, 255, 60), width=2)
    tw = _D.textlength(texto, font=f)
    ic = int(size * 0.62)
    x = (ancho - tw - (ic + 18 if icono else 0)) / 2
    cy = h / 2
    if icono:
        if icono == "mas":
            d.line((x, cy, x + ic, cy), fill=BLANCO, width=9)
            d.line((x + ic / 2, cy - ic / 2, x + ic / 2, cy + ic / 2), fill=BLANCO, width=9)
        elif icono == "check":
            d.line((x, cy, x + ic * 0.38, cy + ic * 0.38, x + ic, cy - ic * 0.45), fill=BLANCO, width=9, joint="curve")
        elif icono == "flecha":
            d.polygon([(x, cy - ic / 2), (x + ic, cy), (x, cy + ic / 2), (x + ic * 0.25, cy)], fill=BLANCO)
        x += ic + 18
    d.text((x, cy), texto, font=f, fill=BLANCO, anchor="lm")
    return img


# ------------------------------------------------------------------ fondos
@lru_cache(maxsize=4)
def _resplandor(alpha: int) -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.hypot((xx - W * 0.48) / 620.0, (yy - H * 0.43) / 820.0)
    glow = np.exp(-dist ** 2 * 1.6)
    vin = np.clip(1.15 - 0.55 * np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)), 0.45, 1.0)
    r = (11 + 95 * glow) * vin
    g = (11 + 12 * glow) * vin
    b = (15 + 16 * glow) * vin
    a = np.full_like(r, alpha)
    return Image.fromarray(np.dstack([r, g, b, a]).clip(0, 255).astype(np.uint8), "RGBA")


def fondo_impacto() -> Image.Image:
    """Fondo negro con brillo rojizo en el centro (para el vídeo sin gameplay)."""
    return _resplandor(255).convert("RGB")


def panel(alpha: int = 228) -> Image.Image:
    """Velo oscuro con el mismo brillo rojizo por encima del vídeo del juego (más alto = se ve menos el juego)."""
    return _resplandor(alpha).copy()


# ------------------------------------------------------------------ curvas de animación
def _clamp(p: float) -> float:
    return 0.0 if p < 0 else 1.0 if p > 1 else p


def suave(p: float) -> float:
    return 1 - (1 - _clamp(p)) ** 3


def en_s(p: float) -> float:
    p = _clamp(p)
    return p * p * (3 - 2 * p)


def rebote(p: float) -> float:
    """easeOutBack: pasa un poco de 1 y vuelve (el «golpe»)."""
    p = _clamp(p)
    c1 = 1.70158
    return 1 + (c1 + 1) * (p - 1) ** 3 + c1 * (p - 1) ** 2


def estado(efecto: str, p: float) -> tuple[float, float, float]:
    """(escala, desplazamiento vertical, opacidad) de un elemento a una fracción p de su animación."""
    if efecto == "golpe":
        return 1.18 - 0.18 * rebote(p), 0.0, min(1.0, _clamp(p) / 0.3)
    if efecto == "zoom":  # visible desde el fotograma 0 (el gancho): solo se asienta
        return 1.10 - 0.10 * suave(p), 0.0, 1.0
    if efecto == "subir":
        return 1.0, 70 * (1 - suave(p)), min(1.0, _clamp(p) / 0.5)
    if efecto == "aparecer":
        return 1.0, 0.0, _clamp(p)
    return 1.0, 0.0, 1.0


def _comp(base: Image.Image, im: Image.Image, x: int, y: int) -> None:
    """alpha_composite con recorte (Pillow no admite coordenadas negativas)."""
    sx, sy = max(0, -x), max(0, -y)
    x, y = max(0, x), max(0, y)
    w, h = min(im.width - sx, base.width - x), min(im.height - sy, base.height - y)
    if w <= 0 or h <= 0:
        return
    if (sx, sy, w, h) != (0, 0, im.width, im.height):
        im = im.crop((sx, sy, sx + w, sy + h))
    base.alpha_composite(im, (x, y))


def pegar(base: Image.Image, el: Image.Image, x: float, y: float, efecto: str, p: float) -> None:
    s, dy, a = estado(efecto, p)
    if a <= 0.004:
        return
    im = el
    if abs(s - 1) > 0.004:
        im = el.resize((max(1, round(el.width * s)), max(1, round(el.height * s))), Image.BILINEAR)
    if a < 0.996:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    cx, cy = x + el.width / 2, y + el.height / 2 + dy
    _comp(base, im, round(cx - im.width / 2), round(cy - im.height / 2))


@lru_cache(maxsize=1)
def _banda_destello() -> Image.Image:
    w = 320
    im = Image.new("RGBA", (w, H + 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in range(w):
        a = int(240 * math.exp(-((x - w / 2) / (w / 4.5)) ** 2))
        c = (255, 236, 120, a) if abs(x - w / 2) < 18 else (255, 212, 0, a)
        d.line([(x, 0), (x, im.height)], fill=c)
    return im.rotate(14, expand=True, resample=Image.BICUBIC)


def destello(base: Image.Image, p: float) -> None:
    """Franja amarilla diagonal que barre la pantalla de izquierda a derecha (cambio de escena)."""
    if p <= 0 or p >= 1:
        return
    b = _banda_destello()
    _comp(base, b, int(-b.width + (W + b.width) * en_s(p)), (H - b.height) // 2)


# ------------------------------------------------------------------ globo (Natural Earth, dominio público)
def _norm(s: str) -> str:
    return re.sub(r"[^a-z ]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()).strip()


ALIAS = {"eeuu": "USA", "ee uu": "USA", "usa": "USA", "estados unidos": "USA", "r dominicana": "DOM",
         "rep dominicana": "DOM", "republica dominicana": "DOM", "reino unido": "GBR", "uk": "GBR",
         "brasil": "BRA", "espana": "ESP", "mexico": "MEX", "peru": "PER", "panama": "PAN"}


@lru_cache(maxsize=1)
def _mapa() -> list[dict]:
    data = json.loads(MAPA.read_text(encoding="utf-8"))
    out = []
    for p in data["paises"]:
        polys = [np.radians(np.array(poly[0], dtype=np.float64)) for poly in p["p"] if poly and len(poly[0]) > 2]
        grande = np.array(max(p["p"], key=lambda poly: len(poly[0]))[0], dtype=np.float64)
        out.append({"iso": p["iso"], "es": _norm(p["es"]), "en": _norm(p["en"]), "polys": polys,
                    "centro": (float(grande[:, 0].mean()), float(grande[:, 1].mean()))})
    return out


def buscar_paises(texto: str) -> list[str]:
    """«Argentina · Chile y Uruguay» → ['ARG', 'CHL', 'URY']. Los que no encuentra, los ignora."""
    isos = []
    for parte in re.split(r"\s*(?:·|,|/|\+|\by\b|\be\b)\s*", texto or ""):
        n = _norm(parte)
        if not n:
            continue
        iso = ALIAS.get(n)
        if not iso:
            for p in _mapa():
                if n in (p["es"], p["en"], p["iso"].lower()):
                    iso = p["iso"]
                    break
        if iso and iso not in isos:
            isos.append(iso)
    return isos


def centro(isos: list[str]) -> tuple[float, float]:
    cs = [p["centro"] for p in _mapa() if p["iso"] in isos]
    if not cs:
        return (-40.0, 15.0)
    return (sum(c[0] for c in cs) / len(cs), sum(c[1] for c in cs) / len(cs))


def _proyectar(arr: np.ndarray, lam0: float, phi0: float, r: float):
    lam, phi = arr[:, 0], arr[:, 1]
    cl = np.cos(lam - lam0)
    cosc = math.sin(phi0) * np.sin(phi) + math.cos(phi0) * np.cos(phi) * cl
    vis = cosc >= 0
    if not vis.any():
        return None
    x = np.cos(phi) * np.sin(lam - lam0)
    y = math.cos(phi0) * np.sin(phi) - math.sin(phi0) * np.cos(phi) * cl
    if not vis.all():  # los puntos de detrás se llevan al borde del disco
        n = np.hypot(x, y)
        n[n == 0] = 1
        x, y = np.where(vis, x, x / n), np.where(vis, y, y / n)
    return x * r, -y * r, vis


MARGEN_GLOBO = 40


@lru_cache(maxsize=4)
def _marco(d: int) -> Image.Image:
    size = d + 2 * MARGEN_GLOBO
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    rr = np.hypot(xx - size / 2, yy - size / 2) / (d / 2)
    dentro = rr <= 1
    glow = np.where(dentro, 0, np.exp(-((rr - 1) * d / 2 / 14) ** 2))
    r = np.where(dentro, 8 + 10 * (1 - rr), 25)
    g = np.where(dentro, 20 + 26 * (1 - rr), 211)
    b = np.where(dentro, 28 + 30 * (1 - rr), 218)
    a = np.where(dentro, 255, 150 * glow)
    img = Image.fromarray(np.dstack([r, g, b, a]).clip(0, 255).astype(np.uint8), "RGBA")
    return img


def globo(lon: float, lat: float, resaltar=frozenset(), d: int = 520, anillo: float = -1.0) -> Image.Image:
    """Globo terráqueo centrado en (lon, lat) con los países de «resaltar» en amarillo.
    anillo ∈ [0, 1]: onda que se expande desde el país (−1 = sin onda)."""
    S = 2
    size = d + 2 * MARGEN_GLOBO
    base = _marco(d).copy()
    capa = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(capa)
    r, c = d * S / 2, size * S / 2
    lam0, phi0 = math.radians(lon), math.radians(lat)
    lineas = [np.radians(np.array([[lg, la] for la in range(-90, 91, 4)], dtype=np.float64)) for lg in range(-180, 180, 30)]
    lineas += [np.radians(np.array([[lg, la] for lg in range(-180, 181, 4)], dtype=np.float64)) for la in range(-60, 61, 30)]
    for ln in lineas:
        pr = _proyectar(ln, lam0, phi0, r)
        if pr is None:
            continue
        x, y, vis = pr
        for i in range(len(x) - 1):
            if vis[i] and vis[i + 1]:
                dr.line((c + x[i], c + y[i], c + x[i + 1], c + y[i + 1]), fill=(25, 211, 218, 45), width=2)
    for pasada in (False, True):
        for p in _mapa():
            if (p["iso"] in resaltar) != pasada:
                continue
            for poly in p["polys"]:
                pr = _proyectar(poly, lam0, phi0, r)
                if pr is None:
                    continue
                x, y, _ = pr
                pts = list(zip((c + x).tolist(), (c + y).tolist()))
                if pasada:
                    dr.polygon(pts, fill=AMARILLO, outline=(255, 246, 190, 255), width=3)
                else:
                    dr.polygon(pts, fill=(30, 62, 72, 255), outline=(25, 211, 218, 150), width=2)
    base.alpha_composite(capa.resize((size, size), Image.LANCZOS))
    dd = ImageDraw.Draw(base)
    m = MARGEN_GLOBO
    dd.ellipse((m, m, m + d, m + d), outline=(25, 211, 218, 220), width=4)
    if resaltar and 0 <= anillo <= 1:
        cx, cy = centro(list(resaltar))
        pr = _proyectar(np.radians(np.array([[cx, cy]], dtype=np.float64)), lam0, phi0, d / 2)
        if pr is not None and pr[2][0]:
            px, py = size / 2 + pr[0][0], size / 2 + pr[1][0]
            rad = 24 + 70 * suave(anillo)
            dd.ellipse((px - rad, py - rad, px + rad, py + rad), outline=(255, 212, 0, int(255 * (1 - anillo))), width=5)
    return base


def lamina(salida: Path) -> Path:
    """Lámina con todas las piezas del kit (para enseñársela a Javier)."""
    img = fondo_impacto().convert("RGBA")
    encima(img, pastilla([("RONDA 1", ROJO, BLANCO), ("SALIDA", BLANCO, NEGRO)]), 500, 260)
    encima(img, bloque("¿Qué cambia de verdad?", 880, 3, 150, 90), 500, 420)
    t1 = tarjeta(410, 300, borde=GRIS)
    encima(t1, bloque("17-sep-2013", 350, 2, 110, 50, [BLANCO]), 205, 160)
    t2 = tarjeta(410, 300)
    encima(t2, bloque("19-nov-2026", 350, 2, 110, 50, [AMARILLO]), 205, 160)
    encima(img, t1, 265, 720)
    encima(img, t2, 735, 720)
    encima(img, circulo_vs(130), 500, 720)
    encima(img, banda("De 3 a 2 protagonistas"), 500, 930)
    encima(img, globo(-102, 23, frozenset(buscar_paises("México")), d=360, anillo=0.4), 300, 1200)
    encima(img, boton("Seguir", ROSA_SEGUIR, "mas", 380), 760, 1100)
    encima(img, boton("Siguiendo", (44, 44, 52, 255), "check", 380), 760, 1230)
    encima(img, boton("ENVIAR", ROJO, "flecha", 380), 760, 1360)
    destello(img, 0.18)
    img.convert("RGB").save(salida, quality=92)
    return salida
