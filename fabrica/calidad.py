"""Control de calidad (plan v2, H2 + skill video-viral §10).

- fallos: imagen, duración, volumen, gancho, etiqueta, fuente y RUMOR dicho por la voz.
- avisos (video-viral): primer fotograma solo con el gancho, cambio visual cada ≤ 3 s, silencios > 0,6 s,
  cajas de texto fuera de las zonas seguras y cierre en bucle. Salen del montaje (<vídeo>.montaje.json) y de ffmpeg.
Nada bloquea la pieza: se marca en el Estudio y en _revisar.md, y Javier decide.
"""
from __future__ import annotations

import json
import re
import unicodedata
import subprocess
from pathlib import Path

from radar.config import cfg

ETIQUETAS = ("CONFIRMADO", "REPORTADO", "ESTIMACIÓN", "RUMOR", "OPINIÓN")


def medir(video: Path) -> dict:
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(video)],
                       capture_output=True, text=True, check=True)
    info = json.loads(p.stdout)
    st = (info.get("streams") or [{}])[0]
    out = {"ancho": st.get("width"), "alto": st.get("height"), "duracion": float(info["format"]["duration"])}
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e.stderr)
    out["lufs"] = float(m[-1]) if m else None
    return out


def revisar(video: Path, guion: dict, plataforma: str) -> dict:
    conf = cfg().get("fabrica", {})
    m = medir(video)
    fallos = []
    if (m["ancho"], m["alto"]) != (1080, 1920):
        fallos.append(f"imagen {m['ancho']}×{m['alto']} (debe ser 1080×1920)")
    dur = conf.get("duraciones", {})
    rango = dur.get("tiktok_larga") if plataforma == "tiktok" and m["duracion"] >= 61 else dur.get(plataforma)
    if rango and not (rango[0] <= m["duracion"] <= rango[1]):
        fallos.append(f"dura {m['duracion']:.0f} s (para {plataforma}: {rango[0]}–{rango[1]} s)")
    objetivo = float(conf.get("volumen_lufs", -14))
    if m["lufs"] is None or abs(m["lufs"] - objetivo) > 2:
        fallos.append(f"volumen {m['lufs']} LUFS (objetivo {objetivo:g})")
    if not (guion.get("gancho") or "").strip():
        fallos.append("sin gancho en el primer segundo")
    if (guion.get("etiqueta") or "").upper() not in ETIQUETAS:
        fallos.append("sin etiqueta CONFIRMADO/REPORTADO/ESTIMACIÓN/RUMOR/OPINIÓN")
    if not any(str(f.get("url", "")).startswith("http") for f in guion.get("fuentes", [])):
        fallos.append("sin fuente con enlace")
    if guion.get("etiqueta", "").upper() == "RUMOR" and not any("rumor" in ln["texto"].lower() for ln in guion["lineas"]):
        fallos.append("es RUMOR pero la voz no lo dice")
    return {**m, "fallos": fallos, "avisos": avisos_viral(video, guion, m["duracion"]), "ok": not fallos}


SEGURA = (60, 210, 940, 1440)  # x0, y0, x1, y1 en 1080×1920 (skill video-viral §5)


def _palabras(texto: str) -> set[str]:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]+", t) if len(w) >= 5}


def silencios(video: Path, minimo: float = 0.6) -> list[tuple[float, float]]:
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af",
                        f"silencedetect=noise=-38dB:d={minimo}", "-f", "null", "-"], capture_output=True, text=True)
    ini = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e.stderr)]
    fin = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", e.stderr)]
    return list(zip(ini, fin))


def avisos_viral(video: Path, guion: dict, duracion: float) -> list[str]:
    avisos = []
    mj = video.with_suffix(".montaje.json")
    montaje = json.loads(mj.read_text(encoding="utf-8")) if mj.exists() else None
    if montaje is None:
        avisos.append("sin datos del montaje: no se han podido comprobar el primer fotograma, el ritmo ni las zonas seguras")
    else:
        if montaje.get("primer_fotograma") != "gancho":
            avisos.append("el primer fotograma no es solo el gancho: enseña ya el contenido")
        largos = [d for d in montaje.get("planos_s", []) if d > 3.05]
        if largos:
            avisos.append(f"{len(largos)} plano(s) de más de 3 s sin cambio visual (máx. {max(largos):.1f} s)")
        x0, y0, x1, y1 = montaje.get("segura") or SEGURA
        fuera = [c for c in montaje.get("cajas", []) if c[0] < x0 - 1 or c[1] < y0 - 1 or c[2] > x1 + 1 or c[3] > y1 + 1]
        if fuera:
            avisos.append(f"{len(fuera)} caja(s) de texto invaden las zonas que tapa TikTok (p. ej. {fuera[0]})")
    sil = [(a, b) for a, b in silencios(video) if a > 0.3 and b < duracion - 0.8]
    if sil:
        a, b = max(sil, key=lambda s: s[1] - s[0])
        avisos.append(f"{len(sil)} silencio(s) de más de 0,6 s (el mayor: {b - a:.1f} s en el segundo {a:.1f})")
    lineas = guion.get("lineas") or []
    if lineas:
        primera, ultima = lineas[0]["texto"], lineas[-1]["texto"]
        if not ultima.strip().endswith("?"):
            avisos.append("el cierre no termina en pregunta: comprueba que deja una recompensa o una pregunta")
        if not (_palabras(primera) & _palabras(ultima)):
            avisos.append("el cierre no conecta con la primera frase (no hace bucle)")
    return avisos
