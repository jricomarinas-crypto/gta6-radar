"""Carga de configuración por capas (config.yaml + nichos/<canal>/nicho.yaml) y variables de entorno (.env / Secrets)."""
from __future__ import annotations

import os
import threading
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
DB_PATH = DATA_DIR / "radar.db"


def _load_dotenv() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


NICHOS_DIR = ROOT / "nichos"


def _leer_yaml(ruta: Path) -> dict:
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _fusionar(base: dict, encima: dict) -> dict:
    """Mezcla dos diccionarios: lo de «encima» gana; los diccionarios anidados se mezclan clave a clave."""
    out = dict(base)
    for k, v in encima.items():
        out[k] = _fusionar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


_local = threading.local()


@contextmanager
def usar_nicho(nicho: str | None):
    """Mientras dure el bloque, cfg() sin argumento devuelve la configuración de ese canal (solo en este hilo).
    Lo usan el Estudio y la cola de vídeos para fabricar y exportar cada pieza con los datos de SU canal."""
    antes = getattr(_local, "nicho", None)
    _local.nicho = (nicho or "").strip().lower() or None
    try:
        yield
    finally:
        _local.nicho = antes


def nicho_activo(nicho: str | None = None) -> str:
    """Qué canal (nicho) se usa: el que se pasa, si no el de usar_nicho(), si no la variable PC_NICHO,
    si no nicho_por_defecto, si no «gta»."""
    return (nicho or getattr(_local, "nicho", None) or os.environ.get("PC_NICHO") or _leer_yaml(ROOT / "config.yaml").get("nicho_por_defecto")
            or "gta").strip().lower()


def nichos() -> list[dict]:
    """Lista de canales con su ficha básica (id, nombre, activo, prioridad), los activos primero."""
    out = []
    for d in sorted(p for p in NICHOS_DIR.iterdir() if (p / "nicho.yaml").exists()) if NICHOS_DIR.exists() else []:
        n = _leer_yaml(d / "nicho.yaml")
        marca = n.get("marca") or {}
        out.append({"id": n.get("id", d.name), "nombre": (n.get("canal") or {}).get("nombre", d.name),
                    "activo": bool(n.get("activo", False)), "prioridad": n.get("prioridad"),
                    "color": marca.get("color", "#A1A1AA"), "icono": marca.get("icono", "•")})
    # primero los activos, luego por prioridad (1, 2, 3…); «mantenimiento» (GTA) va delante de los números
    return sorted(out, key=lambda n: (not n["activo"], n["prioridad"] if isinstance(n["prioridad"], int)
                                      else (0 if n["prioridad"] else 99), n["id"]))


@lru_cache(maxsize=16)
def _cfg(nicho: str) -> dict:
    ruta = NICHOS_DIR / nicho / "nicho.yaml"
    if not ruta.exists():
        raise SystemExit(f"No existe el canal «{nicho}» (falta {ruta.relative_to(ROOT)}).")
    propio = _leer_yaml(ruta)
    # una ficha puede heredar de una plantilla de tema (nichos/_plantillas/<plantilla>.yaml): lo de la ficha manda
    plantilla = _leer_yaml(NICHOS_DIR / "_plantillas" / f"{propio['plantilla']}.yaml") if propio.get("plantilla") else {}
    capas = [_leer_yaml(ROOT / "config.yaml"), _leer_yaml(NICHOS_DIR / "_base.yaml"), plantilla, propio]
    out: dict = {}
    for c in capas:
        out = _fusionar(out, c)
    out["nicho"] = nicho
    return out


def cfg(nicho: str | None = None) -> dict:
    """Configuración por capas: config.yaml (común) → nichos/_base.yaml → plantilla del tema → nichos/<nicho>/nicho.yaml.
    Sin nicho se usa nicho_activo() (por defecto «gta», que da lo mismo que el antiguo config.yaml)."""
    return _cfg(nicho_activo(nicho))


cfg.cache_clear = _cfg.cache_clear  # type: ignore[attr-defined]


def env(name: str, required: bool = False) -> str | None:
    val = os.environ.get(name) or None
    if required and not val:
        raise SystemExit(
            f"Falta la variable {name}. Añádela en GitHub → Settings → Secrets → Actions "
            f"(o en el archivo .env si lo ejecutas en tu ordenador)."
        )
    return val
