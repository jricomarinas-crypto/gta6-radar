"""Director de contenido (Fase 2 del prompt maestro): cada día responde «¿qué creo hoy y por qué?» entre todos los
canales activos, con la puntuación desglosada para que Rico solo tenga que aprobar.

Entradas (cada una puede fallar sin tumbar el plan; si falla, sale una alerta y se sigue con las demás):
  1. Agenda de cada canal (nicho.yaml → agenda): actualidad con fuente y fecha que se añade al escribir la ficha
     o al investigar (por ejemplo, un dato del INE o una efeméride del IGN).
  2. Radar de GTA (data/radar.db): noticias recientes con fuente y fecha.
  3. Lo ya hecho en el Estudio (data/estudio.db): para la frescura, los huecos de cada canal y la variedad.
  4. Riesgo y esfuerzo de cada canal e idea (fabrica/cumplimiento.py y la propia idea).

Puntuación 0-100 = suma ponderada de factores 0-1 (pesos en config.yaml → director.pesos, editables):
  tracción, encaje, frescura, retención, evidencia, esfuerzo, diversidad (suman) y riesgo (resta).
Sin fuente con URL y fecha, la idea no pasa (va a «descartadas y por qué»).

El aprendizaje a 7 y 30 días necesita métricas reales (Mi canal): cada plan se guarda en la tabla director_planes con
su previsión para poder compararla cuando haya datos. Hasta entonces los pesos no se tocan solos.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher
from zoneinfo import ZoneInfo

from fabrica import cumplimiento
from radar.config import DATA_DIR, cfg, nichos, usar_nicho

from . import db
from .ideas import PLATAFORMAS, VARIANTES, slug

MADRID = ZoneInfo("Europe/Madrid")
PESOS_DEFECTO = {"traccion": 20, "encaje": 15, "frescura": 15, "retencion": 15, "evidencia": 20, "esfuerzo": 5,
                 "diversidad": 10, "riesgo": 10}
NOMBRES = {"traccion": "Tracción", "encaje": "Encaje con el canal", "frescura": "Frescura",
           "retencion": "Potencial de retención", "evidencia": "Evidencia", "esfuerzo": "Esfuerzo y coste",
           "diversidad": "Diversidad", "riesgo": "Riesgo (resta)"}
ESFUERZO = {"bajo": 1.0, "medio": 0.6, "alto": 0.3}
RIESGO = {"bajo": 0.0, "medio": 0.4, "alto": 1.0}
MODOS = {"sugerir": "Solo sugerir", "borrador": "Preparar borrador", "completo": "Producir completo hasta aprobación"}

SCHEMA = """CREATE TABLE IF NOT EXISTS director_planes (
    fecha TEXT, idea_id TEXT, nicho TEXT, titulo TEXT, puntuacion REAL, desglose TEXT, elegida INTEGER,
    motivo TEXT, creado_en TEXT, PRIMARY KEY (fecha, idea_id))"""


def pesos() -> dict:
    p = {**PESOS_DEFECTO, **((cfg().get("director") or {}).get("pesos") or {})}
    return {k: float(v) for k, v in p.items() if k in PESOS_DEFECTO}


def _fecha(txt) -> date | None:
    try:
        return datetime.fromisoformat(str(txt)[:10]).date()
    except ValueError:
        return None


# ------------------------------------------------------------------ candidatos
def _de_agenda(nicho: str, hoy: date) -> list[dict]:
    """Ideas de la agenda de un canal (nicho.yaml → agenda), dentro de su ventana desde/hasta."""
    out = []
    for a in cfg().get("agenda") or []:
        desde, hasta = _fecha(a.get("desde")) or date.min, _fecha(a.get("hasta")) or date.max
        if not (desde <= hoy <= hasta) or not a.get("titulo"):
            continue
        out.append({"id": f"{nicho}-{slug(a['titulo'], 40)}", "nicho": nicho, "titulo": a["titulo"],
                    "angulo": a.get("angulo", ""), "ganchos": a.get("ganchos", [])[:2],
                    "variante": a.get("formato", "ultima_hora"), "duracion": int(a.get("duracion", 35)),
                    "plataformas": a.get("plataformas") or cfg()["fabrica"].get("plataformas_por_defecto", []),
                    "por_que": a.get("por_que", ""), "fuente": a.get("fuente") or {}, "fecha": a.get("fecha"),
                    "traccion": a.get("traccion"), "esfuerzo": a.get("esfuerzo", "medio"), "origen": "agenda del canal"})
    return out


def _del_radar_gta(hoy: date) -> list[dict]:
    """Noticias recientes del Radar de GTA como ideas (con fuente y fecha)."""
    ruta = DATA_DIR / "radar.db"
    if not ruta.exists():
        raise RuntimeError("no hay datos del Radar de GTA (data/radar.db)")
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    try:
        filas = con.execute("SELECT source, title, url, published_at FROM news WHERE title IS NOT NULL "
                            "ORDER BY published_at DESC LIMIT 6").fetchall()
    finally:
        con.close()
    out = []
    for f in filas:
        out.append({"id": "gta-" + slug(f["title"], 40), "nicho": "gta", "titulo": f["title"],
                    "angulo": "Qué significa para quien juega, sin spoilers", "ganchos": [],
                    "variante": "ultima_hora", "duracion": 30, "plataformas": ["tiktok", "shorts"],
                    "por_que": f"Noticia de {f['source']} detectada por el Radar",
                    "fuente": {"titulo": f["source"], "url": f["url"]}, "fecha": (f["published_at"] or "")[:10],
                    "traccion": None, "esfuerzo": "medio", "origen": "Radar de GTA"})
    return out


# ------------------------------------------------------------------ puntuación
def _parecido(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def factores(idea: dict, hechas: list[str], hoy: date) -> dict:
    c = cfg()
    variantes = (c.get("contenido") or {}).get("variantes") or list(VARIANTES)
    f = {}
    f["traccion"] = float(idea["traccion"]) if isinstance(idea.get("traccion"), (int, float)) else 0.5
    f["encaje"] = 1.0 if idea["variante"] in variantes else 0.3
    f["frescura"] = round(1 - max((_parecido(idea["titulo"], t) for t in hechas), default=0), 2)
    g = idea.get("ganchos") or []
    f["retencion"] = round((min(len(g), 2) / 2 * 0.4) + (0.3 if g and len(g[0].split()) <= 6 else 0)
                           + (0.3 if idea["duracion"] <= 45 else 0.1), 2)
    url = str((idea.get("fuente") or {}).get("url") or "")
    fd = _fecha(idea.get("fecha"))
    if not url.startswith("https://") or not fd:
        f["evidencia"] = 0.0
    else:
        dias = abs((hoy - fd).days)
        f["evidencia"] = 1.0 if dias <= 14 else 0.6 if dias <= 45 else 0.3
    f["esfuerzo"] = ESFUERZO.get(idea.get("esfuerzo", "medio"), 0.6)
    f["riesgo"] = RIESGO[cumplimiento.nivel_riesgo(c)]
    return f


def puntuar(f: dict, p: dict) -> tuple[float, dict]:
    total_pos = sum(v for k, v in p.items() if k != "riesgo")
    desglose = {k: round(f.get(k, 0) * p[k] * 100 / total_pos, 1) for k in p if k != "riesgo"}
    desglose["riesgo"] = -round(f.get("riesgo", 0) * p["riesgo"] * 100 / total_pos, 1)
    return max(0.0, min(100.0, round(sum(desglose.values()), 1))), desglose


# ------------------------------------------------------------------ plan
def _hechas(con) -> dict[str, list[tuple[str, str]]]:
    """Por canal: [(título, fecha de creación)] de las piezas del Estudio, de la más nueva a la más vieja."""
    out: dict[str, list] = {}
    for r in con.execute("SELECT COALESCE(nicho,'gta') n, idea, creado_en FROM trabajos ORDER BY creado_en DESC"):
        out.setdefault(r["n"], []).append(((json.loads(r["idea"]) if r["idea"] else {}).get("titulo", ""), r["creado_en"]))
    return out


def plan_del_dia(con=None, hoy: date | None = None, n: int = 5, guardar: bool = True) -> dict:
    hoy = hoy or datetime.now(MADRID).date()
    con = con or db.connect()
    con.execute(SCHEMA)
    descartadas_ids = db.descartadas(con)
    hechas = _hechas(con)
    p = pesos()
    alertas, candidatas, canales = [], [], []
    activos = [x for x in nichos() if x["activo"]]
    for ch in activos:
        with usar_nicho(ch["id"]):
            c = cfg()
            ult = (hechas.get(ch["id"]) or [("", None)])[0][1]
            dias = (hoy - _fecha(ult)).days if _fecha(ult) else None
            canales.append({"id": ch["id"], "nombre": ch["nombre"], "riesgo": cumplimiento.nivel_riesgo(c),
                            "color": ch["color"], "icono": ch["icono"],
                            "modo": MODOS.get(c.get("autonomia", "sugerir"), "Solo sugerir"),
                            "ultima_pieza": (ult or "")[:10] or None, "dias_sin_pieza": dias,
                            "cadencia": (c.get("cadencia") or {}).get("shorts_por_semana")})
            fuentes = [("agenda", lambda: _de_agenda(ch["id"], hoy))]
            if ch["id"] == "gta":
                fuentes.append(("Radar de GTA", lambda: _del_radar_gta(hoy)))
            for nombre, fn in fuentes:
                try:
                    items = fn()
                except Exception as e:  # noqa: BLE001 — una fuente caída no tumba el plan
                    alertas.append(f"{ch['nombre']}: falló «{nombre}» ({e}). Sigo con las demás fuentes.")
                    continue
                for it in items:
                    if it["id"] in descartadas_ids:
                        continue
                    f = factores(it, [t for t, _ in hechas.get(ch["id"], [])[:20]], hoy)
                    it["_f"], it["_dias"] = f, dias
                    it["riesgo"] = canales[-1]["riesgo"]
                    it["controles"] = _controles(c)
                    it["variante_nombre"] = VARIANTES.get(it["variante"], ("", it["variante"]))[1]
                    it["plataformas"] = [x for x in it["plataformas"] if x in PLATAFORMAS]
                    candidatas.append(it)

    elegidas, descartes, usados_n, usados_v = [], [], set(), set()
    pendientes = list(candidatas)
    while pendientes:
        for it in pendientes:   # la diversidad depende de lo ya elegido: se recalcula en cada vuelta
            dias = it["_dias"]
            hueco = 1.0 if dias is None else min(dias / 7, 1.0)
            it["_f"]["diversidad"] = round(0.4 * (it["nicho"] not in usados_n) + 0.2 * (it["variante"] not in usados_v)
                                           + 0.4 * hueco, 2)
            it["puntuacion"], it["desglose"] = puntuar(it["_f"], p)
        pendientes.sort(key=lambda x: -x["puntuacion"])
        it = pendientes.pop(0)
        motivo = None
        if it["_f"]["evidencia"] == 0:
            motivo = "Sin fuente con URL y fecha: no pasa (regla «sin fuente no hay idea»)."
        elif any(_parecido(it["titulo"], e["titulo"]) >= 0.8 for e in elegidas):
            motivo = "Demasiado parecida a otra idea del plan: prueba otro ángulo."
        elif sum(e["nicho"] == it["nicho"] for e in elegidas) >= 2:
            motivo = "Ya hay 2 ideas de este canal hoy (variedad entre canales)."
        elif len(elegidas) >= n:
            motivo = "Puntuación más baja que las elegidas."
        if motivo:
            descartes.append({**_publica(it), "motivo": motivo})
            continue
        elegidas.append(it)
        usados_n.add(it["nicho"])
        usados_v.add(it["variante"])

    plan = {"fecha": hoy.isoformat(), "pesos": p, "nombres": NOMBRES, "canales": canales, "alertas": alertas,
            "ideas": [_publica(i) for i in elegidas], "descartadas": descartes,
            "semana": plan_semanal(canales, hoy)}
    if guardar:
        ahora = datetime.now(MADRID).isoformat(timespec="seconds")
        for i, elegida in [(x, 1) for x in plan["ideas"]] + [(x, 0) for x in descartes]:
            con.execute("INSERT OR REPLACE INTO director_planes VALUES (?,?,?,?,?,?,?,?,?)",
                        (plan["fecha"], i["id"], i["nicho"], i["titulo"], i["puntuacion"],
                         json.dumps(i["desglose"]), elegida, i.get("motivo"), ahora))
        con.commit()
    return plan


def _controles(c: dict) -> list[str]:
    out = ["fuente y fecha en cada cifra", "control de variedad"]
    legal = c.get("legal") or {}
    if legal.get("aviso_en_pantalla"):
        out.append("aviso legal en pantalla")
    if cumplimiento.revision_reforzada(c):
        out.append("revisión humana reforzada al aprobar")
    out.append("etiqueta de IA según lo que lleve el vídeo")
    return out


def _publica(it: dict) -> dict:
    return {k: v for k, v in it.items() if not k.startswith("_")}


def plan_semanal(canales: list[dict], hoy: date) -> list[dict]:
    """Reparte la semana entre canales según su cadencia (shorts por semana), sin repetir canal el mismo día si se puede."""
    huecos = []
    for ch in canales:
        huecos += [ch["nombre"]] * int(ch.get("cadencia") or 3)
    dias = [{"fecha": (hoy + timedelta(days=d)).isoformat(), "canales": []} for d in range(7)]
    for k, nombre in enumerate(huecos):
        libres = sorted(dias, key=lambda d: (nombre in d["canales"], len(d["canales"])))
        libres[0]["canales"].append(nombre)
    return dias
