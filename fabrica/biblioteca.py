"""Biblioteca de material de GTA 6: tu gameplay (assets/gameplay/) y el material oficial de Rockstar (assets/oficial/).

El material oficial sale de la página de medios de Rockstar (rockstargames.com/VI/media, «Download and share trailers,
imagery, and more»), descargado el 18-nov-2026 por decisión de Javier: 138 capturas, 51 de la Ultimate Edition,
12 del pack Vintage Vice City y 9 clips de vídeo. Va con crédito («Imágenes oficiales de Rockstar Games») y nunca se
presenta como gameplay propio. No está en git (assets/oficial/ está en .gitignore).

Cada archivo lleva etiquetas: las de su carpeta y nombre (People/Jason Duval → personajes, jason; GROTTI_CHEETAH →
coches) y las que puse a mano mirando cada imagen (ETIQUETAS_A_MANO: atraco, armas, policía…). Para cada frase del
guion se elige el archivo cuyas etiquetas mejor coinciden con lo que se dice, sin repetir si se puede.
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import unicodedata
from functools import lru_cache
from pathlib import Path

from PIL import Image

from radar.config import ROOT, cfg

OFICIAL = ROOT / "assets" / "oficial"
GAMEPLAY = ROOT / "assets" / "gameplay"
VERTICAL = OFICIAL / "_vertical"          # recortes 9:16 ya escalados (más rápido de montar)
PLANOS = OFICIAL / "trailers" / "planos"  # planos del tráiler de lanzamiento, ya verticales, sin logos ni audio
EXT_IMG = (".jpg", ".jpeg", ".png", ".webp")
EXT_VID = (".mp4", ".mov", ".m4v", ".webm")
CREDITO_OFICIAL = "Imágenes oficiales de Rockstar Games"

# palabra que puede aparecer en el guion → etiqueta
TEMAS = {
    "atraco": ["atraco", "atracos", "robo", "robos", "robar", "golpe", "golpes", "banco", "asalto", "heist", "mision", "misiones"],
    "armas": ["arma", "armas", "pistola", "pistolas", "revolver", "revolveres", "rifle", "escopeta", "disparo", "disparar",
              "tiroteo", "municion"],
    "coches": ["coche", "coches", "auto", "autos", "carro", "carros", "vehiculo", "vehiculos", "deportivo", "deportivos",
               "conducir", "garaje", "taller", "tuning"],
    "motos": ["moto", "motos", "motocicleta", "motocicletas", "moteros"],
    "barcos": ["barco", "barcos", "lancha", "lanchas", "yate", "yates", "bote", "kayak"],
    "aviones": ["avion", "aviones", "avioneta", "helicoptero", "helicopteros", "volar"],
    "policia": ["policia", "policias", "poli", "persecucion", "persecuciones", "perseguir", "carcel", "arresto", "buscado"],
    "ropa": ["ropa", "look", "looks", "outfit", "outfits", "peinado", "peinados", "estilo", "tatuaje", "tatuajes", "moda",
             "personalizar", "personalizacion"],
    "fiesta": ["fiesta", "fiestas", "club", "clubes", "discoteca", "musica", "bailar", "noche"],
    "playa": ["playa", "playas", "piscina", "mar", "bucear", "cayos", "costa", "keys"],
    "ciudad": ["ciudad", "edificios", "rascacielos", "calles", "ambrosia", "gellhorn"],
    "vicecity": ["vice"],
    "leonida": ["leonida", "estado", "region", "regiones", "mapa", "zonas", "lugares"],
    "naturaleza": ["pantano", "pantanos", "naturaleza", "bosque", "parque", "animal", "animales", "caiman", "caimanes",
                   "cocodrilo", "fauna", "especies", "campo", "grassrivers", "kalaga", "montana"],
    "personajes": ["protagonista", "protagonistas", "personaje", "personajes", "jason", "lucia", "pareja"],
    "dinero": ["dinero", "precio", "precios", "dolares", "pagar", "edicion", "ediciones", "ultimate"],
    "tanques": ["tanque", "tanques", "militar", "ejercito"],
    "jason": ["jason"],
    "lucia": ["lucia"],
}

# carpeta o trozo de nombre → etiquetas automáticas
POR_NOMBRE = {
    "people": ["personajes"], "jason_duval": ["jason"], "lucia_caminos": ["lucia"], "jason_and_lucia": ["jason", "lucia"],
    "places": ["lugar"], "places/vice_city": ["ciudad", "vicecity"], "leonida_keys": ["playa"], "grassrivers": ["naturaleza"],
    "mount_kalaga": ["naturaleza"], "ambrosia": ["ciudad"], "port_gellhorn": ["ciudad"],
    "car_collection": ["coches"], "grotti_cheetah": ["coches"], "vapid": ["coches"], "stanier": ["coches"],
    "one_eyed_willie": ["coches"], "rideout_customs": ["coches"], "safehouse_vehicles": ["coches"],
    "squalo": ["barcos"], "revolvers": ["armas"], "weapon": ["armas"], "vice_city_style": ["ropa"],
    "exclusive_looks": ["ropa"], "saras_salon": ["ropa"], "goodtime_gear": ["ropa"], "stock_305": ["ropa"],
    "electric_fang": ["ropa"], "ultimate_edition": ["dinero"], "video_clip": ["personajes"],
    "cover_art": ["personajes", "jason", "lucia", "portada"],
}

# planos generales del mapa (para hablar de Leonida, sus regiones o el mapa)
PAISAJES = ["Grassrivers_02", "Grassrivers_04", "Grassrivers_05", "Leonida_Keys_01", "Mount_Kalaga_National_Park_03",
            "Mount_Kalaga_National_Park_04", "Vice_City_03", "Vice_City_08", "Vice_City_10", "Vice_City_11", "Vice_City_15",
            "Vice_City_27", "Ambrosia_02", "Ambrosia_04", "Port_Gellhorn_06"]

# mirando cada imagen (18-nov-2026)
ETIQUETAS_A_MANO = {
    "Jason_and_Lucia_02": ["atraco", "armas", "dinero"], "Jason_and_Lucia_04": ["atraco", "armas"],
    "Jason_and_Lucia_15": ["atraco", "armas"], "Jason_and_Lucia_08": ["atraco"],
    "Jason_and_Lucia_09": ["policia", "motos", "armas", "aviones"], "Jason_and_Lucia_12": ["armas"],
    "Jason_and_Lucia_17": ["armas", "coches"], "Jason_and_Lucia_19": ["armas", "coches", "policia"],
    "Jason_and_Lucia_06": ["coches", "armas"], "Jason_and_Lucia_11": ["coches"], "Jason_and_Lucia_20": ["coches"],
    "Jason_and_Lucia_03": ["coches"], "Jason_and_Lucia_01": ["ciudad", "aviones"], "Jason_and_Lucia_14": ["fiesta"],
    "Jason_and_Lucia_18": ["fiesta"], "Jason_and_Lucia_16": ["naturaleza"], "Jason_and_Lucia_10": ["armas", "ciudad"],
    "Jason_Duval_01": ["motos"], "Jason_Duval_03": ["barcos"], "Jason_Duval_05": ["armas", "ciudad"],
    "Jason_Duval_07": ["policia"], "Jason_Duval_08": ["armas", "aviones"], "Jason_Duval_09": ["armas"],
    "Jason_Duval_10": ["armas"], "Jason_Duval_11": ["motos", "policia"], "Jason_Duval_12": ["armas"],
    "Jason_Duval_13": ["motos"], "Jason_Duval_16": ["armas"], "Jason_Duval_17": ["armas", "aviones"],
    "Jason_Duval_18": ["coches"], "Jason_Duval_19": ["coches"],
    "Lucia_Caminos_01": ["armas"], "Lucia_Caminos_02": ["playa"], "Lucia_Caminos_03": ["motos"],
    "Lucia_Caminos_04": ["armas"], "Lucia_Caminos_05": ["policia"], "Lucia_Caminos_06": ["fiesta"],
    "Lucia_Caminos_07": ["coches", "policia"], "Lucia_Caminos_10": ["coches"], "Lucia_Caminos_11": ["armas"],
    "Lucia_Caminos_12": ["armas", "coches"], "Lucia_Caminos_13": ["armas"], "Lucia_Caminos_14": ["armas", "policia"],
    "Ambrosia_01": ["motos"], "Ambrosia_03": ["armas", "motos"], "Ambrosia_05": ["coches"],
    "Grassrivers_03": ["barcos"], "Grassrivers_04": ["coches", "aviones"], "Grassrivers_06": ["naturaleza"],
    "Grassrivers_08": ["naturaleza"], "Leonida_Keys_01": ["aviones", "playa"], "Leonida_Keys_04": ["playa"],
    "Leonida_Keys_05": ["barcos", "playa"], "Leonida_Keys_06": ["naturaleza"], "Leonida_Keys_07": ["playa"],
    "Mount_Kalaga_National_Park_01": ["motos"], "Mount_Kalaga_National_Park_02": ["aviones"],
    "Mount_Kalaga_National_Park_05": ["naturaleza"], "Vice_City_01": ["aviones"], "Vice_City_05": ["playa"],
    "Vice_City_06": ["policia", "coches", "fiesta"], "Vice_City_07": ["fiesta"], "Vice_City_09": ["coches"],
    "Vice_City_12": ["armas"], "Vice_City_13": ["fiesta"], "Vice_City_15": ["barcos"],
    "Vice_City_17": ["barcos", "policia"], "Vice_City_18": ["dinero"], "Vice_City_19": ["naturaleza"],
    "Vice_City_24": ["coches"], "Vice_City_25": ["fiesta"], "Port_Gellhorn_07": ["fiesta"],
    "ULTIMATE_EDITION_SAFEHOUSE_VEHICLES_02": ["motos"], "ULTIMATE_EDITION_SAFEHOUSE_VEHICLES_03": ["barcos"],
    "VINTAGE_VICE_CITY_PACK_EXCLUSIVE_LOOKS_03": ["armas"], "ULTIMATE_EDITION_PTT_STORE_01": ["ropa"],
}


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def permitido_oficial() -> bool:
    return bool(cfg().get("fabrica", {}).get("material_oficial", False))


@lru_cache(maxsize=1)
def indice() -> list[dict]:
    """Todos los archivos usables con sus etiquetas: [{ruta, tipo imagen|video, origen propio|oficial, etiquetas}]."""
    out = []
    if GAMEPLAY.is_dir():
        for p in sorted(GAMEPLAY.rglob("*")):
            if p.suffix.lower() in EXT_VID and not p.name.startswith("."):
                out.append({"ruta": p, "tipo": "video", "origen": "propio", "etiquetas": _etiquetas(p)})
    if OFICIAL.is_dir():
        for p in sorted(OFICIAL.rglob("*")):
            if VERTICAL in p.parents or p.name.startswith("."):
                continue
            ext = p.suffix.lower()
            if ext in EXT_VID and p.parent != PLANOS:  # los «Video Clip» son bucles de 1–1,5 s, la «Cover Art» son
                continue        # logotipos y el tráiler entero lleva rótulos: solo valen los planos recortados
            if ext in EXT_IMG or ext in EXT_VID:
                out.append({"ruta": p, "tipo": "video" if ext in EXT_VID else "imagen", "origen": "oficial",
                            "etiquetas": _etiquetas(p)})
    return out


@lru_cache(maxsize=1)
def _planos_trailer() -> dict:
    f = PLANOS / "planos.json"
    return json.loads(f.read_text(encoding="utf-8")).get("planos", {}) if f.exists() else {}


def _etiquetas(p: Path) -> set[str]:
    texto = _norm(str(p.relative_to(ROOT))).replace(" ", "_").replace("-", "_")
    texto = texto.replace("vintage_vice_city", "vintage_vc")  # el pack Vintage no es un sitio de Vice City
    et = {e for clave, es in POR_NOMBRE.items() if clave in texto for e in es}
    et |= set(ETIQUETAS_A_MANO.get(p.stem, []))
    et |= set(_planos_trailer().get(p.stem, {}).get("etiquetas", []))
    if p.stem in PAISAJES:
        et |= {"leonida", "paisaje"}
    for tema, palabras in TEMAS.items():  # tus clips: persecucion-coche.mp4 → policía, coches
        if any(re.search(rf"(^|_){w}(_|$)", _norm(p.stem).replace("-", "_").replace(" ", "_")) for w in palabras):
            et.add(tema)
    if p.stem == "Jason_and_Lucia_16":  # un árbol al atardecer: no salen los protagonistas
        et = (et - {"personajes", "jason", "lucia"}) | {"naturaleza"}
    return et


def temas(texto: str) -> list[str]:
    """«Antes eran tres protagonistas…» → ['personajes']."""
    palabras = set(re.findall(r"[a-z0-9]+", _norm(texto)))
    return [t for t, ws in TEMAS.items() if palabras & set(ws)]


def usar_gameplay() -> bool:
    """El gameplay de GTA de assets/gameplay/ solo vale para el canal de GTA (los demás ponen usar_gameplay: false)."""
    return bool(cfg().get("fabrica", {}).get("usar_gameplay", True))


def disponibles() -> list[dict]:
    return [x for x in indice() if (x["origen"] == "propio" and usar_gameplay())
            or (x["origen"] == "oficial" and permitido_oficial())]


def textos_escenas(g: dict) -> list[str]:
    """Lo que «se ve» en cada escena del guion: su texto, lo que sale en pantalla, su broll y la fila de datos."""
    d = g.get("datos") or {}
    filas = (d.get("filas") or d.get("lista") or d.get("lugares") or
             [{k: v for k, v in x.items() if k != "stats"} for x in d.get("top") or []] or
             [{"x": p} for p in d.get("pasos") or []])
    out = []
    for e in g.get("escenas") or []:
        partes = [e.get("texto", ""), e.get("en_pantalla") or "", e.get("broll") or ""]
        it = e.get("item")
        if isinstance(it, int) and 0 <= it < len(filas):
            partes += [str(v) for v in filas[it].values()]
        out.append(" ".join(partes))
    return out


def elegir(textos: list[str], semilla: str) -> list[Path]:
    """Un archivo por frase: el que más etiquetas comparte con lo que se dice; sin repetir mientras haya otros."""
    pool = disponibles()
    if not pool:
        return []
    rng = random.Random(semilla)
    usados: dict[Path, int] = {}
    generico = [x for x in pool if x["etiquetas"] & {"paisaje", "personajes"}] or pool
    out = []
    for t in textos:
        quiero = temas(t)
        def puntos(x):
            return (len(x["etiquetas"] & set(quiero)) * 10 - usados.get(x["ruta"], 0) * 25
                    + (6 if x["origen"] == "propio" else 0) + (3 if x["tipo"] == "video" else 0)
                    + (5 if "paisaje" in x["etiquetas"] and {"ciudad", "vicecity", "leonida"} & set(quiero) else 0)
                    + rng.random())
        candidatos = pool if quiero else generico
        mejor = max(candidatos, key=puntos)
        if out and mejor["ruta"] == out[-1] and len(candidatos) > 1:  # nunca dos frases seguidas con lo mismo
            mejor = sorted(candidatos, key=puntos)[-2]
        usados[mejor["ruta"]] = usados.get(mejor["ruta"], 0) + 1
        out.append(mejor["ruta"])
    return out


def credito(p: Path) -> dict:
    if OFICIAL in p.parents or VERTICAL in p.parents:
        return {"fuente": "Rockstar Games (material oficial, rockstargames.com/VI/media)", "archivo": p.name,
                "credito": CREDITO_OFICIAL}
    return {"fuente": "gameplay propio", "archivo": p.name}


def vertical(p: Path) -> Path:
    """Recorte 9:16 (1188×2112, con margen para el zoom lento) de una imagen, guardado una vez."""
    if p.suffix.lower() not in EXT_IMG:
        return p
    destino = VERTICAL / (p.stem + ".jpg")
    if not destino.exists():
        VERTICAL.mkdir(parents=True, exist_ok=True)
        im = Image.open(p).convert("RGB")
        w, h = im.size
        cw = int(h * 1188 / 2112)
        x0 = max(0, min(w - cw, int(w / 2 - cw / 2)))
        im.crop((x0, 0, x0 + cw, h)).resize((1188, 2112), Image.LANCZOS).save(destino, quality=92)
    return destino


def miniatura(p: Path, w: int, h: int) -> Image.Image:
    """Imagen (o fotograma de un vídeo) recortada para llenar w×h, para las tarjetas."""
    if p.suffix.lower() in EXT_VID:
        cache = VERTICAL / (p.stem + "_poster.jpg")
        if not cache.exists():
            VERTICAL.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.5", "-i", str(p), "-frames:v", "1", "-vf", "format=yuvj420p", "-q:v", "2",
                            str(cache)], check=True)
        p = cache
    im = Image.open(p).convert("RGB")
    esc = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * esc)), max(h, round(im.height * esc))), Image.LANCZOS)
    x0, y0 = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))
