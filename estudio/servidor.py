"""Servidor local del Estudio: el panel del Radar + la pestaña Estudio y su API.

    python -m estudio               → http://localhost:8080
    python -m estudio --puerto 8090 → si el 8080 está ocupado

Solo escucha en tu Mac (127.0.0.1). Sin dependencias nuevas (librería estándar de Python):
el proyecto ya usa Python y no hace falta un framework para unas pocas rutas.
"""
from __future__ import annotations

import json
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from fabrica import cola
from radar import dashboard
from radar.config import DATA_DIR, cfg, nicho_activo, nichos, usar_nicho

from . import api_canal, api_investigar, db, flujo, ideas, rutas

SITE = DATA_DIR / "estudio_site"
RE_ID = re.compile(r"^[0-9a-f]{6}$")
RE_VERSION = re.compile(r"^([0-9a-f]{6})-v(\d{1,3})$")
# Solo se aceptan peticiones dirigidas a tu Mac (127.0.0.1/localhost) y hechas desde una página tuya en localhost.
# Evita que una web cualquiera abierta en el navegador envíe órdenes al Estudio (CSRF) o lea sus datos
# cambiando la dirección a la que apunta su dominio (DNS rebinding).
HOSTS_LOCALES = {"localhost", "127.0.0.1"}


def _ideas() -> tuple[list[dict], bool]:
    con_r, con_e = ideas.radar_db(), db.connect()
    try:
        lista = ideas.listar(con_r, db.descartadas(con_e))
        for i in lista:  # si la idea ya tiene una pieza en marcha, el panel lo dice en vez de «no hacer nada»
            activo = db.trabajo_activo_de_idea(con_e, i["id"])
            i["en_estudio"] = activo["id"] if activo else None
        esperando = [{"encargo": e["id"], "idea": e["idea"], "variante": e["variante"],
                      "guion_en": e["guion"]["ruta"], "errores": e["guion"]["errores"]}
                     for e in (flujo.estado(con_e, t["id"]) for t in db.trabajos(con_e))
                     if e["etapa"] == "Guion"]
        ideas.exportar_dia(lista, esperando)  # estudio/ideas/AAAA-MM-DD.json para /guiones-del-dia
        return lista, ideas.es_demo(con_r)
    finally:
        con_r.close()
        con_e.close()


def _variantes_del_canal() -> dict:
    """Formatos de short que tiene sentido ofrecer en el canal elegido (contenido.variantes del nicho; GTA: todos)."""
    permitidas = (cfg().get("contenido") or {}).get("variantes")
    return {k: v for k, v in ideas.VARIANTES.items() if not permitidas or k in permitidas}


def _panel() -> bytes:
    con = ideas.radar_db()
    try:
        return dashboard.build(con, out_dir=SITE, demo=ideas.es_demo(con)).read_bytes()
    finally:
        con.close()


class Handler(BaseHTTPRequestHandler):
    server_version = "Estudio/2.0"

    def log_message(self, fmt, *args):
        if args and str(args[1]).startswith("5"):
            super().log_message(fmt, *args)

    def _origen_ok(self) -> bool:
        host = urlparse("//" + (self.headers.get("Host") or "")).hostname
        if host not in HOSTS_LOCALES:
            return False
        origen = self.headers.get("Origin")
        return not origen or urlparse(origen).hostname in HOSTS_LOCALES

    def _rechazar(self):
        self._json({"error": "Petición rechazada: el Estudio solo acepta órdenes desde localhost."}, 403)

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, code: int = 200):
        self._send(code, json.dumps(data, ensure_ascii=False, default=str).encode(), "application/json; charset=utf-8")

    def _body(self) -> dict:
        n = min(int(self.headers.get("Content-Length") or 0), 64_000)
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def _media(self, vid: str):
        """Vídeo de una versión, buscado en la base de datos (nunca una ruta que venga del navegador)."""
        m = RE_VERSION.match(vid)
        v = db.version(db.connect(), vid) if m else None
        if not v or not v.get("video_ruta") or not Path(v["video_ruta"]).exists():
            return self._json({"error": "Vídeo no disponible"}, 404)
        ruta = Path(v["video_ruta"])
        tam = ruta.stat().st_size
        rango = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        a, b = (int(rango.group(1)), int(rango.group(2) or tam - 1)) if rango else (0, tam - 1)
        b = min(b, tam - 1, a + 8 * 1024 * 1024)  # trozos de 8 MB para que Safari pueda saltar
        with open(ruta, "rb") as f:
            f.seek(a)
            datos = f.read(b - a + 1)
        cab = {"Accept-Ranges": "bytes", "Content-Range": f"bytes {a}-{b}/{tam}"}
        self._send(206 if rango else 200, datos, "video/mp4", cab)

    # ---------------------------------------------------------- GET
    def _nicho(self) -> str | None:
        """Canal de esta petición: el de la pieza si la ruta lleva una; si no, el que manda el selector (cabecera X-Nicho)."""
        m = re.search(r"/(?:piezas|toma)/([0-9a-f]{6})(?:[/-]|$)", self.path.split("?")[0])
        if m:
            fila = db.connect().execute("SELECT nicho FROM trabajos WHERE id=?", (m.group(1),)).fetchone()
            if fila and fila["nicho"]:
                return fila["nicho"]
        pedido = (self.headers.get("X-Nicho") or "").strip().lower()
        return pedido if pedido in {n["id"] for n in nichos()} else None

    def do_GET(self):
        if not self._origen_ok():
            return self._rechazar()
        with usar_nicho(self._nicho()):
            return self._get()

    def do_POST(self):
        if not self._origen_ok():
            return self._rechazar()
        with usar_nicho(self._nicho()):
            return self._post()

    def _get(self):
        path = self.path.split("?")[0]
        try:
            if path in ("/", "/index.html"):
                return self._send(200, _panel(), "text/html; charset=utf-8")
            if path == "/api/plan-dia":   # Director de contenido: qué crear hoy en todos los canales y por qué
                from . import director
                con = db.connect()
                plan = director.plan_del_dia(con)
                for i in plan["ideas"]:
                    t = db.trabajo_activo_de_idea(con, i["id"])
                    i["en_estudio"] = t["id"] if t else None
                return self._json(plan)
            if path == "/api/nichos":
                return self._json({"actual": nicho_activo(), "nichos": nichos()})
            if path == "/api/ideas":
                if nicho_activo() == "gta":
                    lista, demo = _ideas()
                    aviso = ""
                else:  # el Radar todavía solo vigila GTA: en los demás canales las ideas se escriben a mano
                    lista, demo = [], False
                    aviso = (f"El Radar de {cfg()['canal']['nombre']} aún no existe: de momento las ideas de este canal "
                             "se añaden a mano («Añadir idea a mano»).")
                return self._json({"ideas": lista, "demo": demo, "variantes": _variantes_del_canal(),
                                   "formatos": ideas.FORMATOS, "plataformas": ideas.PLATAFORMAS, "aviso": aviso,
                                   "nicho": nicho_activo(), "canal": cfg()["canal"]["nombre"],
                                   "carpeta": str(rutas.carpeta_base())})
            if path == "/api/series":
                from . import series
                return self._json(series.produccion(db.connect(), 90))
            if path == "/api/series/dia":
                from urllib.parse import parse_qs, urlparse
                from . import series
                fecha = (parse_qs(urlparse(self.path).query).get("fecha") or [""])[0]
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
                    return self._json({"error": "Fecha no válida"}, 400)
                return self._json({"fecha": fecha, "eventos": series.eventos_del_dia(db.connect(), fecha)})
            if path == "/api/estado-datos":
                from radar.config import env
                from radar.llm import modo
                from . import actualizar
                act = actualizar.estado()
                return self._json({"radar_local": act, "conexiones": [
                    {"nombre": "Datos del Radar en este Mac", "ok": bool(act["ultima"]) and not act["error"],
                     "como": act["error"] or (f"actualizados {act['ultima'][:16].replace('T', ' ')} UTC; se bajan solos cada hora"
                                              if act["ultima"] else "bajando…")},
                    {"nombre": "YouTube (lectura)", "ok": bool(env("YOUTUBE_API_KEY")), "como": "YOUTUBE_API_KEY en .env o GitHub Secrets"},
                    {"nombre": "Vídeo de fondo (Pexels o Pixabay)", "ok": bool(env("PEXELS_API_KEY") or env("PIXABAY_API_KEY")),
                     "como": "python tools/guardar_clave.py PIXABAY_API_KEY"},
                    {"nombre": "IA de pago (Anthropic)", "ok": modo() == "api" and bool(env("ANTHROPIC_API_KEY")),
                     "como": f"desactivada a propósito (ia.modo: {modo()})"},
                    {"nombre": "Subida a YouTube (OAuth)", "ok": bool(env("YT_REFRESH_TOKEN")), "como": "tools/get_youtube_token.py"},
                ]})
            if path == "/api/piezas":
                con = db.connect()  # solo las piezas del canal elegido
                return self._json({"piezas": [flujo.estado(con, t["id"]) for t in db.trabajos(con)
                                              if (t.get("nicho") or "gta") == nicho_activo()]})
            m = re.match(r"^/api/piezas/([0-9a-f]{6})$", path)
            if m:
                con = db.connect()
                st = flujo.estado(con, m.group(1))
                gi = flujo.leer_guion(db.trabajo(con, m.group(1)))
                st["guion"]["contenido"] = gi.get("guion")
                return self._json(st)
            res = api_investigar.get(path, self.path.partition("?")[2]) or api_canal.get(path, self.path.partition("?")[2])
            if res:
                return self._json(res[1], res[0])
            m = re.match(r"^/media/toma/([0-9a-f]{6})/(\d{1,2})\.wav$", path)
            if m:
                fila = db.connect().execute("SELECT ruta FROM tomas WHERE trabajo_id=? AND escena=?",
                                            (m.group(1), int(m.group(2)))).fetchone()
                if not fila or not Path(fila["ruta"]).exists():
                    return self._json({"error": "Toma no disponible"}, 404)
                return self._send(200, Path(fila["ruta"]).read_bytes(), "audio/wav")
            m = re.match(r"^/media/([0-9a-f]{6}-v\d{1,3})\.mp4$", path)
            if m:
                return self._media(m.group(1))
            return self._json({"error": "No encontrado"}, 404)
        except flujo.Bloqueado as e:
            return self._json({"error": str(e)}, 404)
        except SystemExit as e:  # sin datos del Radar
            return self._json({"error": str(e)}, 503)

    # ---------------------------------------------------------- POST
    def _post(self):
        path = self.path.split("?")[0]
        con = db.connect()
        m = re.match(r"^/api/piezas/([0-9a-f]{6})/voz/(\d{1,2})$", path)
        if m:  # toma de voz: audio crudo del micrófono (no JSON)
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > 25 * 1024 * 1024:
                return self._json({"error": "La grabación está vacía o es demasiado grande (máx. 25 MB)."}, 413)
            datos = self.rfile.read(n)
            try:
                return self._json(flujo.guardar_toma(con, m.group(1), int(m.group(2)), datos,
                                                     self.headers.get("Content-Type", "")))
            except flujo.Bloqueado as e:
                return self._json({"error": str(e)}, 409)
        body = self._body()
        res = api_investigar.post(path, body) or api_canal.post(path, body)
        if res:
            return self._json(res[1], res[0])
        try:
            if path == "/api/enviar":
                if body.get("a_mano"):
                    idea = flujo.idea_a_mano(body.get("titulo"), body.get("por_que"), body.get("fuentes"),
                                             body.get("origen") or "a mano")
                else:
                    idea = {i["id"]: i for i in _ideas()[0]}.get(str(body.get("idea_id", "")))
                    if not idea:
                        raise flujo.Bloqueado("Esa idea ya no está en la lista. Recarga la página.")
                variante = body.get("variante") or idea.get("variante", "ultima_hora")
                if variante not in _variantes_del_canal():
                    raise flujo.Bloqueado(f"El formato «{variante}» no se usa en {cfg()['canal']['nombre']}.")
                if not (cfg().get("activo") and cfg()["fabrica"].get("plataformas_por_defecto", ["tiktok"])):
                    raise flujo.Bloqueado(f"{cfg()['canal']['nombre']} todavía no está activo para crear shorts.")
                plats = body.get("plataformas") if isinstance(body.get("plataformas"), list) else idea.get("plataformas", [])
                ya_existia = bool(db.trabajo_activo_de_idea(con, idea["id"]))
                t = flujo.enviar_al_estudio(con, idea, variante, plats)
                return self._json({**flujo.estado(con, t["id"]), "ya_existia": ya_existia,
                                   "aviso_variedad": t.get("aviso_variedad")})
            if path == "/api/plan-dia/crear":   # «Crear este short»: la idea del plan entra en el flujo normal
                from . import director
                plan = director.plan_del_dia(db.connect(), guardar=False)
                idea = next((i for i in plan["ideas"] if i["id"] == str(body.get("idea_id", ""))), None)
                if not idea:
                    raise flujo.Bloqueado("Esa idea ya no está en el plan de hoy. Recarga la página.")
                fuente = idea.get("fuente") or {}
                pieza = {"id": idea["id"], "titulo": idea["titulo"], "nicho": idea["nicho"],
                         "por_que": f"{idea['por_que']} (fuente: {fuente.get('titulo', '')}, {idea.get('fecha', '')})",
                         "fuentes": [fuente] if fuente.get("url") else [], "origen": "Director de contenido",
                         "angulo": idea.get("angulo"), "ganchos": idea.get("ganchos"),
                         "puntuacion": idea["puntuacion"], "desglose": idea["desglose"]}
                with usar_nicho(idea["nicho"]):
                    ya = bool(db.trabajo_activo_de_idea(con, pieza["id"]))
                    t = flujo.enviar_al_estudio(con, pieza, idea["variante"], idea["plataformas"] or ["tiktok", "shorts"])
                    return self._json({**flujo.estado(con, t["id"]), "ya_existia": ya,
                                       "aviso_variedad": t.get("aviso_variedad")})
            if path == "/api/descartar-idea":
                iid, motivo = str(body.get("idea_id", ""))[:80], str(body.get("motivo", "")).strip()
                if not iid or not motivo:
                    raise flujo.Bloqueado("Di por qué la descartas: el motivo sirve para aprender.")
                db.descartar(con, iid, motivo[:300])
                return self._json({"ok": True})
            if path == "/api/abrir-carpeta":
                destino = rutas.carpeta_base()
                tid = str(body.get("pieza", ""))
                if RE_ID.match(tid):
                    exp = flujo.estado(con, tid)["exportacion"]
                    ruta = next((e["ruta"] for e in exp.values() if e.get("ruta")), None)
                    if ruta:
                        destino = Path(ruta).parent.parent
                destino.mkdir(parents=True, exist_ok=True)
                subprocess.run(["open", str(destino)], check=False)
                return self._json({"ok": True})
            m = re.match(r"^/api/piezas/([0-9a-f]{6})/(aprobar|cambios|crear|reintentar|cancelar|exportar|subido|descartar|opciones|programar)$", path)
            if not m:
                return self._json({"error": "No encontrado"}, 404)
            tid, accion = m.groups()
            if accion == "programar":
                return self._json(flujo.programar(con, tid, body.get("fecha")))
            if accion == "opciones":
                return self._json(flujo.poner_opciones(con, tid, body.get("fondo"), body.get("voz")))
            if accion == "aprobar":
                return self._json(flujo.aprobar(con, tid, str(body.get("tipo", "")), bool(body.get("confirmo"))))
            if accion == "cambios":
                return self._json(flujo.pedir_cambios(con, tid, body.get("nota", "")))
            if accion == "crear":
                flujo.crear_video(con, tid)
            elif accion == "reintentar":
                flujo.reintentar(con, tid)
            elif accion == "cancelar":
                flujo.cancelar(con, tid)
            elif accion == "exportar":
                res = flujo.exportar(con, tid)
                if cfg().get("estudio", {}).get("abrir_finder_al_terminar", True) and \
                        any("ya exportado" not in r["estado"] for r in res.values()):
                    subprocess.run(["osascript", "-e", 'display notification "Disponible en el Mac" with title '
                                    f'"{cfg()["canal"]["nombre"].title()}" sound name "Glass"'], check=False, capture_output=True)
            elif accion == "subido":
                return self._json(flujo.marcar_subido(con, tid, str(body.get("plataforma", "")), str(body.get("url", ""))))
            elif accion == "descartar":
                return self._json(flujo.descartar_pieza(con, tid, body.get("motivo", "")))
            return self._json(flujo.estado(con, tid))
        except flujo.Bloqueado as e:
            return self._json({"error": str(e)}, 409)


def usar_ffmpeg_completo() -> None:
    """El ffmpeg normal de Homebrew no trae subtítulos (libass); si está ffmpeg-full, se usa ese."""
    import os
    full = "/opt/homebrew/opt/ffmpeg-full/bin"
    if Path(full).exists() and not os.environ.get("PATH", "").startswith(full):
        os.environ["PATH"] = full + os.pathsep + os.environ.get("PATH", "")


def main():
    import argparse
    usar_ffmpeg_completo()
    ap = argparse.ArgumentParser(description="Estudio de Punto de Control")
    ap.add_argument("--puerto", type=int, default=int(cfg().get("estudio", {}).get("puerto", 8080)))
    puerto = ap.parse_args().puerto
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    except OSError:
        raise SystemExit(f"El puerto {puerto} está ocupado. Cierra lo que lo usa (p. ej. otro «python -m http.server») "
                         f"o usa: python -m estudio --puerto 8090")
    cola.arrancar_hilo()
    from . import actualizar
    actualizar.arrancar_hilo()   # baja los datos del Radar (rama «data») al arrancar y cada hora
    print(f"🎬 Estudio en http://localhost:{puerto}  (Ctrl+C para cerrar)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nEstudio cerrado.")


if __name__ == "__main__":
    main()
