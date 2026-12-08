"""Mantiene al día los datos del Radar en tu Mac mientras el Estudio está abierto.

El Radar corre cada hora en GitHub Actions y guarda su base de datos en la rama «data». Antes había que bajarla a
mano (python tools/descargar_datos.py) y, si no, el Estudio enseñaba datos viejos (alertas y estadísticas vacías).
Ahora el Estudio la descarga al arrancar y luego cada hora. Si falla (sin internet), sigue con la copia que tenía y
lo apunta en estado() para que la web lo avise.
"""
from __future__ import annotations

import os
import subprocess
import threading
import time
from datetime import datetime, timezone

from radar.config import DATA_DIR, ROOT

CADA_SEGUNDOS = 3600
_estado = {"ultima": None, "error": None}


def descargar() -> bool:
    """Baja data/radar.db de la rama «data». Escribe primero a un temporal y lo cambia de golpe (nunca a medias)."""
    if os.environ.get("PC_RAIZ_PRUEBAS"):   # las pruebas no tocan tus datos
        return False
    try:
        subprocess.run(["git", "fetch", "--depth", "1", "origin", "data"], cwd=ROOT, check=True,
                       capture_output=True, timeout=120)
        db = subprocess.run(["git", "show", "FETCH_HEAD:data/radar.db"], cwd=ROOT, check=True,
                            capture_output=True, timeout=120).stdout
        if len(db) < 10_000:
            raise RuntimeError("la copia descargada está vacía")
        DATA_DIR.mkdir(exist_ok=True)
        tmp = DATA_DIR / "radar.db.descargando"
        tmp.write_bytes(db)
        os.replace(tmp, DATA_DIR / "radar.db")
        _estado.update(ultima=datetime.now(timezone.utc).isoformat(timespec="seconds"), error=None)
        return True
    except (subprocess.SubprocessError, OSError, RuntimeError) as e:
        _estado["error"] = f"No se pudieron bajar los datos del Radar ({e.__class__.__name__}). Sigo con la copia anterior."
        return False


def estado() -> dict:
    return dict(_estado)


def arrancar_hilo() -> threading.Thread:
    def bucle():
        while True:
            descargar()
            time.sleep(CADA_SEGUNDOS)
    h = threading.Thread(target=bucle, name="actualizar-radar", daemon=True)
    h.start()
    return h
