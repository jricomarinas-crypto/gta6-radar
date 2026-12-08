"""Guarda una clave sin que aparezca en pantalla ni en el chat.

    python tools/guardar_clave.py PEXELS_API_KEY            → la guarda en .env (solo tu Mac; .env está fuera de git)
    python tools/guardar_clave.py YOUTUBE_API_KEY --github  → en .env y también en GitHub Secrets (para el Radar horario)

La clave se escribe a ciegas (no se ve al pegarla). Nunca se imprime ni se guarda en ningún otro sitio.
"""
from __future__ import annotations

import getpass
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERMITIDAS = {"PEXELS_API_KEY", "PIXABAY_API_KEY", "YOUTUBE_API_KEY", "YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"}


def guardar_en_env(nombre: str, valor: str, env: Path = ROOT / ".env") -> None:
    lineas = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
    lineas = [ln for ln in lineas if not ln.startswith(f"{nombre}=")] + [f"{nombre}={valor}"]
    env.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    env.chmod(0o600)   # solo tu usuario puede leerlo


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] not in PERMITIDAS:
        raise SystemExit(f"Uso: python tools/guardar_clave.py NOMBRE [--github]\nNombres: {', '.join(sorted(PERMITIDAS))}")
    nombre = args[0]
    valor = getpass.getpass(f"Pega {nombre} y pulsa Intro (no se verá): ").strip()
    if not valor or not re.fullmatch(r"[A-Za-z0-9_\-./]{10,300}", valor):
        raise SystemExit("Eso no parece una clave (vacía o con caracteres raros). No he guardado nada.")
    guardar_en_env(nombre, valor)
    print(f"✔ {nombre} guardada en .env (solo en tu Mac).")
    if "--github" in args:
        r = subprocess.run(["gh", "secret", "set", nombre], input=valor, text=True, capture_output=True, cwd=ROOT)
        print(f"✔ {nombre} guardada también en GitHub Secrets." if r.returncode == 0
              else f"✗ No se pudo guardar en GitHub ({r.stderr.strip()}). En .env sí está.")
    print("Reinicia el Estudio para que la use.")


if __name__ == "__main__":
    main()
