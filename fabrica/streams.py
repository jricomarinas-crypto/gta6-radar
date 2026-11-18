"""Módulo streams, corte S0 (docs/modulo-streams.md): clips de directos de GTA 6 → TikTok/Shorts con capa propia.

Solo streamers con permiso por escrito (P1). Decisión de Javier del 18-nov: `streams.permitir_cita: false`.

    python -m fabrica.streams --permiso <canal> P1 --prueba "<enlace o ruta de la captura del OK>"
    python -m fabrica.streams --streamers                     → lista de streamers y su nivel
    python -m fabrica.streams --urls streams_hoy.txt          → 1.ª vez: comprueba permiso, descarga y transcribe;
                                                                 deja una plantilla de guion por clip.
                                                                 2.ª vez (con guiones): monta y exporta.

streams_hoy.txt: una URL de clip por línea (Twitch, YouTube…). Para un archivo propio: «ruta.mp4 | canal».
Los guiones de la capa propia los escribe Claude Code (modo suscripción) en estudio/streams/guiones/<clip>.json:
  {"formato": "S1", "gancho": {"voz": "sofi", "texto": "...", "en_pantalla": "..."},
   "tramo": {"desde_s": 3.0, "hasta_s": 24.0},
   "giro": {"en_s": 12.0, "voz": "leo", "texto": "...", "en_pantalla": "...", "punto": [0.5, 0.5]},
   "cierre": {"voz": "sofi", "texto": "¿Tú harías lo mismo?", "en_pantalla": "..."},
   "etiqueta": null, "titulos": {"tiktok": "...", "shorts": "..."}, "hashtags": ["#GTA6"]}

Montaje (layout L2): gancho (imagen congelada + voz) → clip → GIRO (congelado con zoom y flecha + voz) → clip →
cierre (congelado + pregunta). Crédito «● EN DIRECTO · @canal» todo el vídeo; subtítulos del streamer en amarillo y
de Leo/Sofi en cian. Nunca: clip tal cual, vídeos de TikTok (marca de agua), cinemáticas, música de las radios.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from estudio import db, rutas
from podcast.render import CYAN, F_BLACK, F_BOLD, FONTS, GOLD, PINK, fit, font, pill, rgb, text_h
from radar.config import ROOT, cfg
from radar.db import iso

W, H = 1080, 1920
SEGURA = (60, 210, 940, 1440)
VOZ = {"leo": "A", "sofi": "B"}
AMARILLO, ROJO = "#FFD23F", "#EF4444"
BASE = ROOT / "estudio" / "streams"


class Bloqueado(Exception):
    """La pieza no se puede exportar (permiso, proporción, spoiler…). El mensaje dice el motivo."""


def conf() -> dict:
    c = {"permitir_cita": False, "cita_max_segundos_seguidos": 20, "cita_max_proporcion": 0.5,
         "clip_max_segundos": 40, "modelo_whisper": "small",
         "palabras_spoiler": ["final", "ending", "spoiler", "muere", "muerte de", "créditos", "última misión", "epílogo"]}
    return {**c, **(cfg().get("streams") or {})}


def carpeta(sub: str) -> Path:
    r = rutas._raiz_pruebas()
    p = (r / "streams" / sub) if r else BASE / sub
    p.mkdir(parents=True, exist_ok=True)
    return p


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def slug(t: str, n: int = 40) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _norm(t)).strip("-")[:n] or "clip"


# ------------------------------------------------------------------ streamers y permisos
def poner_permiso(con, canal: str, nivel: str, prueba: str = "", plataforma: str = "twitch", url: str = "",
                  nombre: str = "", notas: str = "") -> dict:
    canal = canal.strip().lstrip("@").lower()
    if nivel not in ("P0", "P1", "P2"):
        raise ValueError("El nivel es P0, P1 o P2.")
    if nivel == "P1" and not prueba.strip():
        raise ValueError("P1 necesita la prueba del permiso (enlace al mensaje o ruta de la captura).")
    con.execute("""INSERT INTO streamers(id,plataforma,nombre,url,permiso,prueba_permiso,notas,actualizado_en)
                   VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET permiso=excluded.permiso,
                   prueba_permiso=COALESCE(NULLIF(excluded.prueba_permiso,''), streamers.prueba_permiso),
                   url=COALESCE(NULLIF(excluded.url,''), streamers.url), actualizado_en=excluded.actualizado_en""",
                (canal, plataforma, nombre or canal, url or f"https://www.twitch.tv/{canal}", nivel, prueba, notas, iso()))
    con.commit()
    return streamer(con, canal)


def streamer(con, canal: str) -> dict | None:
    r = con.execute("SELECT * FROM streamers WHERE id=?", ((canal or "").strip().lstrip("@").lower(),)).fetchone()
    return dict(r) if r else None


def comprobar_permiso(con, canal: str) -> dict:
    s = streamer(con, canal)
    if not s or s["permiso"] == "P0":
        raise Bloqueado(f"@{canal} no tiene permiso registrado (nivel {s['permiso'] if s else 'ninguno'}). "
                        f"Pídeselo y regístralo: python -m fabrica.streams --permiso {canal} P1 --prueba \"…\"")
    if s["permiso"] == "P2" and not conf()["permitir_cita"]:
        raise Bloqueado(f"@{canal} es P2 (cita sin permiso) y está desactivado (streams.permitir_cita: false).")
    return s


def comprobar_proporcion(nivel: str, ajeno_s: float, total_s: float) -> None:
    c = conf()
    if nivel == "P2":
        if ajeno_s > c["cita_max_segundos_seguidos"]:
            raise Bloqueado(f"tramo ajeno de {ajeno_s:.0f} s (máximo {c['cita_max_segundos_seguidos']} s seguidos en P2)")
        if ajeno_s / max(total_s, 0.1) > c["cita_max_proporcion"]:
            raise Bloqueado(f"el clip es el {ajeno_s / total_s:.0%} de la pieza (máximo {c['cita_max_proporcion']:.0%} en P2)")
    elif ajeno_s > c["clip_max_segundos"]:
        raise Bloqueado(f"tramo de {ajeno_s:.0f} s (máximo {c['clip_max_segundos']} s por pieza)")


PATRON_PRUEBA = re.compile(r"prueba|test|demo|sample|placeholder|mock|fixture|sintetic", re.I)


def es_material_de_prueba(meta: dict, s: dict | None) -> str | None:
    """Motivo si el clip parece material de prueba. No se fía solo del nombre: mira canal, permiso y origen."""
    if PATRON_PRUEBA.search(meta.get("canal", "")):
        return f"el canal «@{meta['canal']}» es de prueba"
    if s and PATRON_PRUEBA.search((s.get("prueba_permiso") or "") + " " + (s.get("notas") or "")):
        return "el permiso registrado es de prueba"
    if meta.get("local"):
        ruta = Path(meta["url"]).resolve()
        dentro = any(str(ruta).startswith(str(d.resolve())) for d in (ROOT / "assets" / "gameplay", BASE / "entrada"))
        if not dentro:
            return (f"archivo local fuera de las carpetas de material real ({ROOT / 'assets' / 'gameplay'} o {BASE / 'entrada'})")
        if PATRON_PRUEBA.search(ruta.name):
            return f"el archivo «{ruta.name}» parece de prueba"
    return None


def spoiler(texto: str) -> str | None:
    t = _norm(texto)
    for p in conf()["palabras_spoiler"]:
        if re.search(r"\b" + re.escape(_norm(p)) + r"\b", t):
            return p
    return None


# ------------------------------------------------------------------ entrada: URL → clip descargado y transcrito
def leer_lista(ruta: Path) -> list[tuple[str, str | None]]:
    out = []
    for ln in ruta.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        fuente, _, canal = (x.strip() for x in ln.partition("|"))
        out.append((fuente, canal.lstrip("@") or None))
    return out


def metadatos(fuente: str, canal: str | None = None) -> dict:
    if not re.match(r"https?://", fuente):  # archivo propio (pruebas o clip que te mandó el streamer)
        p = Path(fuente).expanduser()
        if not p.exists():
            raise Bloqueado(f"no existe el archivo {p}")
        if not canal:
            raise Bloqueado(f"{p.name}: indica el canal así → «{p} | canal»")
        return {"id": "local-" + slug(p.stem, 30), "url": str(p), "canal": canal.lower(), "titulo": p.stem, "local": True,
                "canal_url": f"https://www.twitch.tv/{canal.lower()}", "plataforma": "twitch"}
    if re.search(r"tiktok\.com", fuente):
        raise Bloqueado("vídeos de TikTok no: llevan marca de agua y TikTok los trata como resubida")
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True, "no_warnings": True}) as y:
        i = y.extract_info(fuente, download=False)
    can = (canal or i.get("channel_id") or i.get("uploader_id") or i.get("channel") or i.get("uploader") or "").lower()
    plat = "twitch" if "twitch" in (i.get("extractor") or "").lower() else (i.get("extractor_key") or "web").lower()
    return {"id": f"{plat}-{i['id']}", "url": i.get("webpage_url") or fuente, "canal": can, "titulo": i.get("title") or "",
            "duracion": i.get("duration"), "canal_url": i.get("channel_url") or i.get("uploader_url")
            or (f"https://www.twitch.tv/{can}" if plat == "twitch" else ""), "plataforma": plat, "local": False}


def descargar(meta: dict) -> Path:
    destino = carpeta("raw") / f"{meta['id']}.mp4"
    if destino.exists():
        return destino
    if meta.get("local"):
        shutil.copy(meta["url"], destino)
        return destino
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "outtmpl": str(destino.with_suffix(".%(ext)s")),
            "format": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b", "merge_output_format": "mp4"}
    with yt_dlp.YoutubeDL(opts) as y:
        y.download([meta["url"]])
    if not destino.exists():
        alt = sorted(destino.parent.glob(destino.stem + ".*"))
        if not alt:
            raise Bloqueado("la descarga no dejó ningún archivo")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(alt[0]), "-c:v", "libx264", "-c:a", "aac", str(destino)], check=True)
    return destino


def transcribir(video: Path) -> list[tuple[str, float, float]]:
    """Palabras con tiempos (faster-whisper, en tu Mac). Se guarda junto al clip para no repetirlo."""
    cache = video.with_suffix(".palabras.json")
    if cache.exists():
        return [(str(w), float(s), float(e)) for w, s, e in json.loads(cache.read_text(encoding="utf-8"))]
    from faster_whisper import WhisperModel
    m = WhisperModel(conf()["modelo_whisper"], device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(video), word_timestamps=True, vad_filter=True)
    crudas = [(w.word.strip(), round(w.start, 2), round(w.end, 2), round(w.probability, 2))
              for s in segs for w in (s.words or []) if w.word.strip()]
    # palabras de baja confianza: se marcan para revisarlas (nunca se inventa lo que no se oye)
    video.with_suffix(".dudosas.json").write_text(json.dumps([c for c in crudas if c[3] < 0.5], ensure_ascii=False), encoding="utf-8")
    palabras = [c[:3] for c in crudas]
    cache.write_text(json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
    return palabras


def controles_tecnicos(video: Path) -> dict:
    """Lo que se puede comprobar solo: imagen, audio, fotogramas negros y silencios. Lo subjetivo lo revisa Javier."""
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(video)],
                       capture_output=True, text=True)
    st = json.loads(p.stdout or "{}").get("streams", [])
    v = next((s for s in st if s.get("codec_type") == "video"), {})
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "blackdetect=d=0.5:pix_th=0.08",
                        "-af", "silencedetect=noise=-40dB:d=1.0", "-f", "null", "-"], capture_output=True, text=True).stderr
    negros = len(re.findall(r"black_start", e))
    silencios = len(re.findall(r"silence_start", e))
    avisos = []
    if (v.get("width"), v.get("height")) != (W, H):
        avisos.append(f"resolución {v.get('width')}×{v.get('height')} (debe ser {W}×{H})")
    if not any(s.get("codec_type") == "audio" for s in st):
        avisos.append("sin pista de audio")
    if negros:
        avisos.append(f"{negros} tramo(s) de imagen negra")
    if silencios:
        avisos.append(f"{silencios} silencio(s) de más de 1 s")
    return {"reproducible": bool(v), "resolucion": [v.get("width"), v.get("height")], "fotogramas_negros": negros,
            "silencios_largos": silencios, "avisos": avisos}


def duracion(video: Path) -> float:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True, check=True)
    return float(p.stdout.strip())


def pico(video: Path, largo: float) -> tuple[float, float]:
    """Ventana de `largo` s con más volumen (la reacción del streamer suele ser el pico)."""
    total = duracion(video)
    if total <= largo:
        return 0.0, round(total, 2)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af",
                        "aresample=16000,asetnsamples=8000,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
                        "-f", "null", "-"], capture_output=True, text=True)
    rms = [float(x) if x not in ("-inf", "inf") else -90.0 for x in re.findall(r"RMS_level=(-?[\w.]+)", e.stderr)]
    if not rms:
        return 0.0, round(largo, 2)
    n = max(1, int(largo / 0.5))
    lin = [10 ** (r / 20) for r in rms]
    mejor, ini = -1.0, 0
    for i in range(0, max(1, len(lin) - n + 1)):
        s = sum(lin[i:i + n])
        if s > mejor:
            mejor, ini = s, i
    desde = round(ini * 0.5, 2)
    return desde, round(min(total, desde + largo), 2)


def plantilla(meta: dict, palabras: list, video: Path) -> dict:
    d, h = pico(video, min(25.0, conf()["clip_max_segundos"]))
    return {"_ayuda": "Lo rellena Claude Code. Borra los «…» y ajusta tramo y giro mirando la transcripción.",
            "clip_id": meta["id"], "formato": "S1", "canal": meta["canal"],
            "gancho": {"voz": "sofi", "texto": "…", "en_pantalla": "…"},
            "tramo": {"desde_s": d, "hasta_s": h},
            "giro": {"en_s": round((d + h) / 2, 2), "voz": "leo", "texto": "…", "en_pantalla": "…", "punto": [0.5, 0.5]},
            "cierre": {"voz": "sofi", "texto": "¿Tú harías lo mismo?", "en_pantalla": "¿TÚ HARÍAS LO MISMO?"},
            "etiqueta": None, "titulos": {"tiktok": "…", "shorts": "…"}, "hashtags": ["#GTA6", "#GTAVI", "#gaming"],
            # --- parte editorial (comando /streams): una idea por vídeo, con motivo y puntuación explicada
            "idea_central": "Este vídeo muestra … y resulta interesante porque …",
            "clasificacion": "…",  # una de CLASES (si no se puede verificar → no se publica)
            "ganchos_alternativos": ["…", "…", "…"],
            "puntuacion": {k: None for k in CRITERIOS},  # 0–5 cada uno: heurística editorial, NO probabilidad de viralidad
            "motivo_seleccion": "…", "afirmaciones": []}


# Clasificación obligatoria del material (nunca se presenta una recreación, un mod o GTA V como gameplay de GTA 6)
CLASES = {"gameplay_verificado": "Gameplay verificado de GTA 6", "trailer": "Tráiler o material promocional",
          "reaccion": "Comentario o reacción de un creador", "analisis": "Análisis de información",
          "rumor": "Rumor o especulación", "recreacion": "Recreación, mod u otro juego",
          "no_verificado": "Procedencia sin verificar"}
NO_PUBLICABLE = ("recreacion", "no_verificado")
CRITERIOS = ("claridad", "interes", "fuerza_visual", "audio", "aporte_propio", "desenlace", "vertical", "diferente")
GANCHOS_PROHIBIDOS = ("no vas a creer", "rockstar no quiere", "lo cambia absolutamente todo", "lo cambia todo",
                      "comenta para que no te pase")


def validar_guion(g: dict, total_clip: float) -> list[str]:
    errores = []
    for k in ("gancho", "giro", "cierre"):
        if not str((g.get(k) or {}).get("texto", "")).strip() or "…" in g[k]["texto"]:
            errores.append(f"falta el texto de «{k}» (capa propia obligatoria)")
        elif (g[k].get("voz") or "") not in VOZ:
            errores.append(f"«{k}.voz» debe ser leo o sofi")
    t = g.get("tramo") or {}
    d, h = float(t.get("desde_s", -1)), float(t.get("hasta_s", -1))
    if not (0 <= d < h <= total_clip + 0.05):
        errores.append(f"tramo no válido ({d}–{h} s; el clip dura {total_clip:.1f} s)")
    gi = float((g.get("giro") or {}).get("en_s", -1))
    if not (d + 1 <= gi <= h - 1):
        errores.append("el giro debe caer dentro del tramo (al menos 1 s después del inicio y antes del final)")
    if "…" in json.dumps(g.get("titulos", {}), ensure_ascii=False):
        errores.append("faltan los títulos")
    idea = str(g.get("idea_central", ""))
    if "…" in idea or not re.search(r"muestra .+ porque .+", idea):
        errores.append("falta la idea central («Este vídeo muestra ___ y resulta interesante porque ___»)")
    cl = g.get("clasificacion")
    if cl not in CLASES:
        errores.append(f"clasificación del material obligatoria: {', '.join(CLASES)}")
    elif cl in NO_PUBLICABLE:
        errores.append(f"material «{CLASES[cl]}»: no se publica como GTA 6")
    pu = g.get("puntuacion") or {}
    if any(not isinstance(pu.get(k), (int, float)) or not 0 <= pu[k] <= 5 for k in CRITERIOS):
        errores.append("puntúa de 0 a 5: " + ", ".join(CRITERIOS))
    textos = " ".join(str((g.get(k) or {}).get("texto", "")) for k in ("gancho", "giro", "cierre")).lower()
    malos = [f for f in GANCHOS_PROHIBIDOS if f in _norm(textos)]
    if malos:
        errores.append("frases prohibidas (promesas que el vídeo no cumple): " + ", ".join(malos))
    return errores


def nota_editorial(g: dict) -> float:
    """Media de los 8 criterios (0–5). Es una heurística para ordenar candidatos, no una predicción de vistas."""
    pu = g.get("puntuacion") or {}
    vals = [float(pu[k]) for k in CRITERIOS if isinstance(pu.get(k), (int, float))]
    return round(sum(vals) / len(vals), 2) if vals else 0.0


# ------------------------------------------------------------------ dibujo de la capa propia
def _fotograma(video: Path, t: float, salida: Path) -> Path:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", str(video), "-frames:v", "1", str(salida)],
                   check=True)
    return salida


def _l2(frame: Image.Image, zoom: float = 1.0, punto=(0.5, 0.5)) -> tuple[Image.Image, tuple]:
    """Layout L2 en una imagen: fondo ampliado y desenfocado + el 16:9 entero en el centro (con zoom si se pide)."""
    fr = frame.convert("RGB")
    bg = fr.copy()
    r = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * r) + 1, int(bg.height * r) + 1)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (8, 6, 12)), 0.35)
    if zoom > 1:
        cw, ch = fr.width / zoom, fr.height / zoom
        cx = min(max(punto[0] * fr.width, cw / 2), fr.width - cw / 2)
        cy = min(max(punto[1] * fr.height, ch / 2), fr.height - ch / 2)
        fr = fr.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2)))
    fh = int(W * fr.height / fr.width)
    fg = fr.resize((W, fh), Image.LANCZOS)
    y = (H - fh) // 2
    bg.paste(fg, (0, y))
    return bg.convert("RGBA"), (0, y, W, y + fh)


def _credito(img: Image.Image, canal: str, plataforma: str, etiqueta: str | None, color: str) -> None:
    nombre = {"twitch": "Twitch", "youtube": "YouTube", "kick": "Kick"}.get(plataforma, plataforma.capitalize())
    texto = f"● EN DIRECTO · @{canal} en {nombre}"
    d = ImageDraw.Draw(img)
    tam = 30
    while tam > 20 and d.textlength(texto, font=font(F_BOLD, tam)) + 36 > SEGURA[2] - SEGURA[0]:
        tam -= 2  # el crédito siempre entero y dentro de la zona segura
    pill(img, (SEGURA[0], 226), texto, font(F_BOLD, tam), (255, 255, 255, 255), rgb(color, 225), pad=(18, 10))
    # segunda línea: etiqueta (si hay) a la izquierda y la marca discreta a la derecha
    pill(img, (SEGURA[2], 290), "PUNTO DE CONTROL", font(F_BLACK, 20), (255, 255, 255, 220), (10, 8, 16, 170),
         pad=(12, 8), anchor="r")
    if etiqueta:
        from podcast.render import STATUS
        col = STATUS.get(etiqueta, "#A1A1AA")
        pill(img, (SEGURA[0], 290), "● " + etiqueta, font(F_BOLD, 24), rgb(col), rgb(col, 60), pad=(14, 8), outline=rgb(col, 170))


def _titular(img: Image.Image, texto: str, y0: int, y1: int, color_ultima=GOLD, tam=(96, 56)) -> None:
    d = ImageDraw.Draw(img)
    f, lineas = fit(d, texto.upper(), F_BLACK, SEGURA[2] - SEGURA[0], 3, tam[0], tam[1])
    alto = len(lineas) * int(text_h(f) * 1.0)
    y = int(max(y0, (y0 + y1) / 2 - alto / 2))
    for i, ln in enumerate(lineas):
        col = rgb(color_ultima) if i == len(lineas) - 1 and len(lineas) > 1 else (255, 255, 255, 255)
        d.text((SEGURA[0], y), ln, font=f, fill=col, stroke_width=6, stroke_fill=(0, 0, 0, 255))
        y += int(text_h(f) * 1.0)


def _flecha(img: Image.Image, objetivo: tuple[int, int]) -> None:
    d = ImageDraw.Draw(img)
    x, y = objetivo
    ox, oy = x + 150, y - 190
    for col, extra in (((0, 0, 0, 230), 6), (rgb(GOLD), 0)):  # borde oscuro: se ve sobre cualquier imagen
        d.ellipse((x - 70 - extra / 2, y - 70 - extra / 2, x + 70 + extra / 2, y + 70 + extra / 2), outline=col, width=8 + extra)
        d.line((ox, oy, x + 52, y - 56), fill=col, width=12 + extra)
        d.polygon([(x + 40 - extra, y - 44 + extra), (x + 88 + extra, y - 58), (x + 62, y - 100 - extra)], fill=col)


def capa_imagen(frame: Path, canal: str, plataforma: str, etiqueta: str | None, color: str, titular: str | None,
                zoom: float = 1.0, punto=(0.5, 0.5), flecha: bool = False, transparente: bool = False) -> Image.Image:
    """Imagen 1080×1920: congelado completo (transparente=False) o solo la capa para ir encima del clip."""
    if transparente:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        caja = (0, (H - 608) // 2, W, (H - 608) // 2 + 608)
    else:
        img, caja = _l2(Image.open(frame), zoom, punto)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rectangle((0, 0, W, caja[1]), fill=(0, 0, 0, 110))
    img.alpha_composite(sombra)
    _credito(img, canal, plataforma, etiqueta, color)
    if titular:
        _titular(img, titular, 350, caja[1] - 20)
    if flecha:
        _flecha(img, (W // 2, (caja[1] + caja[3]) // 2))
    return img


# ------------------------------------------------------------------ subtítulos (streamer en amarillo, Leo/Sofi en cian)
def _t(s: float) -> str:
    s = max(0.0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def ass(eventos: list[tuple[float, float, str, str]], ruta: Path) -> Path:
    """eventos: (inicio, fin, texto, «streamer»|«host») en segundos del vídeo final."""
    def col(h):
        r, g, b, _ = rgb(h)
        return f"&H00{b:02X}{g:02X}{r:02X}"
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: streamer,Inter Display Black,74,{col(AMARILLO)},&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,5,2,2,140,140,500,1
Style: host,Inter Display Black,74,{col(CYAN)},&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,5,2,2,140,140,500,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    filas = [f"Dialogue: 0,{_t(a)},{_t(b)},{estilo},,0,0,0,,{texto.upper().replace('{', '(').replace('}', ')')}"
             for a, b, texto, estilo in eventos if b > a]
    ruta.write_text(cab + "\n".join(filas) + "\n", encoding="utf-8")
    return ruta


def bloques(palabras: list[tuple[str, float, float]], desfase: float, estilo: str, n: int = 3) -> list:
    out, cur = [], []
    for w in palabras:
        cur.append(w)
        if len(cur) >= n or w[0][-1:] in ".,;:?!…":
            out.append((cur[0][1] + desfase, cur[-1][2] + desfase + 0.05, " ".join(x[0] for x in cur), estilo))
            cur = []
    if cur:
        out.append((cur[0][1] + desfase, cur[-1][2] + desfase + 0.05, " ".join(x[0] for x in cur), estilo))
    return out


# ------------------------------------------------------------------ montaje
def _tiene_audio(video: Path) -> bool:
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                        str(video)], capture_output=True, text=True)
    return bool(p.stdout.strip())


def _seg_quieto(png: Path, wav: Path | None, dur: float, salida: Path) -> Path:
    """Congelado con un zoom lento (algo se mueve siempre) y la voz de Leo/Sofi."""
    n = int(dur * 30) + 1
    cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", str(png)]
    cmd += ["-i", str(wav)] if wav else ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    vf = (f"[0:v]scale=1188:2112,zoompan=z='1+0.05*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps=30,"
          f"format=yuv420p,setsar=1[v];[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{dur:.3f}[a]")
    cmd += ["-filter_complex", vf, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}", "-r", "30", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(salida)]
    subprocess.run(cmd, check=True)
    return salida


def _seg_clip(video: Path, desde: float, hasta: float, capa: Path, salida: Path) -> Path:
    """Tramo del clip en layout L2 (16:9 entero en el centro, fondo ampliado y desenfocado) con la capa encima."""
    dur = hasta - desde
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{desde:.3f}", "-t", f"{dur:.3f}", "-i", str(video), "-i", str(capa)]
    audio = "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]"
    if not _tiene_audio(video):
        cmd += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        audio = "[2:a]anull[a]"
    fc = (f"[0:v]fps=30,split[a0][b0];[a0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"boxblur=20:2,eq=brightness=-0.12[bg];[b0]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[l2];"
          f"[l2][1:v]overlay=0:0,format=yuv420p,setsar=1[v];{audio}")
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}", "-r", "30", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(salida)]
    subprocess.run(cmd, check=True)
    return salida


def montar(meta: dict, video: Path, g: dict, palabras: list, work: Path, nivel: str, prueba: bool = False) -> dict:
    """Devuelve {video, srt_eventos, duracion, ajeno_s, segmentos}. Lanza Bloqueado si algo no cumple."""
    from fabrica import voces
    work.mkdir(parents=True, exist_ok=True)
    total_clip = duracion(video)
    errores = validar_guion(g, total_clip)
    if errores:
        raise Bloqueado("guion incompleto: " + "; ".join(errores))
    d, h, gi = float(g["tramo"]["desde_s"]), float(g["tramo"]["hasta_s"]), float(g["giro"]["en_s"])
    dicho = " ".join(w for w, s, e in palabras if d - 0.2 <= s <= h + 0.2)
    sp = spoiler(meta.get("titulo", "")) or spoiler(dicho)
    if sp:
        raise Bloqueado(f"posible spoiler («{sp}» en el título o en lo que se dice): no se monta")
    lineas = [{"seg": 0, "speaker": VOZ[g[k]["voz"]], "text": g[k]["texto"].strip()} for k in ("gancho", "giro", "cierre")]
    vz = dict(zip(("gancho", "giro", "cierre"), voces.sintetizar(lineas, carpeta("voces"))))
    colores = [ROJO, PINK, "#8B5CF6"]  # variación entre piezas (plan v2): el color del crédito cambia
    color = colores[sum(map(ord, meta["id"])) % len(colores)]
    et = (g.get("etiqueta") or None)
    canal, plat = meta["canal"], meta.get("plataforma", "twitch")
    titular = g["gancho"].get("en_pantalla") or g["gancho"]["texto"]

    def png(nombre, img):
        p = work / f"{nombre}.png"
        img.save(p)
        return p

    fA, fC, fE = (_fotograma(video, t, work / f"frame_{k}.png") for k, t in (("a", d), ("c", gi), ("e", max(d, h - 0.08))))
    capa = png("capa", capa_imagen(fA, canal, plat, et, color, titular, transparente=True))
    durA = vz["gancho"]["duration"] + 0.25
    durC = vz["giro"]["duration"] + 0.35
    durE = vz["cierre"]["duration"] + 0.7
    segs = [
        ("gancho", _seg_quieto(png("a", capa_imagen(fA, canal, plat, et, color, titular)), Path(vz["gancho"]["wav"]), durA, work / "s1.mp4"), durA),
        ("clip", _seg_clip(video, d, gi, capa, work / "s2.mp4"), gi - d),
        ("giro", _seg_quieto(png("c", capa_imagen(fC, canal, plat, et, color, g["giro"].get("en_pantalla") or g["giro"]["texto"],
                                                  zoom=1.35, punto=tuple(g["giro"].get("punto") or (0.5, 0.5)), flecha=True)),
                             Path(vz["giro"]["wav"]), durC, work / "s3.mp4"), durC),
        ("clip", _seg_clip(video, gi, h, capa, work / "s4.mp4"), h - gi),
        ("cierre", _seg_quieto(png("e", capa_imagen(fE, canal, plat, et, color, g["cierre"].get("en_pantalla") or g["cierre"]["texto"])),
                               Path(vz["cierre"]["wav"]), durE, work / "s5.mp4"), durE),
    ]
    total = sum(x[2] for x in segs)
    comprobar_proporcion(nivel, h - d, total)
    # subtítulos: Leo/Sofi en cian, el streamer en amarillo
    eventos, t = [], 0.0
    tramos_clip = [(d, gi), (gi, h)]
    for tipo, _, dur in segs:
        if tipo == "clip":
            a, b = tramos_clip.pop(0)
            eventos += bloques([w for w in palabras if a - 0.05 <= w[1] < b], t - a, "streamer")
        else:
            eventos += bloques([tuple(w) for w in vz[tipo]["words"]], t + 0.05, "host")
        t += dur
    lst = work / "segmentos.txt"
    lst.write_text("".join(f"file '{s.as_posix()}'\n" for _, s, _ in segs), encoding="utf-8")
    subs = ass(eventos, work / "subs.ass")
    lufs = float(cfg().get("fabrica", {}).get("volumen_lufs", -14))
    out = work / "video.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"ass='{subs.as_posix()}':fontsdir='{FONTS.as_posix()}'"
                    + (",drawtext=fontfile='" + (FONTS / "Inter-Bold.otf").as_posix() + "':text='PRUEBA TÉCNICA · NO PUBLICAR':"
                       "fontsize=54:fontcolor=white@0.85:box=1:boxcolor=red@0.75:boxborderw=18:x=(w-tw)/2:y=h*0.62" if prueba else "")
                    + ",format=yuv420p",
                    "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)], check=True)
    return {"video": out, "eventos": eventos, "duracion": round(total, 2), "ajeno_s": round(h - d, 2),
            "controles": controles_tecnicos(out),
            "segmentos": [(tipo, round(dur, 2)) for tipo, _, dur in segs], "tramo": [d, h], "color": color}


# ------------------------------------------------------------------ exportar
def _srt(eventos, ruta: Path) -> Path:
    def ts(s):
        return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(s % 1 * 1000):03d}"
    ruta.write_text("\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{tx}\n" for i, (a, b, tx, _) in enumerate(eventos, 1)), encoding="utf-8")
    return ruta


def exportar(meta: dict, g: dict, r: dict, s: dict, fecha: str | None = None, prueba: bool = False) -> list[Path]:
    """prueba=True: render técnico → output/pruebas_tecnicas/ (nunca en la carpeta de publicación), con marca de agua."""
    import hashlib
    from fabrica.exportar import CARPETAS
    if prueba:
        r_ = rutas._raiz_pruebas()
        dia = ((r_ / "pruebas_tecnicas") if r_ else ROOT / "output" / "pruebas_tecnicas") / (fecha or datetime.now().strftime("%Y-%m-%d"))
    else:
        dia = rutas.carpeta_base() / (fecha or datetime.now().strftime("%Y-%m-%d"))
    nombre_plat = {"twitch": "Twitch", "youtube": "YouTube", "kick": "Kick"}.get(meta.get("plataforma"), "directo")
    credito = f"🎥 Clip del directo de @{meta['canal']} en {nombre_plat}: {meta.get('canal_url', '')} (con su permiso)"
    sha = hashlib.sha256(r["video"].read_bytes()).hexdigest()
    hechos = []
    for pl in ("tiktok", "shorts"):
        dest = dia / CARPETAS[pl]
        dest.mkdir(parents=True, exist_ok=True)
        ya = [m for m in dest.glob("*.manifiesto.json") if json.loads(m.read_text(encoding="utf-8")).get("sha256") == sha]
        if ya:  # exportar dos veces lo mismo no duplica
            hechos.append(ya[0].with_name(ya[0].name.replace(".manifiesto.json", ".mp4")))
            continue
        n = len(list(dest.glob("*.mp4"))) + 1
        base = f"{n:02d}_directo_{slug(g['titulos'].get(pl) or meta['titulo'], 36)}"
        mp4 = dest / f"{base}.mp4"
        shutil.copy(r["video"], mp4)
        _srt(r["eventos"], dest / f"{base}.srt")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.6", "-i", str(mp4), "-frames:v", "1", "-q:v", "2",
                        str(dest / f"{base}_portada.jpg")], check=True)
        titulo = g["titulos"].get(pl) or g["titulos"].get("tiktok", "")
        tags = " ".join(g.get("hashtags") or ["#GTA6"]) + (" #Shorts" if pl == "shorts" else "")
        (dest / f"{base}.txt").write_text(
            f"{titulo}\n\n{g.get('descripcion', '').strip()}\n\n{credito}\n\n{tags}\n\n"
            "⚠ Voces de Leo y Sofi (sintéticas): activa «Contenido generado por IA» al publicar.\n"
            f"Pregunta para comentarios / fijar: {g['cierre']['texto']}\n", encoding="utf-8")
        (dest / f"{base}.manifiesto.json").write_text(json.dumps({
            "pieza": f"stream-{meta['id']}", "sha256": sha, "creado": iso(), "plataforma": pl,
            "clip": {"id": meta["id"], "url": meta["url"], "canal": meta["canal"], "canal_url": meta.get("canal_url"),
                     "desde_s": r["tramo"][0], "hasta_s": r["tramo"][1], "segundos_usados": r["ajeno_s"],
                     "permiso": s["permiso"], "prueba_permiso": s.get("prueba_permiso")},
            "duracion_s": r["duracion"], "segmentos": r["segmentos"], "layout": "L2",
            "idea_central": g.get("idea_central"), "clasificacion": g.get("clasificacion"),
            "nota_editorial_0a5": nota_editorial(g), "puntuacion": g.get("puntuacion"),
            "motivo_seleccion": g.get("motivo_seleccion"), "afirmaciones": g.get("afirmaciones", []),
            "transformaciones": ["L2 (16:9 centrado + fondo desenfocado)", "gancho propio con voz", "congelado con zoom y flecha",
                                 "cierre propio", "subtítulos (streamer amarillo, Leo/Sofía cian)", "crédito fijo", "−14 LUFS"],
            "controles_automaticos": r.get("controles"),
            "estado": "PRUEBA TÉCNICA (no publicable)" if prueba else "lista para revisión",
            "requiere_revision_humana": ["permiso y crédito", "música de las radios", "no es cinemática", "gancho cumple lo que promete",
                                         "subtítulos (palabras dudosas)"],
            "es_prueba": prueba,
            "aprobado_por_javier": False,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        hechos.append(mp4)
    rev = dia / "_revisar.md"
    with rev.open("a", encoding="utf-8") as f:
        f.write(f"\n## Directo · @{meta['canal']} · {g['titulos'].get('tiktok', '')}\n"
                f"- [ ] Míralo entero. Permiso {s['permiso']} ({s.get('prueba_permiso') or 'sin prueba'}).\n"
                "- [ ] Escucha el audio: si suena música de una radio del juego, NO lo subas (el detector llega en S2).\n"
                "- [ ] No es una cinemática ni enseña nada de la historia.\n"
                "- [ ] Al publicar: menciona a @" + meta["canal"] + " y activa «Contenido generado por IA».\n")
    return hechos


# ------------------------------------------------------------------ orden principal
def procesar(lista: Path, fecha: str | None = None, simular: bool = False, prueba: bool = False) -> list[dict]:
    """simular: solo metadatos y permisos (sin descargar, transcribir ni montar).
    prueba: render técnico con marca de agua en output/pruebas_tecnicas/. Sin prueba (producción), el material de
    prueba se BLOQUEA: nunca llega a la carpeta de publicación."""
    con = db.connect()
    informe = []
    for fuente, canal in leer_lista(lista):
        fila = {"fuente": fuente}
        try:
            meta = metadatos(fuente, canal)
            fila["canal"] = meta["canal"]
            s = comprobar_permiso(con, meta["canal"])          # sin permiso no se descarga nada
            motivo = es_material_de_prueba(meta, s)
            if motivo and not prueba:
                raise Bloqueado(f"material de prueba en producción: {motivo}. Falta material auténtico y autorizado "
                                f"de GTA 6: tu gameplay en {ROOT / 'assets' / 'gameplay'} o clips de streamers con permiso.")
            sp = spoiler(meta.get("titulo", ""))
            if sp:
                raise Bloqueado(f"posible spoiler en el título («{sp}»)")
            if simular:
                fila["estado"] = f"simulación: @{meta['canal']} tiene {s['permiso']}; se descargaría y transcribiría"
                informe.append(fila)
                continue
            video = descargar(meta)
            palabras = transcribir(video)
            ruta_g = carpeta("guiones") / f"{meta['id']}.json"
            (carpeta("guiones") / f"{meta['id']}.transcripcion.txt").write_text(
                "\n".join(f"{s_:6.2f}–{e:6.2f}  {w}" for w, s_, e in palabras) or "(sin voz detectada)", encoding="utf-8")
            if not ruta_g.exists():
                ruta_g.write_text(json.dumps(plantilla(meta, palabras, video), ensure_ascii=False, indent=2), encoding="utf-8")
                fila["estado"] = f"falta el guion de la capa propia → {ruta_g}"
                informe.append(fila)
                continue
            g = json.loads(ruta_g.read_text(encoding="utf-8"))
            r = montar(meta, video, g, palabras, carpeta("render") / meta["id"], s["permiso"], prueba=prueba)
            hechos = exportar(meta, g, r, s, fecha, prueba=prueba)
            con.execute("INSERT OR REPLACE INTO pieza_fuentes VALUES(?,?,?,?)",
                        (f"stream-{meta['id']}", meta["id"], r["tramo"][0], r["tramo"][1]))
            con.commit()
            fila.update(estado="exportado", duracion=r["duracion"], archivos=[str(h) for h in hechos])
        except Bloqueado as e:
            fila["estado"] = "BLOQUEADO: " + str(e)
        informe.append(fila)
    return informe


def main():
    ap = argparse.ArgumentParser(description="Clips de directos de GTA 6 → TikTok/Shorts con capa propia (S0)")
    ap.add_argument("--urls", type=Path, help="archivo con una URL de clip por línea")
    ap.add_argument("--permiso", nargs=2, metavar=("CANAL", "NIVEL"), help="registra el nivel P0/P1/P2 de un streamer")
    ap.add_argument("--prueba", default="", help="enlace o ruta de la captura del OK (obligatorio para P1)")
    ap.add_argument("--streamers", action="store_true", help="lista los streamers y su nivel")
    ap.add_argument("--simular", action="store_true", help="comprueba permisos sin descargar ni montar nada")
    ap.add_argument("--prueba-tecnica", action="store_true",
                    help="render técnico con marca de agua en output/pruebas_tecnicas/ (nunca en la carpeta de publicación)")
    a = ap.parse_args()
    if a.permiso:
        s = poner_permiso(db.connect(), a.permiso[0], a.permiso[1].upper(), a.prueba)
        print(f"✔ @{s['id']}: {s['permiso']} · prueba: {s['prueba_permiso'] or '—'}")
    elif a.streamers:
        for r in db.connect().execute("SELECT * FROM streamers ORDER BY permiso, id"):
            print(f"{r['permiso']}  @{r['id']:<24} {r['url'] or ''}  prueba: {r['prueba_permiso'] or '—'}")
    elif a.urls:
        for f in procesar(a.urls, simular=a.simular, prueba=a.prueba_tecnica):
            print(json.dumps(f, ensure_ascii=False))
    else:
        ap.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
