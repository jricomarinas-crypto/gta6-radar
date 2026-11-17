"""El Estudio solo obedece a páginas abiertas en tu Mac (localhost).

Una web cualquiera no puede enviarle órdenes (CSRF) ni leer sus datos cambiando su dominio (DNS rebinding).
"""
from __future__ import annotations

import http.client
import threading
import unittest
from http.server import ThreadingHTTPServer

from tests.test_corte1 import RAIZ  # carpeta temporal: así la prueba no toca tus datos reales

from estudio.servidor import Handler  # noqa: E402


class OrigenLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert RAIZ.exists()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.puerto = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def _pedir(self, metodo: str, cabeceras: dict, ruta: str = "/ruta-que-no-existe") -> int:
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        c.putrequest(metodo, ruta, skip_host=True)
        for k, v in cabeceras.items():
            c.putheader(k, v)
        cuerpo = b"{}" if metodo == "POST" else b""
        if metodo == "POST":
            c.putheader("Content-Type", "text/plain")
            c.putheader("Content-Length", str(len(cuerpo)))
        c.endheaders(cuerpo)
        codigo = c.getresponse().status
        c.close()
        return codigo

    def test_rechaza_otro_dominio_en_host(self):
        self.assertEqual(self._pedir("GET", {"Host": f"web-ajena.com:{self.puerto}"}), 403)

    def test_rechaza_post_desde_otra_web(self):
        cab = {"Host": f"localhost:{self.puerto}", "Origin": "https://web-ajena.com"}
        self.assertEqual(self._pedir("POST", cab, "/api/abrir-carpeta"), 403)

    def test_rechaza_peticion_sin_host(self):
        self.assertEqual(self._pedir("GET", {}), 403)

    def test_acepta_tu_navegador_en_localhost(self):
        for host in (f"localhost:{self.puerto}", f"127.0.0.1:{self.puerto}"):
            self.assertNotEqual(self._pedir("GET", {"Host": host}), 403)
        cab = {"Host": f"localhost:{self.puerto}", "Origin": "http://localhost:8091"}
        self.assertNotEqual(self._pedir("POST", cab), 403)


if __name__ == "__main__":
    unittest.main()
