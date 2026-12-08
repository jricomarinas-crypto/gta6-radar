"""Capa animada del estilo «impacto»: dibuja la capa de texto y gráficos a 30 fotogramas por segundo.

Solo se guardan como imagen los fotogramas que se mueven (entradas, destello, globo, cambio de botón); los quietos
se guardan una vez con su duración. El resultado es una lista (png, duración) para el concat de ffmpeg, igual que
los fotogramas fijos del estilo clásico, así que el resto del montaje (fondo, subtítulos, audio) no cambia.

Plantillas por variante del guion:
  comparacion → Rondas VS · lista_pais → Hora por país (globo) · guia → Pasos con tarjetas ·
  verdad_bulo / ultima_hora → tarjeta con el kit nuevo · mapa → mapa ilustrativo de Leonida con zoom y pin ·
  top → fichas con número, foto y barras (coches, motos, helicópteros…). Gancho al principio y cierre con Seguir/Enviar al final.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw

from podcast.render import F_BOLD, STATUS, rgb
from radar.config import cfg

from . import estilo as E

FPS = 30
W, H = E.W, E.H
X0, X1 = 60, 940          # zona segura horizontal (igual que formatos.py)
CX = (X0 + X1) // 2
Y_BARRA, Y_MARCA, Y_PILL, Y_CONT = 212, 226, 270, 340
VEREDICTOS = {"VERDAD": "#22C55E", "BULO": "#EF4444", "A MEDIAS": "#F59E0B", "SIN CONFIRMAR": "#A1A1AA"}


@dataclass
class Pieza:
    img: Image.Image
    x: int
    y: int
    efecto: str
    retraso: float


class Escena:
    """Lo que se ve en un plano. frame(t) dibuja el instante t (segundos desde que empezó esta escena)."""

    def __init__(self, fondo: Image.Image | None = None):
        self.fijo = fondo.copy() if fondo is not None else Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.piezas: list[Pieza] = []
        self.debajo: list[Callable] = []     # dibujos que cambian con t, por debajo de las piezas (globo)
        self.encima: list[Callable] = []     # por encima (destello, cambio de botón)
        self.ventanas: list[tuple[float, float]] = []
        self.cajas: list[list[int]] = []

    def poner(self, img, x, y, efecto="golpe", retraso=0.0, caja=True):
        x, y = int(round(x)), int(round(y))
        self.piezas.append(Pieza(img, x, y, efecto, retraso))
        if caja:
            self.cajas.append([x, y, x + img.width, y + img.height])
        if efecto in E.DUR:
            self.ventanas.append((retraso, retraso + E.DUR[efecto]))
        return y + img.height

    def centrar(self, img, y, efecto="golpe", retraso=0.0, caja=True, cx=CX):
        return self.poner(img, cx - img.width / 2, y, efecto, retraso, caja)

    def frame(self, t: float) -> Image.Image:
        im = self.fijo.copy()
        for fn in self.debajo:
            fn(im, t)
        for p in self.piezas:
            dur = E.DUR.get(p.efecto, 1.0)
            E.pegar(im, p.img, p.x, p.y, p.efecto, (t - p.retraso) / dur)
        for fn in self.encima:
            fn(im, t)
        return im

    def se_mueve(self, t: float) -> bool:
        return any(a <= t < b + 1 / FPS for a, b in self.ventanas)


# ------------------------------------------------------------------ piezas comunes
def _cabecera(esc: Escena, guion: dict, paso: int, pasos: int) -> None:
    d = ImageDraw.Draw(esc.fijo)
    d.rectangle((X0, Y_BARRA, X1, Y_BARRA + 5), fill=(255, 255, 255, 50))
    d.rectangle((X0, Y_BARRA, X0 + (X1 - X0) * min(1, paso / max(1, pasos)), Y_BARRA + 5), fill=E.AMARILLO)
    f = E.letra(24, str(F_BOLD))
    marca = cfg()["canal"]["nombre"].upper()
    d.text((X0, Y_MARCA), marca, font=f, fill=(255, 255, 255, 215), stroke_width=2, stroke_fill=(0, 0, 0, 160))
    esc.cajas.append([X0, Y_MARCA, X0 + int(d.textlength(marca, font=f)), Y_MARCA + 30])
    st = (guion.get("etiqueta") or "").upper()
    if st:
        txt = "● " + st
        w = int(d.textlength(txt, font=f))
        d.text((X1, Y_MARCA), txt, font=f, fill=rgb(STATUS.get(st, "#A1A1AA")), anchor="ra", stroke_width=2,
               stroke_fill=(0, 0, 0, 160))
        esc.cajas.append([X1 - w, Y_MARCA, X1, Y_MARCA + 30])


def _pill(esc, izq, der=None, retraso=0.0):
    partes = [(izq, E.ROJO, E.BLANCO)] + ([(der, E.BLANCO, E.NEGRO)] if der else [])
    return esc.centrar(E.pastilla(partes, 44), Y_PILL, "aparecer", retraso)


def _contador(esc, i, n):
    return esc.centrar(E.bloque(f"{i + 1}/{n}", 300, 1, 46, 46, [E.AMARILLO], trazo=4), Y_CONT, "aparecer", 0.05)


def _destello(esc):
    esc.encima.append(lambda im, t: E.destello(im, t / 0.28))
    esc.ventanas.append((0.0, 0.28))


# ------------------------------------------------------------------ gancho y cierre
def _gancho(esc: Escena, guion: dict, primero: bool) -> None:
    gancho = guion.get("gancho") or guion.get("titulo", "")
    ef = "zoom" if primero else "golpe"   # el primer fotograma ya enseña el gancho entero
    partes = re.split(r"\s+VS\.?\s+", gancho, maxsplit=1, flags=re.I)
    if len(partes) == 2:
        a = E.bloque(partes[0], 880, 2, 190, 100, [E.BLANCO], trazo=8)
        vs = E.circulo_vs(170)
        b = E.bloque(partes[1], 880, 2, 190, 100, [E.AMARILLO], trazo=8)
        alto = a.height + vs.height + b.height + 40
        y = 690 - alto // 2
        y = esc.centrar(a, y, ef, 0.0) + 20
        y = esc.centrar(vs, y, "golpe" if not primero else "zoom", 0.12) + 20
        esc.centrar(b, y, ef, 0.2)
        return
    t = E.bloque(gancho, 880, 4, 170, 90, trazo=8)
    esc.centrar(t, 690 - t.height // 2, ef, 0.0)


def _cierre(esc: Escena, guion: dict, texto: str, dur_linea: float) -> None:
    q = E.bloque(texto, 880, 3, 140, 80, trazo=7)
    y = esc.centrar(q, 440, "golpe", 0.0) + 70
    seguir = E.boton("Seguir", E.ROSA_SEGUIR, "mas")
    siguiendo = E.boton("Siguiendo", (44, 44, 52, 255), "check")
    ys = y
    y = esc.centrar(seguir, ys, "golpe", 0.35) + 28
    y = esc.centrar(E.boton("ENVIAR", E.ROJO, "flecha"), y, "subir", 0.6) + 26
    from . import biblioteca
    if any(biblioteca.OFICIAL in Path(p).parents for p in guion.get("_fondos") or []):
        nota = E.bloque("Cuenta de fans · " + biblioteca.CREDITO_OFICIAL, 880, 1, 30, 24, [E.BLANCO], trazo=2,
                        ruta=str(F_BOLD), mayus=False)
        esc.centrar(nota, y, "aparecer", 0.7)
    ts = min(1.5, max(0.8, dur_linea * 0.5))   # «+ Seguir» pasa a «✓ Siguiendo»
    xs = CX - siguiendo.width / 2

    def cambio(im, t):
        if t >= ts:
            E.pegar(im, siguiendo, xs, ys, "golpe", (t - ts) / E.DUR["golpe"])

    esc.encima.insert(0, cambio)
    esc.ventanas.append((ts, ts + E.DUR["golpe"]))


def _titular(esc, texto):
    t = E.bloque(texto, 880, 4, 150, 80, trazo=7)
    esc.centrar(t, 720 - t.height // 2, "golpe")


# ------------------------------------------------------------------ comparación: Rondas VS
def _foto(t: Image.Image, ruta, margen: int = 6) -> None:
    """Llena la tarjeta con la imagen (o un fotograma del clip) y oscurece la parte de abajo para el texto."""
    from . import biblioteca
    w, h = t.width - 2 * margen, t.height - 2 * margen
    foto = biblioteca.miniatura(Path(ruta), w, h).convert("RGBA")
    sombra = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sombra)
    for y in range(h):
        a = 0 if y < h * 0.35 else int(215 * (y - h * 0.35) / (h * 0.65))
        sd.line([(0, y), (w, y)], fill=(5, 5, 10, a))
    foto.alpha_composite(sombra)
    mascara = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, w - 1, h - 1), 16, fill=255)
    t.paste(foto, (margen, margen), mascara)
    borde = t.getpixel((t.width // 2, 2))
    ImageDraw.Draw(t).rounded_rectangle((0, 0, t.width - 1, t.height - 1), 22, outline=borde, width=6)


def _tarjeta_valor(valor, etiqueta, borde, color, w=410, h=470, imagen=None):
    t = E.tarjeta(w, h, borde=borde)
    if imagen:
        _foto(t, imagen)
    E.encima(t, E.pastilla([(etiqueta, borde if borde != E.GRIS else E.BLANCO, E.NEGRO)], 36), w / 2, 52)
    v = E.bloque(str(valor), w - 60, 3, 120 if not imagen else 96, 50, [color], trazo=5)
    E.encima(t, v, w / 2, (h - v.height / 2 - 34) if imagen else (h / 2 + 30))
    return t


def _imagen_linea(guion: dict, ctx: dict):
    f = guion.get("_fondos") or []
    ln = ctx.get("linea", 0)
    return f[ln] if ln < len(f) else None


def _ronda(esc, guion, i, titular, ctx=None):
    filas = guion.get("filas") or []
    fi, n = filas[i], len(filas)
    ca, cb = guion.get("columna_a") or "GTA 5", guion.get("columna_b") or "GTA 6"
    _pill(esc, f"RONDA {i + 1}", str(fi.get("aspecto", "")))
    _contador(esc, i, n)
    foto = _imagen_linea(guion, ctx or {})  # la imagen de GTA 6 de lo que se dice va en la tarjeta de GTA 6
    esc.poner(_tarjeta_valor(fi.get("a", ""), ca, E.GRIS, E.BLANCO), X0, 420, "subir", 0.0)
    esc.poner(_tarjeta_valor(fi.get("b", ""), cb, E.AMARILLO, E.AMARILLO, imagen=foto), X1 - 410, 420, "subir", 0.12)
    vs = E.circulo_vs(130)
    esc.centrar(vs, 655 - vs.height // 2, "golpe", 0.26, caja=False)
    if titular:
        esc.centrar(E.banda(titular), 930, "subir", 0.4)


def _resumen_rondas(esc, guion, titular):
    filas = (guion.get("filas") or [])[:6]
    ca, cb = guion.get("columna_a") or "GTA 5", guion.get("columna_b") or "GTA 6"
    _pill(esc, f"{ca} VS {cb}", f"{len(filas)} RONDAS")
    y = 360
    for i, fi in enumerate(filas):
        fila = E.tarjeta(880, 108, borde=(255, 212, 0, 140), grosor=4, radio=16)
        d = ImageDraw.Draw(fila)
        d.text((34, 54), f"RONDA {i + 1}", font=E.letra(46), fill=E.AMARILLO, anchor="lm")
        d.text((260, 54), str(fi.get("aspecto", "")).upper()[:22], font=E.letra(46), fill=E.BLANCO, anchor="lm")
        d.text((846, 54), "?", font=E.letra(62), fill=E.ROJO, anchor="rm")
        y = esc.poner(fila, X0, y, "subir", 0.08 * i) + 16
    if titular:
        esc.centrar(E.banda(titular), y + 10, "subir", 0.5)


# ------------------------------------------------------------------ lista por país: globo
def _nota_hora(guion):
    nota = (guion.get("nota") or "").strip()
    resto = re.sub(r"^hora\s+(del?\s+)?", "", nota, flags=re.I).strip()
    return resto.upper() or "LOCAL"


def _globo(esc, desde, hacia, isos, d=460, y=370):
    size = d + 2 * E.MARGEN_GLOBO
    x0, y0 = CX - size / 2, y

    def dibujar(im, t):
        p = E.en_s(t / 0.6)
        dl = ((hacia[0] - desde[0] + 180) % 360) - 180
        lon, lat = desde[0] + dl * p, desde[1] + (hacia[1] - desde[1]) * p
        an = (t - 0.6) / 0.5 if t >= 0.6 else -1
        E._comp(im, E.globo(lon, lat, frozenset(isos), d, an if an <= 1 else -1), int(x0), int(y0))

    esc.debajo.append(dibujar)
    if abs(desde[0] - hacia[0]) > 0.5 or abs(desde[1] - hacia[1]) > 0.5:
        esc.ventanas.append((0.0, 1.1))
    else:
        esc.ventanas.append((0.6, 1.1))
    return y + size


def _pais(esc, guion, i, ctx):
    items = guion.get("lista") or []
    it, n = items[i], len(items)
    _pill(esc, "HORA", _nota_hora(guion))
    _contador(esc, i, n)
    isos = E.buscar_paises(it.get("nombre", ""))
    hacia = E.centro(isos)
    desde = ctx.get("globo") or (hacia[0] + 50, hacia[1] - 10)
    ctx["globo"] = hacia
    y = _globo(esc, desde, hacia, isos) + 10
    y = esc.centrar(E.bloque(it.get("nombre", ""), 880, 2, 96, 56, [E.BLANCO], trazo=5), y, "subir", 0.15) + 18
    v = E.bloque(it.get("valor", ""), 700, 1, 110, 60, [E.AMARILLO], trazo=4)
    caja = E.tarjeta(v.width + 70, v.height + 40, borde=E.AMARILLO, grosor=5, radio=14)
    E.encima(caja, v, caja.width / 2, caja.height / 2)
    esc.centrar(caja, y, "golpe", 0.3)


def _resumen_paises(esc, guion, titular, ctx):
    items = guion.get("lista") or []
    isos = [iso for it in items for iso in E.buscar_paises(it.get("nombre", ""))]
    _pill(esc, "HORA", _nota_hora(guion))
    hacia = E.centro(isos[:3] or isos)
    desde = ctx.get("globo") or (hacia[0] + 60, hacia[1])
    ctx["globo"] = hacia
    y = _globo(esc, desde, hacia, isos) + 20
    esc.centrar(E.bloque(titular or f"{len(items)} horas distintas", 880, 2, 110, 60, trazo=6), y, "golpe", 0.3)


# ------------------------------------------------------------------ guía: pasos con tarjetas
def _paso(esc, guion, i, titular, ctx=None):
    pasos = guion.get("pasos") or []
    n = len(pasos)
    _pill(esc, f"PASO {i + 1}", f"{i + 1}/{n}")
    t = E.tarjeta(880, 560)
    foto = _imagen_linea(guion, ctx or {})
    if foto:
        _foto(t, foto)
    ImageDraw.Draw(t).text((36, 10), str(i + 1), font=E.letra(190), fill=E.AMARILLO, stroke_width=6,
                           stroke_fill=(0, 0, 0, 255))
    b = E.bloque(str(pasos[i]), 760, 3 if foto else 4, 88 if foto else 100, 50, [E.BLANCO], trazo=5)
    E.encima(t, b, 440, (560 - b.height / 2 - 34) if foto else 340)
    y = esc.centrar(t, 380, "golpe") + 30
    if titular:
        esc.centrar(E.banda(titular), y, "subir", 0.35)


def _resumen_pasos(esc, guion, titular):
    pasos = (guion.get("pasos") or [])[:6]
    _pill(esc, "PASO A PASO", f"{len(pasos)} PASOS")
    for i, p in enumerate(pasos):
        col, fila = i % 2, i // 2
        t = E.tarjeta(430, 230, grosor=5, radio=16)
        ImageDraw.Draw(t).text((22, 4), str(i + 1), font=E.letra(96), fill=E.AMARILLO, stroke_width=4,
                               stroke_fill=(0, 0, 0, 255))
        E.encima(t, E.bloque(str(p), 380, 2, 54, 34, [E.BLANCO], trazo=3), 215, 160)
        esc.poner(t, X0 + col * 450, 370 + fila * 250, "subir", 0.08 * i)
    if titular:
        esc.centrar(E.banda(titular), 370 + ((len(pasos) + 1) // 2) * 250 + 10, "subir", 0.5)


# ------------------------------------------------------------------ verdad o bulo · última hora
def _verdad(esc, guion, revelado, nuevo_revelado, titular):
    _pill(esc, "¿VERDAD", "O BULO?")
    t = E.tarjeta(880, 520, borde=E.BLANCO)
    E.encima(t, E.bloque(f"«{guion.get('afirmacion', '')}»", 800, 5, 92, 50, [E.BLANCO], trazo=4), 440, 240)
    fuente = (guion.get("fuente") or "").strip()
    if fuente:
        ImageDraw.Draw(t).text((440, 480), "Fuente: " + fuente, font=E.letra(28, str(F_BOLD)), fill=E.GRIS, anchor="mm")
    y = esc.centrar(t, 370, "golpe") + 40
    if revelado:
        v = (guion.get("veredicto") or "SIN CONFIRMAR").upper()
        col = rgb(VEREDICTOS.get(v, "#A1A1AA"))
        sello = Image.new("RGBA", (760, 220), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sello)
        sd.rounded_rectangle((8, 8, 752, 212), 24, fill=col[:3] + (60,), outline=col, width=10)
        f, ls = E.ajustar(v, 660, 1, 140, 60)
        sd.text((380, 112), ls[0], font=f, fill=col, anchor="mm")
        sello = sello.rotate(-8, resample=Image.BICUBIC, expand=True)
        esc.centrar(sello, y, "golpe" if nuevo_revelado else "fijo")
    elif titular:
        esc.centrar(E.banda(titular), y, "subir", 0.35)


def _ultima_hora(esc, guion, titular):
    _pill(esc, "ÚLTIMA HORA", guion.get("hora") or "")
    t = E.tarjeta(880, 620, borde=E.ROJO)
    E.encima(t, E.bloque(guion.get("titular", ""), 800, 4, 110, 60, [E.BLANCO], trazo=4), 440, 220)
    det = (guion.get("detalle") or "").strip()
    if det:
        E.encima(t, E.bloque(det, 780, 3, 44, 30, [E.GRIS], trazo=0, ruta=str(F_BOLD), mayus=False), 440, 470)
    fuente = (guion.get("fuente") or "").strip()
    if fuente:
        ImageDraw.Draw(t).text((440, 585), "Fuente: " + fuente, font=E.letra(28, str(F_BOLD)), fill=E.GRIS, anchor="mm")
    y = esc.centrar(t, 370, "golpe") + 30
    if titular:
        esc.centrar(E.banda(titular), y, "subir", 0.35)


# ------------------------------------------------------------------ mapa de Leonida: zoom y pin
MAPA_W, MAPA_H, MAPA_Y = 880, 620, 370


def _marco_mapa(img: Image.Image) -> Image.Image:
    t = Image.new("RGBA", (MAPA_W, MAPA_H), (0, 0, 0, 0))
    mascara = Image.new("L", (MAPA_W, MAPA_H), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, MAPA_W - 1, MAPA_H - 1), 22, fill=255)
    t.paste(img, (0, 0), mascara)
    ImageDraw.Draw(t).rounded_rectangle((0, 0, MAPA_W - 1, MAPA_H - 1), 22, outline=E.AMARILLO, width=6)
    return t


def _pie_mapa(nombre: str, dato: str) -> Image.Image:
    """Nombre y dato sobre un degradado oscuro, en la parte de abajo del mapa."""
    pie = Image.new("RGBA", (MAPA_W, 210), (0, 0, 0, 0))
    d = ImageDraw.Draw(pie)
    for y in range(210):
        d.line([(0, y), (MAPA_W, y)], fill=(5, 5, 12, int(230 * min(1, y / 120))))
    n = E.bloque(nombre, 800, 1, 96, 56, [E.AMARILLO], trazo=5)
    E.encima(pie, n, MAPA_W / 2, 92)
    if dato:
        E.encima(pie, E.bloque(dato, 800, 1, 44, 28, [E.BLANCO], trazo=3, ruta=str(F_BOLD), mayus=False), MAPA_W / 2, 165)
    return pie


def _vista_animada(esc, desde, hacia, pines, activo, con_pie=None):
    """Dibuja el mapa moviéndose de «desde» a «hacia» (lon, lat, zoom) en 0,7 s; el pin cae al final."""
    from . import mapa
    x0 = CX - MAPA_W // 2

    def dibujar(im, t):
        p = E.en_s(t / 0.7)
        lon = desde[0] + (hacia[0] - desde[0]) * p
        lat = desde[1] + (hacia[1] - desde[1]) * p
        zoom = desde[2] * (hacia[2] / desde[2]) ** p          # zoom exponencial: se ve natural
        vista = mapa.vista(lon, lat, zoom, MAPA_W, MAPA_H, pines, activo, (t - 0.55) / 0.4)
        if con_pie is not None:
            vista.alpha_composite(con_pie, (0, MAPA_H - con_pie.height))
        E._comp(im, _marco_mapa(vista), x0, MAPA_Y)

    esc.debajo.append(dibujar)
    esc.ventanas.append((0.0, 1.0))
    esc.cajas.append([x0, MAPA_Y, x0 + MAPA_W, MAPA_Y + MAPA_H])


def _pines(guion):
    from . import mapa
    return [(lu.get("nombre", ""), *mapa.punto(lu)) for lu in guion.get("lugares") or []]


def _lugar(esc, guion, i, ctx):
    from . import mapa
    lugares = guion.get("lugares") or []
    lu, n = lugares[i], len(lugares)
    _pill(esc, "MAPA", f"{i + 1}/{n}")
    pines = _pines(guion)
    hacia = (pines[i][1], pines[i][2], 2.4)
    desde = ctx.get("mapa") or mapa.encuadre([(p[1], p[2]) for p in pines], MAPA_W, MAPA_H)
    ctx["mapa"] = hacia
    _vista_animada(esc, desde, hacia, pines, i, _pie_mapa(lu.get("nombre", ""), str(lu.get("dato", "") or "")))


def _resumen_mapa(esc, guion, titular, ctx):
    from . import mapa
    pines = _pines(guion)
    _pill(esc, "MAPA", f"{len(pines)} ZONAS")
    hacia = mapa.encuadre([(p[1], p[2]) for p in pines], MAPA_W, MAPA_H)
    desde = ctx.get("mapa") or (hacia[0], hacia[1], hacia[2] * 0.8)
    ctx["mapa"] = hacia
    _vista_animada(esc, desde, hacia, pines, None)
    if titular:
        esc.centrar(E.banda(titular), MAPA_Y + MAPA_H + 16, "subir", 0.5)


# ------------------------------------------------------------------ top: fichas con número, foto y barras
def _puesto(guion, i):
    n = len(guion.get("top") or [])
    return n - i if guion.get("cuenta_atras", True) else i + 1


def _barras(esc, stats, x, y, ancho):
    """Barras de 0 a 10 que se llenan al entrar (máximo 3)."""
    f = E.letra(36)
    filas = []
    for k, st in enumerate(stats[:3]):
        filas.append((str(st.get("nombre", "")).upper(), max(0.0, min(10.0, float(st.get("valor", 0)))), y + k * 62))

    def dibujar(im, t):
        d = ImageDraw.Draw(im)
        for k, (nombre, valor, yy) in enumerate(filas):
            p = E.suave((t - 0.35 - 0.1 * k) / 0.6)
            d.text((x, yy + 20), nombre, font=f, fill=E.BLANCO, anchor="lm", stroke_width=3, stroke_fill=E.NEGRO)
            bx = x + 300
            d.rounded_rectangle((bx, yy + 4, x + ancho, yy + 36), 10, fill=(255, 255, 255, 40))
            if p > 0:
                d.rounded_rectangle((bx, yy + 4, bx + max(20, (x + ancho - bx) * valor / 10 * p), yy + 36), 10,
                                    fill=E.AMARILLO)
            d.text((x + ancho - 10, yy + 20), f"{valor * p:.0f}/10" if p > 0 else "", font=E.letra(28), fill=E.NEGRO,
                   anchor="rm")

    if filas:
        esc.encima.append(dibujar)
        esc.ventanas.append((0.35, 1.25))
        esc.cajas.append([x, y, x + ancho, y + 62 * len(filas)])


def _top_item(esc, guion, i, titular, ctx=None):
    items = guion.get("top") or []
    it, n = items[i], len(items)
    _pill(esc, f"TOP {n}", str(it.get("categoria", "") or cfg().get("canal", {}).get("etiqueta") or "GTA 6"))
    stats = it.get("stats") or []
    alto = 640
    t = E.tarjeta(880, alto)
    foto = _imagen_linea(guion, ctx or {})
    if foto:
        _foto(t, foto)
    d = ImageDraw.Draw(t)
    d.text((34, 6), f"#{_puesto(guion, i)}", font=E.letra(180), fill=E.AMARILLO, stroke_width=7,
           stroke_fill=(0, 0, 0, 255))
    ns = min(3, len(stats))
    barras_y = alto - 36 - 62 * ns                       # de abajo arriba: barras, dato, nombre
    dato_c = barras_y - 30
    nb = E.bloque(str(it.get("nombre", "")), 800, 1, 100, 56, [E.BLANCO], trazo=6)
    if it.get("dato"):
        E.encima(t, E.bloque(str(it["dato"]), 800, 1, 40, 26, [E.GRIS], trazo=3, ruta=str(F_BOLD), mayus=False),
                 440, dato_c)
    E.encima(t, nb, 440, (dato_c - 34 if it.get("dato") else barras_y - 10) - nb.height / 2)
    y = esc.centrar(t, 370, "golpe")
    _barras(esc, stats, X0 + 40, 370 + barras_y, 800)
    if titular and not stats:
        esc.centrar(E.banda(titular), y + 14, "subir", 0.35)


def _resumen_top(esc, guion, titular):
    items = (guion.get("top") or [])[:6]
    _pill(esc, f"TOP {len(items)}", str((items[0].get("categoria") if items else "") or cfg().get("canal", {}).get("etiqueta") or "GTA 6"))
    y = 360
    orden = sorted(range(len(items)), key=lambda k: _puesto(guion, k))
    for j, k in enumerate(orden):
        fila = E.tarjeta(880, 100, borde=(255, 212, 0, 140), grosor=4, radio=16)
        d = ImageDraw.Draw(fila)
        d.text((34, 50), f"#{_puesto(guion, k)}", font=E.letra(56), fill=E.AMARILLO, anchor="lm")
        d.text((846, 50), "?", font=E.letra(62), fill=E.ROJO, anchor="rm")
        y = esc.poner(fila, X0, y, "subir", 0.08 * j) + 14
    if titular:
        esc.centrar(E.banda(titular), y + 10, "subir", 0.5)


# ------------------------------------------------------------------ escenas y capa
def _clave(guion: dict, pl: dict, linea: int) -> tuple:
    """Lo que define qué se ve. Si no cambia entre planos, la escena sigue (sin volver a animar la entrada)."""
    return (_tipo(guion, pl, linea), pl.get("item"), pl.get("titular"), pl.get("revelado"))


def _tipo(guion: dict, pl: dict, linea: int) -> str:
    lineas = guion.get("lineas") or []
    if linea == len(lineas) - 1 and lineas[linea]["texto"].strip().endswith("?") and linea > 0:
        return "cierre"
    if pl["fase"] == "gancho":
        if linea > 0 and guion["formato"] in ("comparacion", "lista_pais", "guia", "mapa", "top"):
            return "resumen"
        return "gancho"
    return "cuerpo"


def construir(guion: dict, pl: dict, linea: int, paso: int, pasos: int, ctx: dict, velo: bool,
              dur_linea: float, prev_tipo: str | None, nuevo_revelado: bool = False) -> Escena:
    tipo = _tipo(guion, pl, linea)
    if tipo in ("gancho", "cierre"):
        fondo = None
        if velo:
            from .formatos import _velo
            fondo = _velo()
    else:
        # con tarjeta de imagen (rondas, pasos) el fondo se oscurece más; en el resto se ve el juego detrás
        con_tarjeta = pl.get("item") is not None and guion["formato"] in ("comparacion", "guia", "top", "mapa")
        fondo = E.panel(165 if con_tarjeta else 95) if velo else None
    ctx["linea"] = linea
    esc = Escena(fondo)
    _cabecera(esc, guion, paso, pasos)
    f, item, titular = guion["formato"], pl.get("item"), pl.get("titular")
    if tipo == "gancho":
        _gancho(esc, guion, linea == 0)
    elif tipo == "cierre":
        _cierre(esc, guion, titular or guion["lineas"][linea]["texto"], dur_linea)
    elif f == "comparacion":
        if item is not None and item < len(guion.get("filas") or []):
            _ronda(esc, guion, item, titular, ctx)
        elif titular and tipo == "cuerpo":
            _titular(esc, titular)
        else:
            _resumen_rondas(esc, guion, titular)
    elif f == "lista_pais":
        if item is not None and item < len(guion.get("lista") or []):
            _pais(esc, guion, item, ctx)
        elif titular and tipo == "cuerpo":
            _titular(esc, titular)
        else:
            _resumen_paises(esc, guion, titular, ctx)
    elif f == "guia":
        if item is not None and item < len(guion.get("pasos") or []):
            _paso(esc, guion, item, titular, ctx)
        elif titular and tipo == "cuerpo":
            _titular(esc, titular)
        else:
            _resumen_pasos(esc, guion, titular)
    elif f == "mapa":
        if item is not None and item < len(guion.get("lugares") or []):
            _lugar(esc, guion, item, ctx)
        elif titular and tipo == "cuerpo":
            _titular(esc, titular)
        else:
            _resumen_mapa(esc, guion, titular, ctx)
    elif f == "top":
        if item is not None and item < len(guion.get("top") or []):
            _top_item(esc, guion, item, titular, ctx)
        elif titular and tipo == "cuerpo":
            _titular(esc, titular)
        else:
            _resumen_top(esc, guion, titular)
    elif f == "verdad_bulo":
        _verdad(esc, guion, pl.get("revelado"), nuevo_revelado, titular)
    else:
        _ultima_hora(esc, guion, titular)
    if prev_tipo is not None and prev_tipo != tipo and (prev_tipo == "gancho" or tipo == "cierre"):
        _destello(esc)
    return esc


def capa(guion: dict, planos: list[dict], workdir: Path, velo: bool) -> tuple[list[tuple[Path, float]], list]:
    """planos: los de formatos._planos (con «linea»). Devuelve (fotogramas con duración, cajas de texto)."""
    workdir.mkdir(parents=True, exist_ok=True)
    items: list[tuple[Path, float]] = []
    cajas: list = []
    ctx: dict = {}
    dur_linea: dict[int, float] = {}
    for pl in planos:
        dur_linea[pl["linea"]] = dur_linea.get(pl["linea"], 0.0) + pl["dur"]
    acum, n_png = 0.0, 0
    esc, clave, t_ini, prev_tipo, prev_rev = None, None, 0.0, None, False
    for k, pl in enumerate(planos):
        f0 = round(acum * FPS)
        acum += pl["dur"]
        f1 = round(acum * FPS)
        ln = pl["linea"]
        c = _clave(guion, pl, ln)
        if c != clave:
            nuevo_rev = bool(pl.get("revelado")) and not prev_rev
            esc_nueva = construir(guion, pl, ln, k + 1, len(planos), ctx, velo, dur_linea[ln],
                                  clave[0] if clave else None, nuevo_rev)
            esc, clave, t_ini = esc_nueva, c, f0 / FPS
            prev_rev = bool(pl.get("revelado"))
        else:
            # misma escena: solo avanza la barra de progreso (un cambio visual cada ≤ 2,8 s)
            esc = _con_barra(esc, k + 1, len(planos))
        cajas.extend(esc.cajas)
        quieto = None
        for j in range(f0, f1):
            t = j / FPS - t_ini
            if esc.se_mueve(t) or quieto is None:
                p = workdir / f"c{n_png:05d}.png"
                esc.frame(t).save(p, compress_level=1)
                n_png += 1
                items.append((p, 1 / FPS))
                quieto = None if esc.se_mueve(t) else len(items) - 1
            else:
                items[quieto] = (items[quieto][0], items[quieto][1] + 1 / FPS)
        prev_tipo = clave[0]
    del prev_tipo
    return items, cajas


def _con_barra(esc: Escena, paso: int, pasos: int) -> Escena:
    nueva = Escena.__new__(Escena)
    nueva.__dict__.update(esc.__dict__)
    nueva.fijo = esc.fijo.copy()
    d = ImageDraw.Draw(nueva.fijo)
    d.rectangle((X0, Y_BARRA, X0 + (X1 - X0) * min(1, paso / max(1, pasos)), Y_BARRA + 5), fill=E.AMARILLO)
    return nueva
