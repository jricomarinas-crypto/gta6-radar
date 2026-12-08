"""Vídeo de fondo real.

Fuentes, por orden:
0. TU GAMEPLAY de GTA 6 en assets/gameplay/ (grabado por Javier desde el lanzamiento). Es la única excepción a la
   regla «nada de material del juego»: es tuyo. Tráilers y vídeos de otros creadores siguen prohibidos.
   Si una escena pide "broll": "persecución", se elige el clip cuyo nombre coincida (persecucion-coche.mp4).
1. API de Pexels (gratis, licencia que permite uso comercial) si hay PEXELS_API_KEY en .env.
   Los clips se guardan en assets/broll/_pexels/ (fuera de git) con autor, URL y licencia en creditos.json,
   así que nunca se descarga dos veces lo mismo.
2. Tus propios clips en assets/broll/*.mp4.
3. Nada → la pieza usa el fondo gráfico de siempre y se avisa (nunca falla en silencio).

Nunca entra material con «GTA», «Rockstar», «gameplay»… en el título o la URL (config: fabrica.broll.excluir).
"""
from __future__ import annotations

import json
import random
import subprocess
from pathlib import Path

import requests

from radar.config import ROOT, cfg, env

CARPETA = ROOT / "assets" / "broll"
GAMEPLAY = ROOT / "assets" / "gameplay"
EXT_VIDEO = (".mp4", ".mov", ".m4v", ".webm")
CACHE = CARPETA / "_pexels"
API = "https://api.pexels.com/videos/search"
LICENCIA = "Pexels License (uso comercial permitido, sin atribución obligatoria)"


def _conf() -> dict:
    return cfg().get("fabrica", {}).get("broll", {}) or {}


def excluido(texto: str) -> bool:
    t = (texto or "").lower()
    return any(p in t for p in _conf().get("excluir", ["gta", "rockstar", "gameplay", "game", "trailer"]))


def _creditos() -> dict:
    f = CACHE / "creditos.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _guardar_creditos(c: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "creditos.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")


def _mejor_archivo(video: dict) -> dict | None:
    """El archivo vertical más cercano a 1080×1920 (sin pasarse mucho de tamaño)."""
    vert = [f for f in video.get("video_files", []) if f.get("height") and f.get("width")
            and f["height"] > f["width"] and f["height"] >= 1280 and f.get("file_type") == "video/mp4"]
    return min(vert, key=lambda f: abs(f["height"] - 1920)) if vert else None


def buscar_pexels(busqueda: str, cuantos: int) -> list[Path]:
    """Descarga (si no están ya) hasta `cuantos` clips verticales para esa búsqueda."""
    clave = env("PEXELS_API_KEY")
    creditos = _creditos()
    ya = [CACHE / f"{vid}.mp4" for vid, c in creditos.items() if c.get("busqueda") == busqueda and (CACHE / f"{vid}.mp4").exists()]
    if len(ya) >= cuantos or not clave:
        return ya[:cuantos]
    r = requests.get(API, params={"query": busqueda, "orientation": "portrait", "size": "medium", "per_page": 15},
                     headers={"Authorization": clave}, timeout=30)
    r.raise_for_status()
    out = list(ya)
    for v in r.json().get("videos", []):
        if len(out) >= cuantos:
            break
        vid = str(v["id"])
        if vid in creditos or excluido(v.get("url", "")) or excluido(busqueda):
            continue
        f = _mejor_archivo(v)
        if not f:
            continue
        CACHE.mkdir(parents=True, exist_ok=True)
        destino = CACHE / f"{vid}.mp4"
        with requests.get(f["link"], stream=True, timeout=120) as d:
            d.raise_for_status()
            with open(destino, "wb") as fh:
                for trozo in d.iter_content(1 << 20):
                    fh.write(trozo)
        creditos[vid] = {"busqueda": busqueda, "autor": (v.get("user") or {}).get("name", ""),
                         "autor_url": (v.get("user") or {}).get("url", ""), "url": v.get("url", ""), "licencia": LICENCIA}
        out.append(destino)
    _guardar_creditos(creditos)
    return out


# ------------------------------------------------------------------ Pixabay (alternativa gratis a Pexels)
# A 8-dic-2026 Pexels tiene «pausada» la emisión de claves nuevas; Pixabay da clave gratis al crear cuenta.
# Licencia de Pixabay: uso comercial permitido sin atribución obligatoria; su API pide indicar de dónde salen los
# vídeos (lo hacemos en el texto de publicación) y no enlazarlos en caliente (los descargamos a la caché).
CACHE_PIXABAY = CARPETA / "_pixabay"
API_PIXABAY = "https://pixabay.com/api/videos/"
LICENCIA_PIXABAY = "Pixabay Content License (uso comercial permitido, sin atribución obligatoria)"


def _creditos_pixabay() -> dict:
    f = CACHE_PIXABAY / "creditos.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def buscar_pixabay(busqueda: str, cuantos: int) -> list[Path]:
    """Hasta `cuantos` clips de Pixabay para la búsqueda (de la caché si ya están)."""
    clave = env("PIXABAY_API_KEY")
    creditos = _creditos_pixabay()
    ya = [CACHE_PIXABAY / f"{vid}.mp4" for vid, c in creditos.items()
          if c.get("busqueda") == busqueda and (CACHE_PIXABAY / f"{vid}.mp4").exists()]
    if len(ya) >= cuantos or not clave:
        return ya[:cuantos]
    r = requests.get(API_PIXABAY, params={"key": clave, "q": busqueda[:100], "safesearch": "true", "per_page": 20},
                     timeout=30)
    r.raise_for_status()
    out = list(ya)
    for v in r.json().get("hits", []):
        if len(out) >= cuantos:
            break
        vid = str(v["id"])
        if vid in creditos or excluido(v.get("pageURL", "")) or excluido(v.get("tags", "")) or excluido(busqueda):
            continue
        tam = v.get("videos") or {}
        f = next((tam[k] for k in ("large", "medium") if (tam.get(k) or {}).get("url") and tam[k].get("height", 0) >= 720),
                 None)
        if not f:
            continue
        CACHE_PIXABAY.mkdir(parents=True, exist_ok=True)
        destino = CACHE_PIXABAY / f"{vid}.mp4"
        with requests.get(f["url"], stream=True, timeout=120) as d:
            d.raise_for_status()
            with open(destino, "wb") as fh:
                for trozo in d.iter_content(1 << 20):
                    fh.write(trozo)
        creditos[vid] = {"busqueda": busqueda, "autor": v.get("user", ""), "url": v.get("pageURL", ""),
                         "licencia": LICENCIA_PIXABAY}
        out.append(destino)
    CACHE_PIXABAY.mkdir(parents=True, exist_ok=True)
    (CACHE_PIXABAY / "creditos.json").write_text(json.dumps(creditos, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def _norm(t: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def carpeta_propia() -> Path:
    """Clips propios de fondo del canal: assets/broll/ en GTA; cada canal puede tener la suya (fabrica.broll.carpeta)."""
    return ROOT / _conf().get("carpeta", "assets/broll")


def gameplay_propio() -> list[Path]:
    if not GAMEPLAY.is_dir() or not cfg().get("fabrica", {}).get("usar_gameplay", True):
        return []
    return sorted(p for p in GAMEPLAY.iterdir() if p.suffix.lower() in EXT_VIDEO and not p.name.startswith("."))


def _elegir_gameplay(clips: list[Path], n: int, pedidas: list, rng) -> list[Path]:
    """Un clip por tramo: el que coincida con lo que pide la escena (por nombre de archivo) o, si no, rotando."""
    orden = clips[:]
    rng.shuffle(orden)
    out = []
    for i in range(n):
        q = pedidas[i] if i < len(pedidas) and pedidas[i] else None
        palabras = [w for w in _norm(q).replace("-", " ").split() if len(w) >= 4] if q else []
        hits = [c for c in clips if palabras and any(w in _norm(c.stem) for w in palabras)]
        elegido = hits[i % len(hits)] if hits else orden[i % len(orden)]
        if out and elegido == out[-1] and len(clips) > 1 and not hits:  # no repetir el mismo clip dos tramos seguidos
            elegido = orden[(i + 1) % len(orden)]
        out.append(elegido)
    return out


def credito(clip: Path) -> dict:
    from . import biblioteca
    if biblioteca.OFICIAL in clip.parents:
        return biblioteca.credito(clip)
    if clip.parent == GAMEPLAY:
        return {"fuente": "gameplay propio", "archivo": clip.name}
    if clip.parent == CACHE:
        return {**_creditos().get(clip.stem, {}), "fuente": "Pexels"}
    if clip.parent == CACHE_PIXABAY:
        return {**_creditos_pixabay().get(clip.stem, {}), "fuente": "Pixabay"}
    return {"fuente": "propio", "archivo": clip.name}


def elegir(n: int, semilla: str, por_escena: list[str | None] | None = None,
           textos: list[str] | None = None) -> tuple[list[Path], str]:
    """n clips para n tramos. Devuelve (clips, motivo). Lista vacía = usar el fondo gráfico.
    textos: lo que se dice en cada tramo; con él se elige de la biblioteca de GTA 6 (tu gameplay + material oficial
    si fabrica.material_oficial es true) la imagen o el clip que corresponde a cada frase."""
    from . import biblioteca
    busquedas = _conf().get("busquedas") or ["Miami beach"]
    rng = random.Random(semilla)  # variación por pieza, pero reproducible
    pedidas = list(por_escena or [None] * n)
    if textos and biblioteca.disponibles():
        elegidos = biblioteca.elegir([f"{t} {pedidas[i] or ''}" if i < len(pedidas) else t for i, t in enumerate(textos)],
                                     semilla)
        oficial = any(biblioteca.OFICIAL in p.parents for p in elegidos)
        propio = any(biblioteca.GAMEPLAY in p.parents for p in elegidos)
        partes = (["gameplay propio"] if propio else []) + (["material oficial de Rockstar"] if oficial else [])
        return elegidos, "GTA 6: " + " y ".join(partes)
    propio = gameplay_propio()
    if propio:  # el gameplay de Javier manda: el vídeo entero con imágenes del juego
        return _elegir_gameplay(propio, n, pedidas, rng), "gameplay propio de GTA 6"
    clips: list[Path] = []
    motivo = ""
    pixabay = not env("PEXELS_API_KEY") and (env("PIXABAY_API_KEY") or any(CACHE_PIXABAY.glob("*.mp4")))
    if env("PEXELS_API_KEY") or any(CACHE.glob("*.mp4")) or pixabay:
        try:
            pool: dict[str, list[Path]] = {}
            orden = busquedas[:]
            rng.shuffle(orden)
            for i in range(n):
                q = pedidas[i] if i < len(pedidas) and pedidas[i] else orden[i % len(orden)]
                if q not in pool:
                    pool[q] = buscar_pixabay(q, 4) if pixabay else buscar_pexels(q, 4)
                    rng.shuffle(pool[q])
                if pool[q]:
                    clips.append(pool[q][i % len(pool[q])])
        except requests.RequestException as e:
            motivo = f"{'Pixabay' if pixabay else 'Pexels'} no respondió ({e.__class__.__name__}); "
            clips = []
    if not clips:
        propios = sorted(p for p in carpeta_propia().glob("*.mp4") if not excluido(p.name))
        if propios:
            rng.shuffle(propios)
            clips = [propios[i % len(propios)] for i in range(n)]
    if not clips:
        return [], motivo + "sin PEXELS_API_KEY ni PIXABAY_API_KEY ni clips propios: se usa el fondo gráfico"
    return clips, motivo + "vídeo real de fondo"


def _duracion(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip() or 0)
    except ValueError:
        return 0.0


def preparar_fondo(clips: list[Path], duraciones: list[float], salida: Path, transicion: float = 0.25) -> Path:
    """Une los clips en una pista vertical 1080×1920 de la duración exacta: zoom lento, color uniforme, viñeta y
    transiciones cortas (fundido de 0,25 s) entre clips. Los cortes caen donde cambia la frase."""
    cmd = ["ffmpeg", "-y", "-v", "error"]
    fc = []
    n = len(clips)
    from . import biblioteca
    for i, (c, d) in enumerate(zip(clips, duraciones)):
        d = max(0.4, d) + (transicion if i < n - 1 else 0)  # cada clip dura un poco más para el fundido
        imagen = c.suffix.lower() in biblioteca.EXT_IMG
        if imagen:  # captura fija: recorte vertical guardado y zoom lento (efecto Ken Burns)
            cmd += ["-loop", "1", "-framerate", "30", "-t", f"{d:.3f}", "-i", str(biblioteca.vertical(c))]
        else:
            cmd += ["-stream_loop", "-1", "-t", f"{d:.3f}", "-i", str(c)]
        vel = "0.0016" if imagen else "0.0006"
        lento = ""
        if not imagen:  # un plano corto se ralentiza (hasta ×2, a cámara lenta) antes de repetirse
            dur = _duracion(c)
            if 0 < dur < d:
                lento = f"setpts={min(2.0, d / dur):.3f}*PTS,"
        fc.append(f"[{i}:v]{lento}scale=1188:2112:force_original_aspect_ratio=increase,crop=1188:2112,"
                  f"zoompan=z='min(1.0+{vel}*on,1.10)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"
                  f"trim=duration={d:.3f},setpts=PTS-STARTPTS,eq=brightness=-0.06:saturation=1.10:contrast=1.04,"
                  f"vignette=PI/5,setsar=1,format=yuv420p[c{i}]")
    if n == 1:
        fc.append("[c0]null[v]")
    else:
        acc, offset = "c0", 0.0
        for i in range(1, n):
            offset += max(0.4, duraciones[i - 1])
            fuera = "v" if i == n - 1 else f"x{i}"
            fc.append(f"[{acc}][c{i}]xfade=transition=fade:duration={transicion}:offset={offset:.3f}[{fuera}]")
            acc = fuera
    cmd += ["-filter_complex", ";".join(fc), "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", str(salida)]
    subprocess.run(cmd, check=True)
    return salida
