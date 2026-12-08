"""Controles comunes a todos los canales (Fase 1 del prompt maestro): nivel de riesgo, frases prohibidas,
etiqueta de IA por vídeo y control de variedad.

- Nivel de riesgo: «bajo | medio | alto» en nicho.yaml (riesgo). Si no se pone, finanzas, salud, política e
  infantil son «alto» solos (legal.perfil); el resto, «medio».
- Riesgo alto: toda frase con cifras necesita su afirmación con fuente y fecha, y aprobar el vídeo exige confirmar
  la revisión humana (datos, aviso legal y etiqueta de IA).
- Etiqueta de IA (ai_disclosure): se calcula sola con lo que lleva el vídeo y se confirma al aprobar.
- Variedad: aviso a la 2.ª pieza seguida con el mismo formato en un canal y a la 3.ª otro más fuerte (con
  variedad.bloquear: true en config.yaml o en la ficha, la 3.ª se bloquea); títulos casi iguales, aviso.
"""
from __future__ import annotations

import json
import re
from difflib import SequenceMatcher

from radar.config import cfg

PERFILES_ALTO = {"finanzas", "salud", "politica", "infantil"}
NIVELES = ("bajo", "medio", "alto")

# Riesgo «finanzas» (Richonomy): solo educativo, nada de consejos personalizados ni promesas
CONSEJO_FINANCIERO = re.compile(
    r"\b(te recomiendo (comprar|invertir|vender)|deber[ií]as (invertir|comprar|vender)|invierte en|compra (acciones|bitcoin|cripto)"
    r"|mete tu dinero en|rentabilidad (asegurada|garantizada)|sin riesgo|hazte rico|dinero f[aá]cil)\b", re.I)

AI_DISCLOSURE = {
    "ninguno": "Sin IA realista: voz real y vídeo real o gráficos propios.",
    "voz_sintetica": "Voz sintética (IA): activa «Contenido generado por IA» en TikTok y «Contenido alterado o sintético» en YouTube.",
    "imagen_sintetica": "Imagen o vídeo realista generado con IA: etiqueta de IA obligatoria en TikTok y YouTube.",
    "voz_e_imagen_sintetica": "Voz e imagen realistas generadas con IA: etiqueta de IA obligatoria en TikTok y YouTube.",
}


def nivel_riesgo(c: dict | None = None) -> str:
    c = c or cfg()
    r = str(c.get("riesgo") or "").lower()
    if r in NIVELES:
        return r
    perfil = str((c.get("legal") or {}).get("perfil") or "").lower()
    return "alto" if perfil in PERFILES_ALTO else "medio"


def revision_reforzada(c: dict | None = None) -> bool:
    """Riesgo alto o canal infantil: aprobar el vídeo pide confirmar la revisión humana."""
    c = c or cfg()
    return nivel_riesgo(c) == "alto" or bool((c.get("legal") or {}).get("made_for_kids"))


def revisar_guion(escenas: list[dict], cierre: str = "") -> tuple[list[str], list[str]]:
    """Errores (bloquean) y avisos del canal en uso para un guion ya normalizado."""
    c = cfg()
    errores, avisos = [], []
    todo = " ".join(e["texto"] for e in escenas) + " " + (cierre or "")
    baja = todo.lower()
    prohibidas = [f for f in (c.get("contenido") or {}).get("frases_prohibidas_extra", []) if f.lower() in baja]
    if prohibidas:
        errores.append("frases prohibidas en este canal: " + ", ".join(prohibidas))
    if str((c.get("legal") or {}).get("perfil") or "").lower() == "finanzas":
        m = CONSEJO_FINANCIERO.search(todo)
        if m:
            errores.append(f"«{m.group(0)}» suena a consejo financiero personalizado: este canal es solo educativo")
        if not (c.get("legal") or {}).get("cripto", False) and re.search(r"\b(cripto|bitcoin|ethereum)", baja):
            errores.append("este canal no habla de criptomonedas (legal.cripto: false)")
    if nivel_riesgo(c) == "alto":
        for i, e in enumerate(escenas):
            if re.search(r"\d", e["texto"]) and not e.get("afirmaciones"):
                errores.append(f"escena {i + 1}: lleva una cifra sin afirmación con fuente y fecha (canal de riesgo alto)")
    return errores, avisos


def ai_disclosure(opciones: dict | None) -> str:
    """Qué etiqueta de IA necesita el vídeo, según lo que lleva de verdad (voz y material)."""
    op = opciones or {}
    voz = op.get("voz") != "propia"
    imagen = any((m or {}).get("ia") for m in op.get("creditos", []) or [])   # material generado con IA (aún no se usa)
    if voz and imagen:
        return "voz_e_imagen_sintetica"
    return "voz_sintetica" if voz else ("imagen_sintetica" if imagen else "ninguno")


def _parecido(a: str, b: str) -> float:
    return SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()


def variedad(con, nicho: str, variante: str, titulo: str) -> tuple[str | None, str | None]:
    """(error, aviso) del control de variedad para una pieza nueva en un canal."""
    filas = con.execute("""SELECT variante, idea FROM trabajos WHERE COALESCE(nicho,'gta')=?
                           AND COALESCE(estado_editorial,'') != 'descartada' ORDER BY creado_en DESC LIMIT 10""",
                        (nicho,)).fetchall()
    previas = [(f["variante"], (json.loads(f["idea"]) if f["idea"] else {}).get("titulo", "")) for f in filas]
    seguidas = 0
    for v, _ in previas:
        if v != variante:
            break
        seguidas += 1
    error = aviso = None
    if seguidas >= 2:
        texto = (f"Ya hay {seguidas} piezas seguidas con el formato «{variante}» en este canal. Cambia de formato "
                 "o de ángulo para no parecer contenido de plantilla.")
        # por defecto avisa y propone otro ángulo (prompt maestro §7.4); con variedad.bloquear: true, además bloquea
        if (cfg().get("variedad") or {}).get("bloquear"):
            error = texto
        else:
            aviso = texto
    elif seguidas == 1:
        aviso = f"La pieza anterior de este canal también es «{variante}». Una más igual y se bloquea."
    parecida = max(((_parecido(titulo, t), t) for _, t in previas if t), default=(0, ""))
    if parecida[0] >= 0.8:
        aviso = (aviso + " " if aviso else "") + f"Se parece mucho a «{parecida[1]}»: prueba otro ángulo."
    return error, aviso
