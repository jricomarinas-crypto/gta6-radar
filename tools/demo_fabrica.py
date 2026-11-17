"""Renderiza los guiones de ejemplo de la Fábrica y saca fotogramas para revisarlos (no toca el Estudio).

    python tools/demo_fabrica.py salida/            → los 3 demos de examples/guion_fabrica_demo_*.json
    python tools/demo_fabrica.py salida/ --tiempos 0 1.5 mitad

La voz es un tono simulado (como en las pruebas): sirve para ver el montaje, no para escucharlo.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
for p in ("/opt/homebrew/bin", "/opt/homebrew/opt/ffmpeg-full/bin"):  # ffmpeg con libass primero
    import os
    if Path(p).exists():
        os.environ["PATH"] = p + os.pathsep + os.environ["PATH"]

from fabrica import calidad, formatos, guion  # noqa: E402
from podcast import script, tts  # noqa: E402


def voz_simulada(lines, workdir: Path):
    workdir.mkdir(parents=True, exist_ok=True)
    out = []
    for i, ln in enumerate(lines):
        dur = 0.32 * len(ln["text"].split()) + 0.3
        wav = workdir / f"l{i:03d}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=330:duration={dur:.2f}",
                        "-ac", "1", "-ar", str(tts.SR), "-c:a", "pcm_s16le", str(wav)], check=True)
        with wave.open(str(wav)) as w:
            d = w.getnframes() / w.getframerate()
        out.append({**ln, "wav": str(wav), "duration": d, "words": tts._align(ln["text"], [], d)})
    return out


def render(ruta: Path, salida: Path, tiempos: list[str]) -> dict:
    g, _ = guion.validar(json.loads(ruta.read_text(encoding="utf-8")))
    p = guion.plano(g)
    work = salida / ruta.stem
    ep = {"segmentos": [{"lineas": [{"habla": ln["habla"], "texto": ln["texto"]} for ln in p["lineas"]]}]}
    lines = voz_simulada(script.flatten(ep), work / "voces")
    lines, total = tts.build_timeline(lines, work / "audio.wav")
    video, _ = formatos.montar(p, lines, work / "audio.wav", total, work / "render")
    for t in tiempos:
        s = total / 2 if t == "mitad" else float(t)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s:.2f}", "-i", str(video), "-frames:v", "1",
                        str(salida / f"{ruta.stem}_{t.replace('.', '_')}s.png")], check=True)
    q = calidad.revisar(video, p, "tiktok")
    return {"video": str(video), "duracion": round(total, 1), "fallos": q["fallos"], "avisos": q.get("avisos", [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("salida", type=Path)
    ap.add_argument("--tiempos", nargs="+", default=["0", "1.5", "mitad"])
    a = ap.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)
    for ruta in sorted((ROOT / "examples").glob("guion_fabrica_demo_*.json")):
        print(ruta.stem, json.dumps(render(ruta, a.salida, a.tiempos), ensure_ascii=False))


if __name__ == "__main__":
    main()
