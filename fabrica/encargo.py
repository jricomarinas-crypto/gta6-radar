"""Encargos que esperan guion (modo suscripción).

    python -m fabrica.encargo            → lista las piezas en la etapa Guion, con la ruta donde va su guion
    python -m fabrica.encargo a1b2c3     → detalle: idea, formato, reglas, esquema y dónde guardar el JSON
    python -m fabrica.encargo --validar ruta.json   → valida un guion sin guardarlo en ningún sitio
"""
from __future__ import annotations

import json
import sys

from estudio import db, flujo
from radar.config import cfg, usar_nicho

from . import guion

REGLAS = """REGLAS DEL GUION (megaprompt §9)
- Contenido 100 % propio: nada de otros creadores ni de Rockstar. Cero spoilers del final o de giros.
- Cada afirmación con etiqueta, fuente (URL) y fecha de consulta. Fuente oficial = CONFIRMADO; medio fiable = REPORTADO;
  sin confirmar = RUMOR (y la voz lo dice); interpretación = OPINIÓN. Muchas copias de lo mismo no son confirmaciones.
- 3 ganchos de tipos distintos (pregunta al país, dato con número, «esto no lo sabías», conflicto, cuenta atrás, error común).
- Estructura: gancho (0-2 s) → promesa (2-5 s) → desarrollo con un giro a mitad → cierre con pregunta.
- 6-10 escenas alternando leo (analista) y sofi (fan). Frases < 12 palabras. Español neutro latinoamericano. 25-45 s."""


def reglas(c: dict) -> str:
    """Las reglas de GTA tal cual; en otros canales, las mismas bases con su idioma, voces y controles."""
    if c.get("nicho") == "gta":
        return REGLAS
    from .cumplimiento import nivel_riesgo
    idioma = {"es-ES": "español de España", "es-419": "español neutro latinoamericano"}.get(
        c["canal"].get("idioma", ""), c["canal"].get("idioma", "español"))
    hosts = (c.get("podcast") or {}).get("presentadores") or []
    voces = " y ".join(f"{'narrador' if h['id'] == 'A' else 'narradora'} ({h.get('nombre')})" for h in hosts) or "narrador"
    return ("REGLAS DEL GUION (canal " + c["canal"]["nombre"] + f", riesgo {nivel_riesgo(c)})\n"
            "- Contenido 100 % propio: nada copiado de otros creadores. Toda cifra con etiqueta, fuente (URL) y fecha.\n"
            "- Etiquetas: CONFIRMADO (fuente oficial), REPORTADO (medio fiable), ESTIMACIÓN (cálculo propio con datos con "
            "fuente), RUMOR, OPINIÓN.\n"
            "- 3 ganchos de tipos distintos (pregunta, dato con número, promesa o conflicto); gancho en menos de 2 s.\n"
            "- Estructura: gancho → tensión → una sola idea → giro → cierre con pregunta.\n"
            f"- Voces: {voces}. Frases < 12 palabras. Idioma: {idioma}. 25-45 s.\n"
            + ("- Solo educativo: ni consejos personalizados ni promesas; nada de cripto.\n"
               if (c.get("legal") or {}).get("perfil") == "finanzas" else "")
            + ("- Riesgo alto: cada frase con cifra lleva su afirmación con fuente y fecha.\n"
               if nivel_riesgo(c) == "alto" else ""))


def main():
    args = sys.argv[1:]
    if args[:1] == ["--validar"]:
        try:
            g, avisos = guion.validar(json.loads(open(args[1], encoding="utf-8").read()))
        except guion.GuionNoValido as e:
            raise SystemExit(str(e))
        print(f"✔ Guion válido · hash {guion.hash_guion(g)}" + ("\nAvisos: " + "; ".join(avisos) if avisos else ""))
        return
    con = db.connect()
    if not args:
        pend = [flujo.estado(con, t["id"]) for t in db.trabajos(con)]
        pend = [p for p in pend if p["etapa"] == "Guion"]
        if not pend:
            print("No hay piezas esperando guion. (Aprueba la idea en el Estudio para pedirlo.)")
        for p in pend:
            print(f"{p['id']} · {p['formato']} {p['variante']} · {p['idea'].get('titulo')}\n   → {p['guion']['ruta']}"
                  + (f"\n   errores: {p['guion']['errores']}" if p["guion"]["errores"] else ""))
        return
    t = db.trabajo(con, args[0])
    if not t:
        raise SystemExit(f"No existe el encargo {args[0]}")
    with usar_nicho(t.get("nicho")):
        _detalle(con, t)


def _detalle(con, t: dict) -> None:
    st = flujo.estado(con, t["id"])
    c = cfg()
    print(f"ENCARGO {t['id']} · etapa: {st['etapa']} · {st['siguiente']}")
    print(f"Canal: {c['canal']['nombre']} ({c['nicho']}) · idioma {c['canal'].get('idioma', 'es')}"
          + (f" · aviso legal: {c['legal']['aviso_en_pantalla']}" if (c.get("legal") or {}).get("aviso_en_pantalla") else "")
          + (f"\nFuentes primarias del canal: {', '.join(c['fuentes_primarias'])}" if c.get("fuentes_primarias") else "")
          + (f"\nFrases prohibidas en este canal: {', '.join(c['contenido']['frases_prohibidas_extra'])}"
             if (c.get("contenido") or {}).get("frases_prohibidas_extra") else ""))
    print(f"Idea: {t['idea'].get('titulo')}\nPor qué ahora: {t['idea'].get('por_que')}\nOrigen: {t['idea'].get('origen')}")
    print(f"Formato: {t['formato']} · variante: {st['variante']} · plataformas: {', '.join(t['plataformas'])}")
    for f in t["idea"].get("fuentes", []):
        print(f"Señal (solo contexto, no es una fuente de hechos): {f.get('titulo')} {f.get('url')}")
    if t["idea"].get("dossier_id"):  # viene de una investigación: el guion usa ESTAS afirmaciones con ESTAS etiquetas
        i = t["idea"]
        print(f"\nDOSSIER v{i.get('dossier_n')} de la investigación {i.get('investigacion_id')} (verificado por Javier):")
        for a in i.get("afirmaciones", []):
            print(f"  [{a['etiqueta']}] {a['texto']} · {a['estado']}" + (f"\n      fuentes: {', '.join(a['fuentes'])}" if a["fuentes"] else ""))
        for x in i.get("no_afirmar", []):
            print(f"  [NO AFIRMAR · contradicho] {x}")
        for x in i.get("avisos", []):
            print(f"  Aviso: {x}")
        print("  Vuelve a comprobar la fecha de cada dato antes de escribir; si algo cambió, dilo y no lo cambies tú.")
    print("\n" + reglas(c) + "\n\nESQUEMA: ver la cabecera de fabrica/guion.py")
    print(f"\nGuárdalo en:\n  {flujo.ruta_guion(t)}\nY compruébalo con:\n  python -m fabrica.encargo --validar {flujo.ruta_guion(t)}")


if __name__ == "__main__":
    main()
