"""Estilo «cartel»: titulares grandes por secciones, tres fondos y un panel con pistas animadas (formato «pistas»).

Escenas (el guion las marca con "visual" o se deducen por orden):
  gancho (oscuro, narrador grande con remate) · consecuencia (crema) · giro (naranja: «SE ARREGLA CON / N / PISTAS») ·
  pista (con "item": panel con lista, línea de tiempo o buscador, insignia 1/N) · resultado (palabra vieja tachada →
  nueva, checks y confeti) · cta («GUÁRDATE / EL VÍDEO» y tarjetas de las pistas) · cierre con el logo, sin voz.
Titular: "en_pantalla" = "LÍNEA 1 / LÍNEA 2". Subtítulo arriba palabra a palabra; *palabra* del guion = en naranja.
Datos: datos.pistas = [{"nombre", "detalle", "estado": CONFIRMADO|FALSO|VIEJO|SIN FUENTE,
                        "widget": lista|linea|buscador, "filas": ["…"]}]; datos.antes / datos.despues / datos.remate.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import estilo as E
from . import kit_corto as K

OSCURO, CREMA, NARANJA = (20, 16, 16, 255), (242, 237, 228, 255), (232, 80, 31, 255)
PANEL, BORDE, BLANCO, NEGRO = (28, 26, 26, 255), (70, 62, 60, 255), (255, 255, 255, 255), (18, 14, 14, 255)
VERDE, ROJO, AMBAR, GRIS = (52, 199, 89, 255), (235, 64, 52, 255), (245, 166, 35, 255), (140, 134, 130, 255)
CHIPS = {"CONFIRMADO": VERDE, "FALSO": ROJO, "FAKE": ROJO, "BULO": ROJO, "VIEJO": GRIS, "SIN FUENTE": AMBAR,
         "RUMOR": AMBAR}
Y_SUB, Y_TIT, PANEL_CAJA = 250, 470, (80, 960, 1000, 1380)
CIERRE = 2.2


def pistas(g: dict) -> list[dict]:
    ps = g.get("pistas") or [{"nombre": x.get("nombre", ""), "detalle": x.get("dato", ""), "estado": "CONFIRMADO",
                              "filas": [s.get("nombre", "") for s in x.get("stats") or []]} for x in g.get("top") or []]
    return [{"nombre": str(p.get("nombre", "")), "detalle": str(p.get("detalle", "") or ""),
             "estado": str(p.get("estado", "CONFIRMADO")).upper(), "widget": p.get("widget") or "lista",
             "filas": [str(f) for f in (p.get("filas") or [])][:4]} for p in ps]


def papeles(g: dict) -> list[str]:
    n, out = len(g["lineas"]), []
    for i, ln in enumerate(g["lineas"]):
        v = ln.get("visual")
        if v in ("gancho", "consecuencia", "giro", "pista", "resultado", "cta"):
            out.append(v)
        elif ln.get("item") is not None:
            out.append("pista")
        elif i == 0:
            out.append("gancho")
        elif i == n - 1:
            out.append("cta")
        elif i == n - 2:
            out.append("resultado")
        elif i == 1:
            out.append("consecuencia")
        elif i == 2:
            out.append("giro")
        else:
            out.append(out[-1] if out else "consecuencia")
    return out


def escenas(g, lines, total_voz):
    pp = papeles(g)
    out = []
    for i, (papel, ln) in enumerate(zip(pp, lines)):
        item = g["lineas"][i].get("item") if papel == "pista" else None
        if out and out[-1]["papel"] == papel and out[-1]["item"] == item:
            continue
        out.append({"papel": papel, "item": item, "t0": 0.0 if not out else ln["start"] - 0.1, "linea": i})
    for k, e in enumerate(out):
        e["t1"] = out[k + 1]["t0"] if k + 1 < len(out) else total_voz
    pista_n = 0
    for k, e in enumerate(out):  # fondo: pistas alternan oscuro y crema
        if e["papel"] == "pista":
            e["fondo"] = "oscuro" if pista_n % 2 == 0 else "crema"
            pista_n += 1
        else:
            e["fondo"] = {"gancho": "oscuro", "consecuencia": "crema", "giro": "naranja", "resultado": "crema",
                          "cta": "oscuro"}[e["papel"]]
    out.append({"papel": "logo", "item": None, "t0": total_voz, "t1": total_voz + CIERRE, "linea": None,
                "fondo": "oscuro"})
    return out


@lru_cache(maxsize=4)
def fondo(tipo: str) -> Image.Image:
    if tipo == "naranja":
        return Image.new("RGBA", (K.W, K.H), NARANJA)
    base = Image.new("RGBA", (K.W, K.H), OSCURO if tipo == "oscuro" else CREMA)
    capa = Image.new("RGBA", (K.W // 4, K.H // 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    if tipo == "oscuro":   # resplandor radial naranja
        d.ellipse((-60, 60, 330, 420), fill=(232, 80, 31, 70))
    else:                  # viñeta suave
        d.rectangle((0, 0, K.W // 4, K.H // 4), outline=(150, 130, 110, 30), width=30)
    capa = capa.filter(ImageFilter.GaussianBlur(50)).resize((K.W, K.H), Image.BICUBIC)
    base.alpha_composite(capa)
    return base


def _tinta(tipo):
    return BLANCO if tipo in ("oscuro", "naranja") else NEGRO


def _titular(img, texto: str, tipo: str, tl: float, y: int = Y_TIT) -> int:
    lineas = [x.strip() for x in (texto or "").split("/") if x.strip()][:2]
    cols = [_tinta(tipo), NEGRO if tipo == "naranja" else NARANJA]
    for k, ln in enumerate(lineas):
        p = K.entre(tl, 0.12 + 0.15 * k, 0.22)
        if p <= 0:
            continue
        b = E.bloque(ln, 920, 1, 170, 80, [cols[k]], trazo=0)
        lienzo = b.copy()
        if p < 1:
            lienzo.putalpha(lienzo.getchannel("A").point(lambda a: int(a * p)))
        E._comp(img, lienzo, 80, int(y + k * 175 + 30 * (1 - E.suave(p))))
    return y + 175 * len(lineas)


def _sub(img, gs, t, tipo) -> list:
    g, k = K.grupo_en(gs, t)
    if not g:
        return []
    f = K.sans(46)
    d = ImageDraw.Draw(img)
    vis = g[: k + 1]
    txt = [w["w"].lower() for w in vis]
    anchos = [d.textlength(x, font=f) for x in txt]
    total = sum(anchos) + 16 * (len(txt) - 1)
    x = K.W / 2 - total / 2
    base = _tinta(tipo)
    acento = NEGRO if tipo == "naranja" else NARANJA
    for w, a, x_ in zip(vis, anchos, txt):
        d.text((x, Y_SUB), x_, font=f, fill=acento if w["clave"] else base)
        x += a + 16
    return [[int(K.W / 2 - total / 2), Y_SUB, int(K.W / 2 + total / 2), Y_SUB + 60]]


def _etiqueta(img, texto, tipo, x=80, y=Y_TIT - 70):
    K.espaciado(ImageDraw.Draw(img), (x, y), texto.upper(), K.mono(30), GRIS if tipo != "naranja" else NEGRO)


def _insignia(img, n, total, tipo):
    d = ImageDraw.Draw(img)
    txt = f"{n}/{total}"
    d.rounded_rectangle((820, 330, 1000, 400), 35, fill=NARANJA)
    d.text((910, 366), txt, font=K.mono(40), fill=BLANCO, anchor="mm")


def _chip(texto: str, col, size: int = 30) -> Image.Image:
    f = K.mono(size)
    w = int(K.ancho_espaciado(texto, f, 0.08)) + 40
    alto = int(size * 1.85)
    im = Image.new("RGBA", (w, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, alto - 1), 10, fill=col[:3] + (45,), outline=col, width=3)
    K.espaciado(d, (20, int(size * 0.33)), texto, f, col, 0.08)
    return im


def _panel(img, tl, p_data, ev, t0) -> None:
    x0, y0, x1, y1 = PANEL_CAJA
    esc = 0.5 + 0.5 * E.suave(K.entre(tl, 0.0, 0.3))
    pan = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(pan)
    d.rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), 14, fill=PANEL, outline=BORDE, width=2)
    K.espaciado(d, (30, 26), p_data["nombre"].upper()[:30], K.mono(28), GRIS)
    chip = _chip(p_data["estado"], CHIPS.get(p_data["estado"], AMBAR))
    if tl > 0.5:
        pan.alpha_composite(chip, (pan.width - chip.width - 24, 18))
        if 0 <= tl - 0.5 < 1 / K.FPS:
            ev.append((t0 + 0.5, "pop"))
    w = p_data["widget"]
    filas = p_data["filas"] or [p_data["detalle"]]
    fs = K.sans(40, False)
    if w == "buscador":
        consulta = p_data["detalle"] or p_data["nombre"]
        n = int(len(consulta) * K.entre(tl, 0.4, 1.0))
        for i in range(n):
            if 0 <= tl - (0.4 + i / max(1, len(consulta))) < 1 / K.FPS:
                ev.append((t0 + tl, "tecla"))
        d.rounded_rectangle((30, 100, pan.width - 30, 170), 35, fill=(45, 42, 42, 255))
        d.ellipse((52, 118, 86, 152), outline=GRIS, width=5)
        d.line((82, 148, 96, 162), fill=GRIS, width=5)
        d.text((112, 116), consulta[:n] + ("|" if int(tl * 3) % 2 else ""), font=fs, fill=BLANCO)
        for i, fila in enumerate(filas[:3]):
            p = K.entre(tl, 1.6 + 0.35 * i, 0.25)
            if p > 0:
                y = 200 + i * 70
                d.text((40 + 40 * (1 - p), y), "→ " + fila[:40], font=K.sans(34, False), fill=(220, 215, 210, int(255 * p)))
    elif w == "linea":
        y = 260
        d.line((50, y, pan.width - 50, y), fill=GRIS, width=6)
        n = max(1, len(filas))
        cursor = 50 + (pan.width - 100) * E.en_s(K.entre(tl, 0.3, max(0.8, 0.5 * n)))
        for i, fila in enumerate(filas):
            x = 50 + (pan.width - 100) * (i + 0.5) / n
            if cursor >= x:
                if 0 <= tl - (0.3 + max(0.8, 0.5 * n) * (i + 0.5) / n) < 1 / K.FPS:
                    ev.append((t0 + tl, "pop"))
                d.polygon([(x, y - 14), (x - 18, y - 50), (x + 18, y - 50)], fill=ROJO)
                d.ellipse((x - 20, y - 78, x + 20, y - 38), fill=ROJO)
                fecha, _, txt = fila.partition("·")
                d.text((x, y + 30), fecha.strip()[:12], font=K.mono(26), fill=BLANCO, anchor="ma")
                d.text((x, y + 70), (txt.strip() or "")[:16], font=K.sans(28, False), fill=GRIS, anchor="ma")
        d.rectangle((cursor - 3, y - 40, cursor + 3, y + 40), fill=NARANJA)
        for k in range(14):  # ondas debajo
            a = 20 * math.sin(tl * 6 + k * 0.7)
            d.line((60 + k * 60, 380 + a, 90 + k * 60, 380 - a), fill=(232, 80, 31, 120), width=4)
    else:  # lista: filas que entran con barra naranja y check verde
        for i, fila in enumerate(filas[:4]):
            a = 0.4 + 0.45 * i
            p = K.entre(tl, a, 0.25)
            if p <= 0:
                continue
            y = 100 + i * 75
            d.text((40 + 30 * (1 - p), y), fila[:34], font=K.sans(36, False), fill=(235, 230, 225, int(255 * p)))
            b = K.entre(tl, a + 0.15, 0.4)
            d.rounded_rectangle((560, y + 14, 560 + 260 * b, y + 34), 10, fill=NARANJA)
            if b >= 1:
                if 0 <= tl - (a + 0.55) < 1 / K.FPS:
                    ev.append((t0 + a + 0.55, "ding"))
                d.line((850, y + 24, 866, y + 40), fill=VERDE, width=8)
                d.line((866, y + 40, 896, y + 6), fill=VERDE, width=8)
    K.pegar(img, pan, (x0 + x1) / 2, (y0 + y1) / 2, esc)


def _narrador(img, guion, lines, env, t, j, e, grande=False):
    gesto = t - e["t0"] < 0.45
    quien = K.narrador(guion)
    habla = any(ln["start"] <= t <= ln["end"] for ln in lines)
    pose = "senala" if gesto else ("habla" if habla else "escucha")
    fig = K.pixel(quien, 420 if grande else 160, K.boca(env, j) if habla else 0, pose, (j % 97) not in (0, 1),
                  espejo=not grande)
    if grande:
        img.alpha_composite(fig, (40, 1700 - fig.height))
    else:
        img.alpha_composite(fig, (1040 - fig.width, 1660 - fig.height))
    return fig


def _remate(img, texto, tl):
    p = E.rebote(K.entre(tl, 0.9, 0.3))
    if p <= 0:
        return
    f = E.letra(70)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d0.textlength(texto.upper(), font=f)) + 60
    b = Image.new("RGBA", (w, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.rounded_rectangle((0, 0, w - 1, 110), 20, fill=BLANCO)
    d.polygon([(40, 105), (90, 105), (30, 148)], fill=BLANCO)
    d.text((w / 2, 56), texto.upper(), font=f, fill=NEGRO, anchor="mm")
    K.pegar(img, b, 470 + w / 2, 1230, max(0.01, p))


def _giro(img, tl, dur, g, ev, t0):
    d = ImageDraw.Draw(img)
    n = int(g.get("numero") or len(pistas(g)) or 3)
    K.espaciado(d, (K.W / 2, 470), "SE ARREGLA CON", K.mono(56), NEGRO, anchor_centro=True)
    pasos = [0.25 + i * min(0.45, (dur - 0.8) / max(1, n)) for i in range(n)]
    actual = 0
    for i, a in enumerate(pasos):
        if tl >= a:
            actual = i + 1
        if 0 <= tl - a < 1 / K.FPS:
            ev.append((t0 + a, "golpe"))
    if actual:
        ultimo = pasos[actual - 1]
        esc = E.rebote(K.entre(tl, ultimo, 0.25))
        num = E.bloque(str(actual), 700, 1, 620, 300, [BLANCO], trazo=0)
        K.pegar(img, num, K.W / 2, 860, max(0.01, esc))
    K.espaciado(d, (K.W / 2, 1150), "PISTAS", K.mono(56), NEGRO, anchor_centro=True)
    for i in range(n):
        x = K.W / 2 + (i - (n - 1) / 2) * 170
        lleno = i < actual
        d.rounded_rectangle((x - 70, 1240, x + 70, 1330), 12, fill=NEGRO if lleno else None, outline=NEGRO, width=5)
        d.text((x, 1285), f"{i + 1:02d}", font=K.mono(40), fill=BLANCO if lleno else NEGRO, anchor="mm")


def _resultado(img, tl, g, ev, t0):
    d = ImageDraw.Draw(img)
    antes = str(g.get("antes") or "A CIEGAS").upper()
    despues = str(g.get("despues") or "CON PRUEBAS").upper()
    b = E.bloque(antes, 900, 1, 140, 70, [GRIS], trazo=0)
    E._comp(img, b, 80, 470)
    p = K.entre(tl, 0.2, 0.35)
    d.line((80, 470 + b.height / 2, 80 + b.width * p, 470 + b.height / 2), fill=ROJO, width=14)
    q = E.rebote(K.entre(tl, 0.6, 0.3))
    if 0 <= tl - 0.6 < 1 / K.FPS:
        ev.append((t0 + 0.6, "golpe"))
    nueva = E.bloque(despues, 920, 2, 190, 90, [NARANJA], trazo=0)
    K.pegar(img, nueva, 80 + nueva.width / 2, 700 + nueva.height / 2, max(0.01, q))
    for i in range(3):
        a = 1.0 + 0.25 * i
        if tl >= a:
            if 0 <= tl - a < 1 / K.FPS:
                ev.append((t0 + a, "ding"))
            x = 160 + i * 140
            d.ellipse((x - 50, 1190, x + 50, 1290), fill=VERDE)
            d.line((x - 22, 1240, x - 4, 1260), fill=BLANCO, width=12)
            d.line((x - 4, 1260, x + 26, 1218), fill=BLANCO, width=12)
    if tl > 1.6:  # confeti mínimo
        for k in range(26):
            s = tl - 1.6
            x = (k * 137) % K.W
            y = 300 + ((k * 61) % 300) + s * (220 + (k % 5) * 60)
            d.rectangle((x, y, x + 14, y + 22), fill=(NARANJA, VERDE, AMBAR, BLANCO)[k % 4])


def _cta(img, tl, g, ev, t0):
    _titular(img, "GUÁRDATE / EL VÍDEO", "oscuro", tl)
    d = ImageDraw.Draw(img)
    y = 860 - 40 * abs(math.sin(tl * 5)) * (1 if tl < 2 else 0.3)
    d.polygon([(860, y), (960, y), (960, y + 150), (910, y + 110), (860, y + 150)], fill=NARANJA)
    for i, p in enumerate(pistas(g)[:3]):
        a = 0.6 + 0.25 * i
        q = K.entre(tl, a, 0.25)
        if q <= 0:
            continue
        if 0 <= tl - a < 1 / K.FPS:
            ev.append((t0 + a, "pop"))
        yy = 1060 + i * 110
        d.rounded_rectangle((80, yy, 800, yy + 90), 14, fill=PANEL, outline=BORDE, width=2)
        K.espaciado(d, (110, yy + 14), f"{i + 1:02d} · {p['nombre'].upper()[:22]}", K.mono(30), BLANCO)
        d.text((112, yy + 54), "en la descripción", font=K.sans(24, False), fill=GRIS)


def _logo(img, tl):
    d = ImageDraw.Draw(img)
    K.pegar(img, K.logo(400), K.W / 2, 820, max(0.01, E.rebote(K.entre(tl, 0, 0.4))))
    K.espaciado(d, (K.W / 2, 1070), K.marca().upper(), K.mono(52), BLANCO, anchor_centro=True)


def montar(guion: dict, lines: list[dict], audio_voz: Path, workdir: Path) -> tuple[Path, Path]:
    workdir.mkdir(parents=True, exist_ok=True)
    pp = papeles(guion)
    respiro = {i for i, p in enumerate(pp) if p == "resultado"}
    voz = workdir / "voz_cartel.wav"
    lines, total_voz = K.linea_de_tiempo(lines, voz, hueco=0.12, respiro=respiro)
    total = total_voz + CIERRE
    gs = K.grupos(K.palabras(lines, guion), 5)
    env = K.envolvente(voz)
    esc = escenas(guion, lines, total_voz)
    ps = pistas(guion)
    ev: list[tuple[float, str]] = [(e["t0"], "whoosh") for e in esc[1:]]
    cajas: list = []

    def fotograma(j: int) -> Image.Image:
        t = j / K.FPS
        e = next((x for x in esc if x["t0"] <= t < x["t1"]), esc[-1])
        tl, dur = t - e["t0"], e["t1"] - e["t0"]
        tipo = e["fondo"]
        img = fondo(tipo).copy()
        evj = ev if j not in vistos else []
        vistos.add(j)
        papel = e["papel"]
        tit = guion["lineas"][e["linea"]].get("en_pantalla") if e["linea"] is not None else None
        if papel == "gancho":
            y = _titular(img, tit or "ROCKSTAR / NO HABLA", tipo, tl)
            chip = _chip(str(guion.get("chip") or f"{len(ps) or 3} PISTAS"), NARANJA, 48)
            K.pegar(img, chip, 80 + chip.width / 2, y + 70, max(0.01, E.rebote(K.entre(tl, 0.5, 0.3))))
            _narrador(img, guion, lines, env, t, j, e, grande=True)
            _remate(img, str(guion.get("remate") or "OJO AQUÍ"), tl)
        elif papel == "consecuencia":
            _titular(img, tit or "RUMORES / A CIEGAS", tipo, tl)
        elif papel == "giro":
            _giro(img, tl, dur, guion, evj, e["t0"])
        elif papel == "pista":
            i = min(e["item"] or 0, max(0, len(ps) - 1))
            p = ps[i] if ps else {"nombre": "", "detalle": "", "estado": "CONFIRMADO", "widget": "lista", "filas": []}
            _etiqueta(img, f"{i + 1:02d} · {p['nombre']}", tipo)
            _titular(img, tit or p["nombre"], tipo, tl)
            _insignia(img, i + 1, len(ps), tipo)
            _panel(img, tl, p, evj, e["t0"])
        elif papel == "resultado":
            _resultado(img, tl, guion, evj, e["t0"])
        elif papel == "cta":
            _cta(img, tl, guion, evj, e["t0"])
        else:
            _logo(img, tl)
        if papel not in ("gancho", "logo"):
            _narrador(img, guion, lines, env, t, j, e)
        if papel != "logo":
            c = _sub(img, gs, t, tipo)
            if evj is ev:
                cajas.extend(c)
        return img.convert("RGB")

    vistos: set[int] = set()
    out = workdir / "video.mp4"
    K.codificar(fotograma, total, voz, ev, "suave", out, musica_db=-22)
    beats = sorted({round(e["t0"], 2) for e in esc} | {round(g[0]["t0"], 2) for g in gs})
    planos = [round(b - a, 3) for a, b in zip(beats, beats[1:] + [total])]
    out.with_suffix(".montaje.json").write_text(json.dumps({
        "primer_fotograma": "gancho", "planos_s": planos, "cajas": [list(c) for c in {tuple(c) for c in cajas}],
        "segura": [60, 210, 940, 1440], "fondo": "cartel", "presentadores": True, "estilo": "cartel"},
        ensure_ascii=False), encoding="utf-8")
    portada = workdir / "portada.jpg"
    fotograma(int(1.2 * K.FPS)).save(portada, quality=92)
    return out, portada
