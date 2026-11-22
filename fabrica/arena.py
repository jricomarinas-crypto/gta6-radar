"""Estilo «arena»: duelo de teorías en pixel art sobre fondo claro (formato «duelo»).

Escenas (el guion las marca con "visual" o se deducen por orden):
  cementerio → filtraciones falsas enterradas (gancho) · multiplica → contador ×2→×100 con rejilla de clones ·
  formato → tarjeta «Duelo de teorías» · ronda (con "item") → marcador, dos tarjetas, tachado y sello ·
  ganador → corona y destellos · cta → «Síguenos» y la palabra para comentar escrita sola · cierre con el logo, sin voz.
Datos: datos.teorias = [{"nombre", "estado": CONFIRMADO|REPORTADO|RUMOR|FAKE, "prueba"}] (2-8).
Subtítulos palabra a palabra (1-3 palabras, mono, píldora oscura) a ~62 % de la altura. Leo o Sofi narra en pixel art.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import estilo as E
from . import kit_corto as K

CLARO, ARENA, TINTA = (247, 245, 240, 255), (232, 201, 143, 255), (20, 20, 20, 255)
ROJO, ORO, PILDORA, GRIS = (229, 32, 46, 255), (245, 197, 66, 255), (43, 43, 43, 255), (189, 189, 189, 255)
SATURADOS = [(255, 61, 139), (25, 211, 218), (255, 212, 0), (124, 77, 255), (0, 200, 83), (255, 109, 0)]
PRIORIDAD = {"CONFIRMADO": 3, "REPORTADO": 2, "RUMOR": 1, "OPINIÓN": 1, "FAKE": 0, "FALSO": 0, "BULO": 0}
Y_SUB = 1190
CIERRE = 2.5


# ------------------------------------------------------------------ datos
def teorias(g: dict) -> list[dict]:
    t = g.get("teorias") or [{"nombre": x.get("nombre", ""), "estado": "RUMOR", "prueba": x.get("dato", "")}
                             for x in g.get("top") or []]
    return [{"nombre": str(x.get("nombre", "")), "estado": str(x.get("estado", "RUMOR")).upper(),
             "prueba": str(x.get("prueba", "") or "")} for x in t]


def rondas(ts: list[dict]) -> list[tuple[int, int, int]]:
    """(a, b, ganadora): la que lleva ventaja se enfrenta a la siguiente; gana la más segura."""
    out, campeona = [], 0
    for b in range(1, len(ts)):
        a = campeona
        gana = b if PRIORIDAD.get(ts[b]["estado"], 1) > PRIORIDAD.get(ts[a]["estado"], 1) else a
        out.append((a, b, gana))
        campeona = gana
    return out


def papeles(g: dict) -> list[str]:
    n = len(g["lineas"])
    out = []
    for i, ln in enumerate(g["lineas"]):
        v = ln.get("visual")
        if v in ("cementerio", "multiplica", "formato", "ronda", "ganador", "cta"):
            out.append(v)
        elif ln.get("item") is not None:
            out.append("ronda")
        elif i == 0:
            out.append("cementerio")
        elif i == n - 1:
            out.append("cta")
        elif i == n - 2:
            out.append("ganador")
        elif i == 1:
            out.append("multiplica")
        elif i == 2:
            out.append("formato")
        else:
            out.append(out[-1] if out else "formato")
    return out


def escenas(g: dict, lines: list[dict], total_voz: float) -> list[dict]:
    pp = papeles(g)
    out = []
    for i, (papel, ln) in enumerate(zip(pp, lines)):
        item = g["lineas"][i].get("item") if papel == "ronda" else None
        if out and out[-1]["papel"] == papel and out[-1]["item"] == item:
            continue
        out.append({"papel": papel, "item": item, "t0": 0.0 if not out else ln["start"] - 0.08, "linea": i})
    for k, e in enumerate(out):
        e["t1"] = out[k + 1]["t0"] if k + 1 < len(out) else total_voz
    out.append({"papel": "logo", "item": None, "t0": total_voz, "t1": total_voz + CIERRE, "linea": None})
    return out


# ------------------------------------------------------------------ piezas de dibujo
def _fondo(tipo: str) -> Image.Image:
    img = Image.new("RGBA", (K.W, K.H), CLARO if tipo == "claro" else ARENA)
    d = ImageDraw.Draw(img)
    if tipo == "playa":  # arena de playa con neón (Vice City, dibujo propio)
        img.paste((255, 160, 120, 255), (0, 0, K.W, 700))
        for k in range(0, 700, 8):
            d.rectangle((0, k, K.W, k + 8), fill=(255, 120 + k // 12, 140 - k // 10, 255))
        d.rectangle((0, 640, K.W, 760), fill=(25, 170, 200, 255))
        for r, col in ((420, (255, 61, 139, 255)), (380, (25, 211, 218, 255))):
            d.arc((540 - r, 700 - r, 540 + r, 700 + r), 180, 360, fill=col, width=12)
        for x in (90, 990):  # palmeras en pixel
            d.rectangle((x - 8, 420, x + 8, 760), fill=(70, 50, 40, 255))
            for a in range(0, 360, 60):
                d.line((x, 420, x + 110 * math.cos(math.radians(a)), 420 + 50 * math.sin(math.radians(a))),
                       fill=(30, 140, 70, 255), width=18)
    grano = Image.new("RGBA", (K.W, K.H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(grano)
    for y in range(0, K.H, 24):  # textura de grano en pixel (muy suave)
        for x in range((y // 24 % 2) * 12, K.W, 48):
            dg.rectangle((x, y, x + 4, y + 4), fill=(0, 0, 0, 14))
    img.alpha_composite(grano)
    return img


def _sub(img: Image.Image, gs, t: float) -> list:
    g, k = K.grupo_en(gs, t)
    if not g:
        return []
    f = K.mono(46)
    vis = g[: k + 1]
    palabras = [w["w"].upper() for w in vis]
    anchos = [K.ancho_espaciado(p, f) for p in palabras]
    hueco = 22
    ancho = sum(anchos) + hueco * (len(palabras) - 1) + 56
    escala = 0.9 + 0.1 * K.entre(t, vis[-1]["t0"], 0.08)
    x0, y0, x1, y1 = K.W / 2 - ancho / 2, Y_SUB - 42, K.W / 2 + ancho / 2, Y_SUB + 42
    capa = Image.new("RGBA", (int(ancho) + 40, 124), (0, 0, 0, 0))
    K.sombra(capa, (20, 10, 20 + ancho, 94), 6, 8, 90)
    d = ImageDraw.Draw(capa)
    d.rounded_rectangle((20, 10, 20 + ancho, 94), 6, fill=PILDORA)
    x = 48
    for i, (p, a) in enumerate(zip(palabras, anchos)):
        K.espaciado(d, (x, 26), p, f, (255, 255, 255, 255) if i == len(palabras) - 1 else GRIS)
        x += a + hueco
    K.pegar(img, capa, K.W / 2, Y_SUB + 10, escala)
    return [[int(x0), int(y0), int(x1), int(y1)]]


def _tarjeta(t: dict, ancho: int = 440, alto: int = 400, apagada: float = 0.0) -> Image.Image:
    """Tarjeta blanca tipo publicación (sin marcas ni @ reales)."""
    im = Image.new("RGBA", (ancho + 30, alto + 30), (0, 0, 0, 0))
    K.sombra(im, (6, 6, ancho + 6, alto + 6), 18, 12, 60)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, ancho + 6, alto + 6), 18, fill=(255, 255, 255, 255))
    d.ellipse((30, 30, 96, 96), fill=(230, 230, 236, 255))
    d.text((63, 63), "?", font=E.letra(44), fill=(120, 120, 130, 255), anchor="mm")
    d.text((112, 38), "TEORÍA", font=K.mono(26), fill=(120, 120, 130, 255))
    d.text((112, 68), "hace 2 días", font=K.sans(24, False), fill=(160, 160, 170, 255))
    nombre = E.bloque(t["nombre"], ancho - 50, 3, 66, 36, [TINTA], trazo=0)
    E.encima(im, nombre, 6 + ancho / 2, 120 + nombre.height / 2 + 10)
    if t["prueba"]:
        pr = E.bloque(t["prueba"], ancho - 60, 3, 32, 22, [(90, 90, 100, 255)], trazo=0, ruta=str(K.F_BOLD), mayus=False)
        E.encima(im, pr, 6 + ancho / 2, alto - pr.height / 2 - 30)
    if apagada > 0:
        gris = im.convert("LA").convert("RGBA")
        im = Image.blend(im, gris, min(1.0, apagada))
    return im


def _sello(texto: str, col, rot: float = -12) -> Image.Image:
    f = E.letra(96)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d0.textlength(texto, font=f)) + 60
    im = Image.new("RGBA", (w, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w - 4, 146), 14, outline=col, width=10)
    d.text((w / 2, 78), texto, font=f, fill=col, anchor="mm")
    return im.rotate(rot, resample=Image.BICUBIC, expand=True)


def _icono(col, k: int) -> Image.Image:
    """Clon: pin de mapa en pixel de un color saturado (icono propio de Punto de Control)."""
    im = Image.new("RGBA", (16, 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((2, 1, 14, 13), fill=col + (255,))
    d.polygon([(4, 10), (12, 10), (8, 19)], fill=col + (255,))
    d.rectangle((6, 5, 9, 8), fill=(255, 255, 255, 255))
    return im.resize((16 * k, 20 * k), Image.NEAREST)


def _corona(lado: int) -> Image.Image:
    im = Image.new("RGBA", (16, 11), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 10), (0, 2), (4, 6), (8, 0), (12, 6), (16, 2), (16, 10)], fill=ORO)
    for x in (3, 8, 13):
        d.point((x, 8), fill=ROJO)
    return im.resize((lado, int(lado * 11 / 16)), Image.NEAREST)


def _destello(d: ImageDraw.ImageDraw, x, y, r, col=ORO):
    d.polygon([(x, y - r), (x + r * 0.25, y - r * 0.25), (x + r, y), (x + r * 0.25, y + r * 0.25),
               (x, y + r), (x - r * 0.25, y + r * 0.25), (x - r, y), (x - r * 0.25, y - r * 0.25)], fill=col)


def _marcador(img, izq: str, der: str, t: float):
    p = E.rebote(K.entre(t, 0, 0.3))
    caja = Image.new("RGBA", (880, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(caja)
    d.rounded_rectangle((0, 0, 879, 129), 16, fill=(12, 12, 12, 255), outline=ORO, width=6)
    f = K.mono(44)
    K.espaciado(d, (40, 40), izq, f, ORO)
    w = K.ancho_espaciado(der, f)
    K.espaciado(d, (840 - w, 40), der, f, ORO)
    K.pegar(img, caja, K.W / 2, 330, max(0.01, p))


def _nube(d: ImageDraw.ImageDraw, t: float, cx=540, cy=690):
    for k in range(14):
        a = k * 2 * math.pi / 14 + t * 6
        r = 120 + 40 * math.sin(t * 20 + k)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.7
        rr = 70 + 20 * math.sin(k + t * 15)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(225, 220, 210, 255), outline=(60, 60, 60, 255), width=6)
    for k in range(5):  # estrellitas de golpe
        _destello(d, cx + 200 * math.cos(k * 1.3 + t * 9), cy + 140 * math.sin(k * 1.7 + t * 7), 26, (255, 255, 255, 255))


# ------------------------------------------------------------------ escenas
def _cementerio(img, tl, dur, g, ev, t0):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 980, K.W, K.H), fill=(205, 170, 110, 255))
    K.espaciado(d, (K.W / 2, 290), "CEMENTERIO DE FILTRACIONES", K.mono(40), TINTA, anchor_centro=True)
    ts = teorias(g)[:4] or [{"nombre": "Filtración", "estado": "FAKE", "prueba": ""}]
    n = len(ts)
    for i, t in enumerate(ts):
        a = 0.15 + i * min(0.5, dur / (n * 2.2))
        p = K.entre(tl, a, 0.25)
        if p <= 0:
            continue
        if 0 <= tl - (a) < 1 / K.FPS:
            ev.append((t0 + a, "pop"))
        x = 170 + i * (740 / max(1, n - 1)) if n > 1 else 540
        lapida = Image.new("RGBA", (220, 300), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lapida)
        dl.rounded_rectangle((10, 10, 210, 290), 90, fill=(150, 150, 160, 255), outline=(60, 60, 70, 255), width=8)
        dl.rectangle((10, 150, 210, 290), fill=(150, 150, 160, 255), outline=(60, 60, 70, 255), width=8)
        dl.rectangle((18, 140, 202, 160), fill=(150, 150, 160, 255))
        dl.text((110, 80), "RIP", font=E.letra(56), fill=(60, 60, 70, 255), anchor="mm")
        nb = E.bloque(t["nombre"], 170, 3, 34, 20, [(40, 40, 50, 255)], trazo=0)
        E.encima(lapida, nb, 110, 200)
        K.pegar(img, lapida, x, 1000 - 150 * E.suave(p), 1.0)
        s = K.entre(tl, a + 0.45, 0.18)
        if s > 0 and t["estado"] in ("FAKE", "FALSO", "BULO", "RUMOR"):
            if 0 <= tl - (a + 0.45) < 1 / K.FPS:
                ev.append((t0 + a + 0.45, "sello"))
            K.pegar(img, _sello("FAKE" if t["estado"] != "RUMOR" else "RUMOR", ROJO), x, 860, (1.6 - 0.6 * s) * 0.55, s)


def _multiplica(img, tl, dur, ev, t0):
    pasos = [2, 4, 8, 16, 32, 64, 100]
    tiempos = [0.1 + i * (dur - 0.5) / len(pasos) for i in range(len(pasos))]
    n = 1
    for v, a in zip(pasos, tiempos):
        if tl >= a:
            n = v
        if 0 <= tl - (a) < 1 / K.FPS:
            ev += [(t0 + a, "tic"), (t0 + a + 0.03, "pop")]
    d = ImageDraw.Draw(img)
    f = E.letra(250)
    txt = str(n)
    wx = d.textlength("×", font=f)
    wn = d.textlength(txt, font=f)
    rebote = 1 + 0.12 * (1 - K.entre(tl, max(a for a in tiempos if a <= tl) if tl >= tiempos[0] else 0, 0.15))
    capa = Image.new("RGBA", (int(wx + wn) + 20, 320), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    dc.text((0, 0), "×", font=f, fill=ROJO)
    dc.text((wx + 10, 0), txt, font=f, fill=TINTA)
    K.pegar(img, capa, K.W / 2, 440, rebote)
    k = 3
    for i in range(min(n, 100)):
        fila, col = divmod(i, 10)
        ic = _icono(SATURADOS[(i * 7) % len(SATURADOS)], k)
        img.alpha_composite(ic, (int(150 + col * 80), int(640 + fila * 52)))


def _formato(img, tl, ev, t0):
    if tl < 1 / K.FPS:
        ev.append((t0, "whoosh"))
    p = E.rebote(K.entre(tl, 0.05, 0.35))
    card = Image.new("RGBA", (900, 420), (0, 0, 0, 0))
    K.sombra(card, (10, 10, 890, 400), 26, 14, 80)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((10, 10, 890, 400), 26, fill=(12, 12, 12, 255), outline=ORO, width=8)
    d.text((450, 160), "DUELO DE TEORÍAS", font=E.letra(108), fill=ORO, anchor="mm")
    K.espaciado(d, (450, 270), "UNA SECCIÓN DE " + K.marca().upper(), K.mono(30), (255, 255, 255, 255),
                anchor_centro=True)
    K.pegar(img, card, K.W / 2, 840, max(0.01, p))


def _ronda(img, tl, dur, g, item, ev, t0):
    ts = teorias(g)
    rs = rondas(ts) or [(0, 0, 0)]
    a, b, gana = rs[min(item or 0, len(rs) - 1)]
    pierde = b if gana == a else a
    quedan_antes, quedan = len(ts) - (item or 0), len(ts) - (item or 0) - 1
    veredicto = max(0.9, dur * 0.5)
    _marcador(img, f"RONDA {(item or 0) + 1}/{len(rs)}", f"QUEDAN {quedan if tl > veredicto else quedan_antes}", tl)
    d = ImageDraw.Draw(img)
    if tl < 0.5:
        if tl < 1 / K.FPS:
            ev += [(t0, "whoosh"), (t0 + 0.15, "golpe")]
        _nube(d, tl)
        return
    apag = K.entre(tl, veredicto + 0.2, 0.3)
    for idx, cx, rot in ((a, 285, -3), (b, 795, 3)):
        p = E.rebote(K.entre(tl, 0.5 if idx == a else 0.65, 0.3))
        if 0 <= tl - (0.5 if idx == a else 0.65) < 1 / K.FPS:
            ev.append((t0 + (0.5 if idx == a else 0.65), "pop"))
        card = _tarjeta(ts[idx], 440, 420, apag if idx == pierde else 0).rotate(rot, resample=Image.BICUBIC, expand=True)
        K.pegar(img, card, cx, 700, max(0.01, p))
    vs = E.circulo_vs(130)
    K.pegar(img, vs, 540, 700, E.rebote(K.entre(tl, 0.8, 0.3)))
    if tl >= veredicto:
        if 0 <= tl - (veredicto) < 1 / K.FPS:
            ev += [(t0 + veredicto, "sello"), (t0 + veredicto + 0.35, "golpe")]
        xp, xg = (285 if pierde == a else 795), (285 if gana == a else 795)
        p = K.entre(tl, veredicto, 0.3)  # tachado que se dibuja
        d.line((xp - 200, 560, xp - 200 + 400 * p, 560 + 280 * p), fill=ROJO, width=16)
        q = K.entre(tl, veredicto + 0.25, 0.45)  # círculo rojo alrededor de la ganadora
        if q > 0:
            d.arc((xg - 250, 450, xg + 250, 950), -90, -90 + 360 * q, fill=ROJO, width=12)
        s = K.entre(tl, veredicto + 0.35, 0.18)
        if s > 0:
            et = ts[pierde]["estado"] if ts[pierde]["estado"] in ("FAKE", "RUMOR", "BULO") else "FAKE"
            K.pegar(img, _sello(et, ROJO), xp, 700, 1.6 - 0.6 * s, s)
            if ts[gana]["estado"] == "CONFIRMADO":
                K.pegar(img, _sello("CONFIRMADO", (0, 150, 70, 255), 8), xg, 940, (1.6 - 0.6 * s) * 0.6, s)
        if apag > 0.5:  # el eliminado con ojos en X, en gris
            for dx in (-30, 30):
                d.line((xp + dx - 14, 470, xp + dx + 14, 498), fill=(90, 90, 90, 255), width=8)
                d.line((xp + dx - 14, 498, xp + dx + 14, 470), fill=(90, 90, 90, 255), width=8)


def _ganador(img, tl, g, ev, t0):
    ts = teorias(g)
    rs = rondas(ts)
    gana = rs[-1][2] if rs else 0
    if tl < 1 / K.FPS:
        ev.append((t0 + 0.1, "fanfarria"))
    p = E.rebote(K.entre(tl, 0.05, 0.4))
    K.pegar(img, _tarjeta(ts[gana], 560, 480) if ts else Image.new("RGBA", (1, 1)), K.W / 2, 760, max(0.01, p))
    K.pegar(img, _corona(220), K.W / 2, 400 - 20 * math.sin(tl * 6), max(0.01, E.rebote(K.entre(tl, 0.3, 0.3))))
    d = ImageDraw.Draw(img)
    for k in range(10):
        a = k * 0.63 + tl * 1.5
        r = 30 * (0.5 + 0.5 * math.sin(tl * 8 + k * 1.7))
        _destello(d, 540 + 400 * math.cos(a), 760 + 330 * math.sin(a * 1.3), r)
    K.espaciado(d, (K.W / 2, 1050), "GANADORA", K.mono(54), ROJO, anchor_centro=True)


def _cta(img, tl, g, ev, t0):
    d = ImageDraw.Draw(img)
    pil = E.pastilla([("SÍGUENOS", ROJO, (255, 255, 255, 255))], 80)
    K.pegar(img, pil, K.W / 2, 520, max(0.01, E.rebote(K.entre(tl, 0.05, 0.35))))
    palabra = "COMENTA " + str(g.get("cta_palabra") or "LEONIDA").upper()
    n = int(len(palabra) * K.entre(tl, 0.5, 1.2))
    for i in range(n):
        if 0 <= tl - (0.5 + i * 1.2 / len(palabra)) < 1 / K.FPS and palabra[i] != " ":
            ev.append((t0 + tl, "tecla"))
    f = K.mono(64)
    K.espaciado(d, (K.W / 2, 760), palabra[:n] + ("_" if int(tl * 3) % 2 else " "), f, TINTA, anchor_centro=True)
    d.line((140, 860, 140 + 800 * K.entre(tl, 1.7, 0.4), 860), fill=ROJO, width=10)


def _logo(img, tl):
    d = ImageDraw.Draw(img)
    p = E.rebote(K.entre(tl, 0.0, 0.4))
    K.pegar(img, K.logo(420), K.W / 2, 800, max(0.01, p))
    K.espaciado(d, (K.W / 2, 1060), K.marca().upper(), K.mono(52), TINTA, anchor_centro=True)
    K.espaciado(d, (K.W / 2, 1140), "SÍGUENOS", K.mono(40), ROJO, anchor_centro=True)


FONDOS = {"cementerio": "arena", "multiplica": "claro", "formato": "playa", "ronda": "arena", "ganador": "claro",
          "cta": "claro", "logo": "claro"}


def montar(guion: dict, lines: list[dict], audio_voz: Path, workdir: Path) -> tuple[Path, Path]:
    workdir.mkdir(parents=True, exist_ok=True)
    voz = workdir / "voz_arena.wav"
    lines, total_voz = K.linea_de_tiempo(lines, voz, hueco=0.1)
    total = total_voz + CIERRE
    ws = K.palabras(lines, guion)
    gs = K.grupos(ws, 3)
    env = K.envolvente(voz)
    esc = escenas(guion, lines, total_voz)
    fondos = {k: _fondo(v) for k, v in {e["papel"]: FONDOS[e["papel"]] for e in esc}.items()}
    ev: list[tuple[float, str]] = []
    cajas: list = []
    vistos: set[int] = set()

    def fotograma(j: int) -> Image.Image:
        t = j / K.FPS
        e = next((x for x in esc if x["t0"] <= t < x["t1"]), esc[-1])
        tl, dur = t - e["t0"], e["t1"] - e["t0"]
        img = fondos[e["papel"]].copy()
        guardar = j not in vistos
        evj = ev if guardar else []
        vistos.add(j)
        papel = e["papel"]
        if papel == "cementerio":
            _cementerio(img, tl, dur, guion, evj, e["t0"])
        elif papel == "multiplica":
            _multiplica(img, tl, dur, evj, e["t0"])
        elif papel == "formato":
            _formato(img, tl, evj, e["t0"])
        elif papel == "ronda":
            _ronda(img, tl, dur, guion, e["item"], evj, e["t0"])
        elif papel == "ganador":
            _ganador(img, tl, guion, evj, e["t0"])
        elif papel == "cta":
            _cta(img, tl, guion, evj, e["t0"])
        else:
            _logo(img, tl)
        if papel != "logo":
            fig = K.figura(guion, lines, env, t, j, 230, celebra=papel == "ganador")
            img.alpha_composite(fig, (70, 1640 - fig.height))
            c = _sub(img, gs, t)
            if guardar:
                cajas.extend(c)
        return img.convert("RGB")

    out = workdir / "video.mp4"
    # primero se dibujan los fotogramas (y se apuntan los efectos), luego se mezcla el audio
    K.codificar(fotograma, total, voz, ev, "chiptune", out)
    beats = sorted({round(e["t0"], 2) for e in esc} | {round(g[0]["t0"], 2) for g in gs})
    planos = [round(b - a, 3) for a, b in zip(beats, beats[1:] + [total])]
    out.with_suffix(".montaje.json").write_text(json.dumps({
        "primer_fotograma": "gancho", "planos_s": planos, "cajas": [list(c) for c in {tuple(c) for c in cajas}],
        "segura": [60, 210, 940, 1440], "fondo": "arena", "presentadores": True, "estilo": "arena"},
        ensure_ascii=False), encoding="utf-8")
    portada = workdir / "portada.jpg"
    fotograma(int(0.8 * K.FPS)).save(portada, quality=92)
    return out, portada
