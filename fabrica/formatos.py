"""Los 3 formatos de lanzamiento (plan v2, H2): fotogramas verticales 1080×1920 y montaje.

1  Lista por país   → filas «país → valor»; la fila de la que se habla se resalta.
2  Verdad o bulo    → la afirmación y un sello VERDAD / BULO / A MEDIAS que aparece al revelarlo.
11 Última hora      → franja roja «ÚLTIMA HORA» + tarjeta con la etiqueta y la fuente.

Zonas seguras (skill video-viral §5): nada importante a menos de 210 px de arriba (pestañas de TikTok), 480 px de
abajo (descripción), 140 px de la derecha (botones) ni 60 px de la izquierda. Cada caja de texto se anota en
<vídeo>.montaje.json y fabrica/calidad.py comprueba que no invade esas franjas.

Ritmo (§1–2): el primer fotograma enseña SOLO el gancho y la etiqueta; la lista/tabla se revela fila a fila al ritmo
de la voz; ningún plano dura más de 3 s (los largos se parten y avanza la barra de progreso); el fondo siempre se mueve.
"""
from __future__ import annotations

from datetime import datetime
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from podcast import render
from podcast.render import (CYAN, F_BLACK, F_BOLD, F_REG, GOLD, PINK, STATUS, base_background, fit, font, pill, rgb,
                            rounded, text_h)
from radar.config import cfg

W, H = 1080, 1920
X0, X1 = 60, 940                      # zona segura horizontal (60 px a la izquierda, 140 px a la derecha)
SEGURA = (60, 210, 940, 1440)         # x0, y0, x1, y1: fuera de aquí no va texto (TikTok lo tapa)
Y_PILLS, Y_TITULAR = 224, 300         # cabecera por debajo de las pestañas de TikTok
BODY = (X0, 610, X1, 1165)            # zona del contenido de cada formato
Y_HABLANTE = 1180
MAX_PLANO = 2.8                       # segundos máximos sin un cambio visual
_CAJAS: list = []                     # cajas de texto del último fotograma (para el control de calidad)
WAVE = (140, 1468, 800, 60)
VEREDICTOS = {"VERDAD": "#22C55E", "BULO": "#EF4444", "A MEDIAS": "#F59E0B", "SIN CONFIRMAR": "#A1A1AA"}
RED = "#EF4444"
_FONDO = None


def _fondo() -> Image.Image:
    global _FONDO
    if _FONDO is None:
        _FONDO = base_background(W, H, sun_alpha=0.22)
    return _FONDO.copy()


def _caja_txt(box) -> None:
    _CAJAS.append([round(v) for v in box])


def _pills(img, guion: dict) -> None:
    """Marca + etiqueta, por debajo de la franja que tapan las pestañas de TikTok."""
    x = X0
    x0, y0, x, y1 = pill(img, (x, Y_PILLS), cfg()["canal"]["nombre"], font(F_BLACK, 24), (255, 255, 255, 255),
                         (12, 10, 20, 200), pad=(14, 8), outline=(255, 255, 255, 60))
    _caja_txt((x0, y0, x, y1))
    x0, y0, x, y1 = pill(img, (x + 10, Y_PILLS), etiqueta_canal(), font(F_BOLD, 24), (255, 255, 255, 255), rgb(PINK, 210), pad=(14, 8))
    _caja_txt((x0, y0, x, y1))
    st = (guion.get("etiqueta") or "").upper()
    if st:
        col = STATUS.get(st, "#A1A1AA")
        b = pill(img, (x + 10, Y_PILLS), "● " + st, font(F_BOLD, 24), rgb(col), rgb(col, 60), pad=(14, 8), outline=rgb(col, 170))
        _caja_txt(b)


def _progreso(img, paso: int | None, total: int | None) -> None:
    """Barra fina que avanza en cada plano: garantiza un cambio visual cada ≤ 3 s sin distraer."""
    if not paso or not total:
        return
    d = ImageDraw.Draw(img)
    y = Y_PILLS - 14
    d.rounded_rectangle((X0, y, X1, y + 5), 3, fill=(255, 255, 255, 40))
    d.rounded_rectangle((X0, y, X0 + (X1 - X0) * min(1, paso / total), y + 5), 3, fill=rgb(GOLD, 235))


def _cabecera(img, guion: dict, titular: str | None = None) -> None:
    _pills(img, guion)
    d = ImageDraw.Draw(img)
    f, lines = fit(d, (titular or guion.get("gancho") or guion.get("titulo", "")).upper(), F_BLACK, X1 - X0, 3, 92, 58)
    y = Y_TITULAR
    for i, ln in enumerate(lines):
        col = rgb(GOLD) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255, 255)
        d.text((X0, y), ln, font=f, fill=col, stroke_width=5, stroke_fill=(0, 0, 0, 255))
        y += int(text_h(f) * 0.98)
    _caja_txt((X0, Y_TITULAR, X1, y))


def _solo_gancho(img, guion: dict) -> None:
    """Primer fotograma (y hasta que empieza la lista): el gancho grande y la etiqueta. Nada más."""
    _pills(img, guion)
    d = ImageDraw.Draw(img)
    f, lines = fit(d, (guion.get("gancho") or guion.get("titulo", "")).upper(), F_BLACK, X1 - X0, 4, 124, 70)
    alto = len(lines) * int(text_h(f) * 1.0)
    y = int((Y_TITULAR + BODY[3]) / 2 - alto / 2)
    y0 = y
    for i, ln in enumerate(lines):
        col = rgb(GOLD) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255, 255)
        d.text((X0, y), ln, font=f, fill=col, stroke_width=6, stroke_fill=(0, 0, 0, 255))
        y += int(text_h(f) * 1.0)
    _caja_txt((X0, y0, X1, y))


def _hablante(img, speaker: str, voz: str | None = None) -> None:
    if voz == "propia":  # narración de Javier: rótulo neutro, sin Leo ni Sofi
        b = pill(img, (X0, Y_HABLANTE), f"{cfg()['canal']['nombre']} · NARRACIÓN", font(F_BOLD, 26), (255, 255, 255, 255),
                 rgb(PINK, 200), pad=(16, 8))
        _caja_txt(b)
        return
    host = {h["id"]: h for h in cfg()["podcast"]["presentadores"]}[speaker]
    b = pill(img, (X0, Y_HABLANTE), f"{host['nombre'].upper()} · {host['rol']}", font(F_BOLD, 26), (255, 255, 255, 255),
             rgb(host["color"], 200), pad=(16, 8))
    _caja_txt(b)


def _caja(img, box, fill=(12, 12, 22, 215), outline=(255, 255, 255, 34)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rounded(ImageDraw.Draw(layer), box, 28, fill=fill, outline=outline, width=2)
    img.alpha_composite(layer)


# ------------------------------------------------------------------ 1 · lista por país
def _lista(img, guion: dict, activo: int | None, hasta: int | None = None) -> None:
    items = guion.get("lista") or []
    x0, y0, x1, y1 = BODY
    _caja(img, BODY)
    d = ImageDraw.Draw(img)
    nota = (guion.get("nota") or "").strip()      # p. ej. «Hora del centro de México»
    if nota:
        d.text((x0 + 40, y1 - 30), nota, font=font(F_BOLD, 26), fill=(161, 161, 176, 255), anchor="lb")
        y1 -= 50
    n = max(1, len(items))
    pad = 18
    row = min(118, (y1 - y0 - 2 * pad) // n)
    fs = max(34, min(50, int(row * 0.5)))  # legible en el móvil también con 6 filas
    for i, it in enumerate(items):
        if hasta is not None and i > hasta:
            break  # las filas de más abajo todavía no se han dicho
        ry = y0 + pad + i * row
        on = activo == i
        if on:
            _caja(img, (x0 + 14, ry + 4, x1 - 14, ry + row - 4), fill=rgb(CYAN, 60), outline=rgb(CYAN, 200))
            d = ImageDraw.Draw(img)
        a = 255 if on or activo is None else 150
        fn = font(F_BLACK if on else F_BOLD, fs + (4 if on else 0))
        fv = font(F_BLACK, fs + (4 if on else 0))
        cy = ry + row / 2
        nombre = (it.get("nombre") or "")[:22]
        valor = (it.get("valor") or "")[:20]
        d.text((x0 + 40, cy), nombre, font=fn, fill=(255, 255, 255, a), anchor="lm")
        d.text((x1 - 40, cy), valor, font=fv, fill=rgb(GOLD, a) if on else (220, 220, 232, a), anchor="rm")
        if i < len(items) - 1 and not on and activo != i + 1:
            d.line([(x0 + 40, ry + row), (x1 - 40, ry + row)], fill=(255, 255, 255, 28), width=2)


# ------------------------------------------------------------------ 2 · verdad o bulo
def _verdad_bulo(img, guion: dict, revelado: bool) -> None:
    x0, y0, x1, y1 = BODY
    _caja(img, BODY)
    d = ImageDraw.Draw(img)
    d.text((x0 + 44, y0 + 40), "¿VERDAD O BULO?", font=font(F_BLACK, 36), fill=rgb(GOLD))
    f, lines = fit(d, f"«{guion.get('afirmacion', '')}»", F_BLACK, x1 - x0 - 88, 4, 64, 40)
    y = y0 + 110
    for ln in lines:
        d.text((x0 + 44, y), ln, font=f, fill=(255, 255, 255, 255))
        y += int(text_h(f) * 1.0)
    fuente = (guion.get("fuente") or "").strip()
    if fuente:
        d.text((x0 + 44, y1 - 36), "Fuente: " + fuente, font=font(F_REG, 26), fill=(161, 161, 176, 255), anchor="lb")
    if not revelado:
        d.text(((x0 + x1) / 2, y1 - 140), "?", font=font(F_BLACK, 150), fill=(255, 255, 255, 60), anchor="mm")
        return
    v = (guion.get("veredicto") or "SIN CONFIRMAR").upper()
    col = VEREDICTOS.get(v, "#A1A1AA")
    sello = Image.new("RGBA", (760, 220), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sello)
    rounded(sd, (10, 10, 750, 210), 26, fill=rgb(col, 70), outline=rgb(col), width=10)
    fs, sl = fit(sd, v, F_BLACK, 680, 1, 130, 60)
    sd.text((380, 112), sl[0], font=fs, fill=rgb(col), anchor="mm")
    sello = sello.rotate(-8, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(sello, (int((x0 + x1) / 2 - sello.width / 2), int(y1 - 175 - sello.height / 2)))


# ------------------------------------------------------------------ 11 · última hora
def _ultima_hora(img, guion: dict) -> None:
    x0, y0, x1, _ = BODY
    banda = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rounded(ImageDraw.Draw(banda), (x0, y0, x1, y0 + 96), 22, fill=rgb(RED, 235))
    img.alpha_composite(banda)
    d = ImageDraw.Draw(img)
    d.text((x0 + 36, y0 + 48), "● ÚLTIMA HORA", font=font(F_BLACK, 46), fill=(255, 255, 255, 255), anchor="lm")
    hora = guion.get("hora") or datetime.now().strftime("%d/%m")
    d.text((x1 - 36, y0 + 48), hora, font=font(F_BOLD, 32), fill=(255, 255, 255, 230), anchor="rm")
    card = {"estado": guion.get("etiqueta", ""), "titular": guion.get("titular", ""), "detalle": guion.get("detalle", ""),
            "fuente": guion.get("fuente", "")}
    render._fact_card(img, (x0, y0 + 124, x1, BODY[3]), card, max_head_lines=3, head_size=74, detail_size=36)


# ------------------------------------------------------------------ B · comparación (GTA 5 frente a GTA 6)
def _comparacion(img, guion: dict, activo: int | None, hasta: int | None = None) -> None:
    filas = guion.get("filas") or []
    x0, y0, x1, y1 = BODY
    _caja(img, BODY)
    d = ImageDraw.Draw(img)
    ca, cb = guion.get("columna_a") or "GTA 5", guion.get("columna_b") or "GTA 6"
    xa, xb = x0 + 420, x1 - 40
    d.text((xa, y0 + 42), ca, font=font(F_BLACK, 34), fill=(161, 161, 176, 255), anchor="rm")
    d.text((xb, y0 + 42), cb, font=font(F_BLACK, 34), fill=rgb(GOLD), anchor="rm")
    top = y0 + 80
    row = min(110, (y1 - top - 24) // max(1, len(filas)))
    fs = max(28, min(42, int(row * 0.38)))
    for i, fi in enumerate(filas):
        if hasta is not None and i > hasta:
            break
        ry = top + i * row
        on = activo == i
        if on:
            _caja(img, (x0 + 14, ry + 4, x1 - 14, ry + row - 4), fill=rgb(CYAN, 60), outline=rgb(CYAN, 200))
            d = ImageDraw.Draw(img)
        a = 255 if on or activo is None else 150
        cy = ry + row / 2
        d.text((x0 + 40, cy - fs * 0.9), str(fi.get("aspecto", ""))[:22].upper(), font=font(F_BOLD, 24),
               fill=(161, 161, 176, a), anchor="lm")
        d.text((xa, cy + 8), str(fi.get("a", ""))[:14], font=font(F_BOLD, fs), fill=(220, 220, 232, a), anchor="rm")
        d.text((xb, cy + 8), str(fi.get("b", ""))[:16], font=font(F_BLACK, fs), fill=rgb(GOLD, a) if on else (255, 255, 255, a),
               anchor="rm")


# ------------------------------------------------------------------ C · guía breve (pasos numerados)
def _guia(img, guion: dict, activo: int | None, hasta: int | None = None) -> None:
    pasos = guion.get("pasos") or []
    x0, y0, x1, y1 = BODY
    _caja(img, BODY)
    d = ImageDraw.Draw(img)
    row = min(130, (y1 - y0 - 40) // max(1, len(pasos)))
    for i, p in enumerate(pasos):
        if hasta is not None and i > hasta:
            break
        ry = y0 + 20 + i * row
        on = activo == i
        if on:
            _caja(img, (x0 + 14, ry + 4, x1 - 14, ry + row - 4), fill=rgb(CYAN, 60), outline=rgb(CYAN, 200))
            d = ImageDraw.Draw(img)
        a = 255 if on or activo is None else 150
        cy = ry + row / 2
        d.ellipse((x0 + 36, cy - 30, x0 + 96, cy + 30), fill=rgb(GOLD if on else PINK, a))
        d.text((x0 + 66, cy), str(i + 1), font=font(F_BLACK, 34), fill=(12, 12, 22, 255), anchor="mm")
        f, ls = fit(d, str(p), F_BOLD if not on else F_BLACK, x1 - x0 - 170, 2, 42, 28)
        ty = cy - (len(ls) * text_h(f)) / 2
        for ln in ls:
            d.text((x0 + 122, ty), ln, font=f, fill=(255, 255, 255, a))
            ty += text_h(f)


# ------------------------------------------------------------------ fotograma y montaje
_VELO = None


def _velo() -> Image.Image:
    """Degradado oscuro arriba y abajo para leer los textos sobre cualquier vídeo de fondo."""
    global _VELO
    if _VELO is None:
        _VELO = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(_VELO)
        for y in range(H):
            if y < 700:
                a = int(200 - 120 * y / 700)
            elif y > 1150:
                a = int(70 + 150 * (y - 1150) / (H - 1150))
            else:
                a = 70
            d.line([(0, y), (W, y)], fill=(5, 5, 12, a))
    return _VELO.copy()


def fotograma(guion: dict, speaker: str, item: int | None = None, revelado: bool = False,
              titular: str | None = None, transparente: bool = False, fase: str = "cuerpo",
              hasta: int | None = None, paso: int | None = None, pasos: int | None = None,
              velo: bool = True) -> Image.Image:
    """fase «gancho»: solo el gancho y la etiqueta. hasta: última fila de la lista ya dicha (None = todas).
    transparente: para ir encima de un vídeo de fondo (con velo oscuro si es vídeo real)."""
    _CAJAS.clear()
    if transparente:
        img = _velo() if velo else Image.new("RGBA", (W, H), (0, 0, 0, 0))
    else:
        img = _fondo()
    _progreso(img, paso, pasos)
    if fase == "gancho":
        _solo_gancho(img, guion)
        return img if transparente else img.convert("RGB")
    _cabecera(img, guion, titular)
    f = guion["formato"]
    if f in ("mapa", "top"):   # el estilo clásico los enseña como lista; el animado («impacto») tiene mapa y fichas
        filas = guion.get("lugares") if f == "mapa" else guion.get("top")
        guion = {**guion, "lista": [{"nombre": x.get("nombre", ""), "valor": x.get("dato", "")} for x in filas or []]}
        f = "lista_pais"
    if f == "lista_pais":
        _lista(img, guion, item, hasta)
    elif f == "verdad_bulo":
        _verdad_bulo(img, guion, revelado)
    elif f == "comparacion":
        _comparacion(img, guion, item, hasta)
    elif f == "guia":
        _guia(img, guion, item, hasta)
    else:
        _ultima_hora(img, guion)
    if f in ("lista_pais", "verdad_bulo", "comparacion", "guia"):
        _caja_txt(BODY)
    else:
        _caja_txt((BODY[0], BODY[1], BODY[2], BODY[3]))
    _hablante(img, speaker, guion.get("voz"))
    return img if transparente else img.convert("RGB")


def _srt_tiempo(t: float) -> str:
    t = max(0.0, t)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}".replace(",1000", ",999")


def escribir_srt(lines: list[dict], ruta: Path, max_palabras: int = 6) -> Path:
    """Subtítulos .srt con los tiempos por palabra de la voz (bloques cortos, legibles en el móvil)."""
    bloques = []
    for ln in lines:
        palabras = ln.get("abs_words") or []
        for i in range(0, len(palabras), max_palabras):
            trozo = palabras[i:i + max_palabras]
            bloques.append((trozo[0][1], trozo[-1][2], " ".join(w for w, _, _ in trozo)))
    out = [f"{n}\n{_srt_tiempo(a)} --> {_srt_tiempo(max(b, a + 0.3))}\n{texto}\n" for n, (a, b, texto) in enumerate(bloques, 1)]
    ruta.write_text("\n".join(out), encoding="utf-8")
    return ruta


def _revela_desde(guion: dict) -> int:
    lineas = guion["lineas"]
    for i, ln in enumerate(lineas):
        if ln.get("revela"):
            return i
    return len(lineas) // 2


def _planos(guion: dict, lines: list[dict], total: float) -> list[dict]:
    """Qué se ve en cada momento: fase, fila activa, filas ya dichas y revelado. Planos de ≤ MAX_PLANO s."""
    revela = _revela_desde(guion)
    hay_items = any(isinstance(ln.get("item"), int) for ln in guion["lineas"])
    planos, visto, prev = [], None, 0.0
    for i, ln in enumerate(lines):
        src = guion["lineas"][i]
        item = src.get("item") if isinstance(src.get("item"), int) else None
        if item is not None:
            visto = item if visto is None else max(visto, item)
        # el gancho se queda solo en pantalla en la primera frase (y hasta que se nombra la primera fila)
        fase = "gancho" if i == 0 or (hay_items and visto is None and i < revela) else "cuerpo"
        end = lines[i + 1]["start"] if i + 1 < len(lines) else total
        dur = max(0.05, end - prev)
        trozos = max(1, int(-(-dur // MAX_PLANO)))  # parte los planos largos: un cambio visual cada ≤ 2,8 s
        for _ in range(trozos):
            planos.append({"speaker": ln["speaker"], "item": item, "revelado": i >= revela, "linea": i,
                           "titular": src.get("en_pantalla") or None, "fase": fase,
                           "hasta": (visto if visto is not None else -1) if hay_items else None,
                           "dur": dur / trozos})
        prev = end
    return planos


Y_AVISO = 1160   # encima de los subtítulos y dentro de la zona segura


def _aviso_en_pantalla(video: Path, texto: str, total: float, workdir: Path) -> list[int]:
    """Pone el aviso legal del canal en los 3 primeros y los 3 últimos segundos (píldora pequeña). Devuelve su caja."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0, x1, y1 = pill(img, (X0, Y_AVISO), texto, font(F_BOLD, 26), (255, 255, 255, 235), (10, 12, 16, 190),
                          pad=(14, 8))
    png = workdir / "aviso_legal.png"
    img.save(png)
    tmp = video.with_name("video_aviso.mp4")
    fin = max(0.0, total - 3)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(png), "-filter_complex",
                    f"[0:v][1:v]overlay=0:0:enable='lt(t,3)+gte(t,{fin:.2f})'[v]", "-map", "[v]", "-map", "0:a?",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
                    str(tmp)], check=True)
    tmp.replace(video)
    return [round(x0), round(y0), round(x1), round(y1)]


def etiqueta_canal() -> str:
    """Píldora corta del tema junto a la marca: «GTA 6» en Punto de Control; cada canal pone la suya (canal.etiqueta)."""
    return str(cfg().get("canal", {}).get("etiqueta") or "GTA 6")


def estilo() -> str:
    """«impacto» (letra Anton, animaciones; fabrica/animar.py) o «clasico» (fotogramas fijos de siempre)."""
    return (cfg().get("fabrica", {}).get("estilo") or "clasico").lower()


def fondo_grafico_movil(total: float, salida: Path, imagen: Image.Image | None = None) -> Path:
    """El fondo gráfico de siempre (o el que se pase), con un zoom lento continuo."""
    png = salida.with_suffix(".png")
    (imagen or _fondo()).save(png)
    n = int(total * 30) + 2
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30", "-t", f"{total:.3f}", "-i", str(png),
                    "-vf", f"scale=1188:2112,zoompan=z='1+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,setsar=1",
                    "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                    str(salida)], check=True)
    return salida


def montar(guion: dict, lines: list[dict], audio: Path, total: float, workdir: Path,
           clips: list[Path] | None = None) -> tuple[Path, Path]:
    """lines: las de tts.build_timeline (mismo orden que guion['lineas']). Devuelve (vídeo, portada).
    clips: vídeos de fondo (uno por línea). Sin clips → fondo gráfico con zoom lento.
    Deja junto al vídeo <vídeo>.montaje.json (fases, duración de cada plano y cajas de texto) para calidad.py."""
    workdir.mkdir(parents=True, exist_ok=True)
    if guion.get("estilo") in ("arena", "cartel"):   # estilos dibujados fotograma a fotograma (fondo propio)
        from importlib import import_module
        return import_module(f"fabrica.{guion['estilo']}").montar(guion, lines, audio, workdir)
    planos = _planos(guion, lines, total)
    cache, items, cajas = {}, [], []
    impacto = estilo() == "impacto"
    if impacto:
        from . import animar
        g2 = {**guion, "_fondos": [clips[i % len(clips)] for i in range(len(lines))]} if clips else guion
        items, cajas = animar.capa(g2, planos, workdir / "capa", velo=bool(clips))
    for k, pl in enumerate([] if impacto else planos, 1):
        key = (pl["speaker"], pl["item"], pl["revelado"], pl["titular"], pl["fase"], pl["hasta"], k)
        p = workdir / f"f{len(cache):03d}.png"
        fotograma(guion, pl["speaker"], pl["item"], pl["revelado"], pl["titular"], True, pl["fase"], pl["hasta"],
                  k, len(planos), velo=bool(clips)).save(p)
        cache[key] = p
        cajas.extend(_CAJAS)
        items.append((p, pl["dur"]))
    if clips:
        from . import broll
        # un clip por línea de voz, repartido entre sus planos
        por_linea, durs, prev = [], [], 0.0
        for i in range(len(lines)):
            end = lines[i + 1]["start"] if i + 1 < len(lines) else total
            por_linea.append(clips[i % len(clips)])
            durs.append(max(0.05, end - prev))
            prev = end
        fondo = broll.preparar_fondo(por_linea, durs, workdir / "fondo.mp4")
    else:
        img = None
        if impacto:
            from . import estilo as kit
            img = kit.fondo_impacto()
        fondo = fondo_grafico_movil(total, workdir / "fondo.mp4", img)
    # subtítulos: dentro de la zona segura (140 px a los lados, base a 480 px del borde inferior)
    if impacto:
        ass = render.write_ass(lines, workdir / "subs.ass", W, H, 92, 480, 140, 3, True, fuente="Anton")
    else:
        ass = render.write_ass(lines, workdir / "subs.ass", W, H, 78, 480, 140, 3, True)
    encima = None
    if impacto:
        from . import presentadores
        if presentadores.activo(guion):   # Leo y Sofi animados comentando (solo con sus voces)
            pj, cajas_pj = presentadores.pista(guion, lines, audio, total, workdir / "presentadores")
            encima = (pj, 0, presentadores.Y)
            cajas.extend(cajas_pj)
    lufs = float(cfg().get("fabrica", {}).get("volumen_lufs", -14))
    out = workdir / "video.mp4"
    bar = {"verdad_bulo": GOLD, "ultima_hora": RED, "comparacion": GOLD, "guia": PINK, "top": GOLD,
           "mapa": PINK}.get(guion["formato"], CYAN)
    render.ffmpeg_compose(items, audio, ass, out, W, H, None if impacto else WAVE, total, bar_color=bar, fade=True,
                          lufs=lufs, fondo=fondo, crf=18, encima=encima)
    aviso = (cfg().get("legal") or {}).get("aviso_en_pantalla")
    if aviso:   # aviso legal del canal (p. ej. Richonomy: «no es asesoramiento financiero»); GTA no tiene
        caja = _aviso_en_pantalla(out, aviso, total, workdir)
        cajas.append(caja)
    unicas = sorted({tuple(c) for c in cajas})
    out.with_suffix(".montaje.json").write_text(json.dumps({
        "primer_fotograma": planos[0]["fase"] if planos else None,
        "planos_s": [round(pl["dur"], 3) for pl in planos],
        "cajas": [list(c) for c in unicas], "segura": list(SEGURA), "fondo": "video" if clips else "grafico_movil",
        "presentadores": encima is not None,
    }, ensure_ascii=False), encoding="utf-8")
    portada = workdir / "portada.jpg"
    # portada = un fotograma real del vídeo ya montado (gancho + etiqueta), no un gráfico aparte
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.8", "-i", str(out), "-frames:v", "1", "-q:v", "2",
                    str(portada)], check=True)
    return out, portada
