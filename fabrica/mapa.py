"""Mapa ilustrativo de Leonida dibujado por código (formato «mapa»).

GTA 6 transcurre en Leonida, un estado inspirado en Florida. Este mapa es un DIBUJO PROPIO a partir del contorno real
de Florida (geografía, no material de Rockstar): sirve para situar las zonas que nombra el guion. No es el mapa del
juego y en pantalla se dice («MAPA ILUSTRATIVO»). Las posiciones de las zonas son aproximadas.

vista(lon, lat, zoom, w, h, pines, activo, caida) → imagen; la escena del vídeo anima el zoom de un lugar al siguiente.
"""
from __future__ import annotations

import math
import unicodedata
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from . import estilo as E

# Contorno aproximado de Florida (lon, lat), de la frontera NO del panhandle en el sentido de las agujas del reloj.
CONTORNO = [
    (-87.6, 31.0), (-86.5, 31.0), (-85.0, 31.0), (-84.86, 30.72), (-83.5, 30.65), (-82.0, 30.57), (-81.45, 30.72),
    (-81.3, 30.0), (-81.0, 29.4), (-80.9, 29.0), (-80.55, 28.4), (-80.6, 28.0), (-80.35, 27.4), (-80.03, 26.8),
    (-80.08, 26.2), (-80.12, 25.8), (-80.35, 25.3), (-80.6, 25.15), (-80.9, 25.13), (-81.15, 25.4), (-81.5, 25.85),
    (-81.8, 26.1), (-82.1, 26.6), (-82.25, 26.95), (-82.65, 27.4), (-82.8, 28.0), (-82.65, 28.6), (-82.8, 29.1),
    (-83.2, 29.4), (-83.7, 29.9), (-84.0, 30.1), (-84.4, 29.95), (-85.0, 29.65), (-85.4, 29.7), (-85.6, 30.1),
    (-86.2, 30.4), (-87.2, 30.35), (-87.6, 30.3),
]
CAYOS = [(-80.4, 25.15), (-80.6, 24.95), (-80.85, 24.8), (-81.1, 24.7), (-81.4, 24.62), (-81.78, 24.55)]
LAGO = [(-80.95, 27.2), (-80.65, 27.05), (-80.7, 26.75), (-80.95, 26.7), (-81.1, 26.95)]

# Zonas conocidas de Leonida → punto aproximado (ilustrativo) sobre el contorno de Florida.
ZONAS = {
    "vice city": (-80.2, 25.78),
    "leonida keys": (-81.0, 24.74),
    "grassrivers": (-81.2, 25.95),
    "ambrosia": (-80.95, 26.6),
    "port gellhorn": (-85.66, 30.18),
    "mount kalaga": (-82.4, 30.35),
}
LON0, LON1, LAT0, LAT1 = -87.9, -79.6, 24.3, 31.3
COSLAT = math.cos(math.radians(27.5))
ESCALA = 330            # píxeles por grado (lon corregida) del mapa base
FONDO_MAR = (10, 18, 40, 255)
TIERRA = (24, 54, 70, 255)
COSTA = (25, 211, 218, 255)
NEON = (255, 61, 139, 255)
ZOOM_MAX = 2.8


def _xy(lon: float, lat: float) -> tuple[float, float]:
    return ((lon - LON0) * COSLAT * ESCALA, (LAT1 - lat) * ESCALA)


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").strip()


def punto(lugar: dict) -> tuple[float, float]:
    """(lon, lat) de un lugar del guion: zona conocida, o lon/lat explícitos; si no, el centro de Leonida."""
    if isinstance(lugar.get("lon"), (int, float)) and isinstance(lugar.get("lat"), (int, float)):
        return float(lugar["lon"]), float(lugar["lat"])
    for k in (lugar.get("zona"), lugar.get("nombre")):
        z = _sin_tildes(str(k or ""))
        for nombre, p in ZONAS.items():
            if nombre in z or (z and z in nombre):
                return p
    return (-81.6, 27.6)


@lru_cache(maxsize=1)
def base() -> Image.Image:
    w, h = int((LON1 - LON0) * COSLAT * ESCALA), int((LAT1 - LAT0) * ESCALA)
    img = Image.new("RGBA", (w, h), FONDO_MAR)
    d = ImageDraw.Draw(img)
    for k in range(0, w, 110):                      # rejilla de carta náutica
        d.line((k, 0, k, h), fill=(255, 255, 255, 14), width=2)
    for k in range(0, h, 110):
        d.line((0, k, w, k), fill=(255, 255, 255, 14), width=2)
    poli = [_xy(*p) for p in CONTORNO]
    brillo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(brillo).line(poli + [poli[0]], fill=COSTA, width=26, joint="curve")
    img.alpha_composite(brillo.filter(ImageFilter.GaussianBlur(14)))
    d.polygon(poli, fill=TIERRA)
    d.line(poli + [poli[0]], fill=COSTA, width=7, joint="curve")
    d.polygon([_xy(*p) for p in LAGO], fill=FONDO_MAR, outline=COSTA)
    for lon, lat in CAYOS:
        x, y = _xy(lon, lat)
        d.ellipse((x - 12, y - 7, x + 12, y + 7), fill=TIERRA, outline=COSTA, width=4)
    return img


def vista(lon: float, lat: float, zoom: float, w: int, h: int, pines: list[tuple[str, float, float]] = (),
          activo: int | None = None, caida: float = 1.0) -> Image.Image:
    """Recorte del mapa centrado en (lon, lat). zoom 1 = Leonida entera cabe en w×h. caida 0..1: el pin activo cae."""
    b = base()
    ajuste = min(w / b.width, h / b.height) * zoom   # píxeles de salida por píxel del mapa base
    cx, cy = _xy(lon, lat)
    sw, sh = w / ajuste, h / ajuste
    x0, y0 = cx - sw / 2, cy - sh / 2
    fx, fy = math.floor(x0), math.floor(y0)
    lienzo = Image.new("RGBA", (int(math.ceil(sw)) + 2, int(math.ceil(sh)) + 2), FONDO_MAR)
    lienzo.alpha_composite(b.crop((fx, fy, fx + lienzo.width, fy + lienzo.height)))
    img = lienzo.resize((w, h), Image.BICUBIC, box=(x0 - fx, y0 - fy, x0 - fx + sw, y0 - fy + sh))
    d = ImageDraw.Draw(img)
    f = E.letra(30)
    ocupado: list[tuple] = []

    def libre(c):
        return 0 <= c[0] and c[2] <= w and all(c[2] < o[0] or c[0] > o[2] or c[3] < o[1] or c[1] > o[3] for o in ocupado)

    for i, (nombre, plon, plat) in enumerate(pines):
        px, py = _xy(plon, plat)
        x, y = (px - x0) * ajuste, (py - y0) * ajuste
        if i == activo:
            p = E.rebote(caida)
            if p <= 0:
                continue
            y_pin = y - 90 * (1 - min(1, p))
            r = 26
            d.ellipse((x - 46 * p, y - 16 * p, x + 46 * p, y + 16 * p), outline=NEON[:3] + (160,), width=5)
            d.polygon([(x, y_pin), (x - r * 0.75, y_pin - r * 1.4), (x + r * 0.75, y_pin - r * 1.4)], fill=NEON)
            d.ellipse((x - r, y_pin - r * 2.4, x + r, y_pin - r * 0.4), fill=NEON, outline=E.BLANCO, width=5)
            d.ellipse((x - 9, y_pin - r * 1.4 - 9, x + 9, y_pin - r * 1.4 + 9), fill=E.BLANCO)
        else:
            d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=E.AMARILLO, outline=E.NEGRO, width=4)
            if activo is None and nombre:   # nombre a la derecha, o a la izquierda si choca; si no cabe, sin nombre
                tw = d.textlength(nombre.upper(), font=f)
                for c, anc, tx in (((x + 16, y - 20, x + 22 + tw, y + 20), "lm", x + 18),
                                   ((x - 22 - tw, y - 20, x - 16, y + 20), "rm", x - 18)):
                    if libre(c):
                        ocupado.append(c)
                        d.text((tx, y), nombre.upper(), font=f, fill=E.BLANCO, anchor=anc, stroke_width=4,
                               stroke_fill=E.NEGRO)
                        break
    d.text((16, 12), "MAPA ILUSTRATIVO · LEONIDA (INSPIRADO EN FLORIDA)", font=E.letra(24),
           fill=(255, 255, 255, 170), anchor="la")
    return img


def encuadre(puntos: list[tuple[float, float]], w: int, h: int) -> tuple[float, float, float]:
    """(lon, lat, zoom) que enseña todos los puntos con margen."""
    lons, lats = [p[0] for p in puntos], [p[1] for p in puntos]
    lon, lat = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
    b = base()
    ancho = max(0.8, (max(lons) - min(lons)) * 1.5) * COSLAT * ESCALA
    alto = max(0.8, (max(lats) - min(lats)) * 1.5) * ESCALA
    zoom = min(b.width / ancho, b.height / alto)
    return lon, lat, max(1.0, min(zoom, ZOOM_MAX))
