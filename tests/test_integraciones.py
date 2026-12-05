"""Si Gemini falla (clave inválida, sin red, cuota), la cotización sin existencias igual se guarda con borrador por reglas.

Regresión: el error se anotaba con una conexión nueva mientras la solicitud tenía la base ocupada → «database is locked».
"""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "pruebas_integraciones.db")

from app import db, main  # noqa: E402


class GeminiCaido(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.inicializar()

    def test_cotizacion_sin_existencias_con_gemini_caido(self):
        s = main.Solicitud(nombre="Prueba", tipo_cliente="Taller", telefono="3000000009",
                           items=[{"sku": "EL-402", "cantidad": 28}], acepta_datos=True)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "clave-de-prueba"}), \
             mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("sin red")):
            r = main.crear_solicitud(s)
        self.assertEqual(r["cotizaciones"][0]["tipo"], "asesor")
        with db.conectar() as con:
            fila = con.execute("SELECT ia_fuente, borrador_ia FROM cotizaciones WHERE cotizacion_id = ?",
                               (r["cotizaciones"][0]["cotizacion_id"],)).fetchone()
            errores = con.execute("SELECT COUNT(*) FROM notificaciones WHERE evento = 'error_ia'").fetchone()[0]
        self.assertEqual(fila["ia_fuente"], "reglas")
        self.assertTrue(fila["borrador_ia"])
        self.assertEqual(errores, 1)

    def test_mientras_gemini_piensa_la_base_queda_libre(self):
        """Otra escritura durante la llamada a Gemini no debe esperar a la solicitud (antes: «database is locked»)."""
        import sqlite3

        def lento(req, timeout=None):
            otra = sqlite3.connect(db.DB_PATH, timeout=1)
            otra.execute("INSERT INTO notificaciones (fecha, evento, destino, estado, detalle) VALUES ('x','prueba','x','x','x')")
            otra.commit()
            otra.close()
            raise urllib.error.URLError("sin red")

        s = main.Solicitud(nombre="Concurrente", tipo_cliente="Particular", telefono="3000000010",
                           items=[{"sku": "EL-402", "cantidad": 30}], acepta_datos=True)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "clave-de-prueba"}), \
             mock.patch("urllib.request.urlopen", side_effect=lento):
            r = main.crear_solicitud(s)
        self.assertEqual(r["cotizaciones"][0]["tipo"], "asesor")


class UnSoloCorreo(unittest.TestCase):
    """Varios repuestos en una solicitud → un correo al cliente y uno al asesor, con el carro de cada repuesto."""

    @classmethod
    def setUpClass(cls):
        db.inicializar()

    def test_un_correo_por_solicitud_y_carro_por_repuesto(self):
        s = main.Solicitud(nombre="Taller Ruta 65", tipo_cliente="Taller", telefono="3000000011", correo="taller@ejemplo.com",
                           items=[{"sku": "FI-601", "cantidad": 1, "vehiculo": "Mazda 2 2018"},
                                  {"sku": "EL-402", "cantidad": 28, "vehiculo": "Renault Logan 2019"}], acepta_datos=True)
        env = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "MAKE_WEBHOOK_URL")}
        with mock.patch.dict(os.environ, env, clear=True):
            r = main.crear_solicitud(s)
        cod = r["codigo"]
        ids = [c["cotizacion_id"] for c in r["cotizaciones"]]
        with db.conectar() as con:
            cliente = con.execute("SELECT evento, detalle FROM notificaciones WHERE destino = 'cliente' AND cotizacion_id IN (?,?,?)",
                                  (cod, *ids)).fetchall()
            asesor = con.execute("SELECT evento FROM notificaciones WHERE destino = 'asesor' AND cotizacion_id IN (?,?,?)",
                                 (cod, *ids)).fetchall()
            carros = {f["sku"]: f["vehiculo"] for f in con.execute("SELECT sku, vehiculo FROM cotizaciones WHERE grupo = ?", (cod,))}
        self.assertEqual([f["evento"] for f in cliente], ["cotizacion_lista"])
        self.assertIn("1 con precio y 1 en revisión", cliente[0]["detalle"])
        self.assertEqual([f["evento"] for f in asesor], ["solicitud_para_asesor"])
        self.assertEqual(carros, {"FI-601": "Mazda 2 2018", "EL-402": "Renault Logan 2019"})


class _Resp:
    def __init__(self, datos):
        self.datos = datos

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps(self.datos).encode()


class ModeloRetirado(unittest.TestCase):
    def test_si_el_modelo_ya_no_existe_busca_uno_vigente(self):
        from app import integraciones as ia
        ia._MODELO["nombre"] = None
        pedidos = []

        def falso(req, timeout=None):
            url = req.full_url
            pedidos.append(url)
            if url.endswith("gemini-flash-latest:generateContent"):
                raise urllib.error.HTTPError(url, 404, "no existe", {}, io.BytesIO(b'{"error":"not found"}'))
            if "pageSize" in url:
                return _Resp({"models": [
                    {"name": "models/gemini-9.0-flash-image", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/gemini-9.0-flash", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/gemini-8.0-flash", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/text-embedding-9", "supportedGenerationMethods": ["embedContent"]}]})
            texto = json.dumps({"urgencia": "alta", "motivo": "Lo necesita hoy", "borrador": "Hola Ana, lo conseguimos en 3 días."})
            return _Resp({"candidates": [{"content": {"parts": [{"text": texto}]}}]})

        env = {k: v for k, v in os.environ.items() if k != "GEMINI_MODEL"}
        env["GEMINI_API_KEY"] = "clave-de-prueba"
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("urllib.request.urlopen", side_effect=falso):
            r = ia.gemini_borrador({"nombre": "Ana"})
        self.assertEqual(r[0], "alta")
        self.assertTrue(r[3].startswith("gemini-v"))
        self.assertTrue(pedidos[-1].endswith("gemini-9.0-flash:generateContent"), pedidos)

    def test_modelo_lento_usa_el_rapido(self):
        """Si el modelo principal se demora, se reintenta una vez con el modelo rápido y sin 'thinking'."""
        from app import integraciones as ia
        ia._MODELO["nombre"] = None
        pedidos = []

        def falso(req, timeout=None):
            pedidos.append((req.full_url, json.loads(req.data)))
            if "lite" not in req.full_url:
                raise TimeoutError("The read operation timed out")
            texto = json.dumps({"urgencia": "media", "motivo": "ok", "borrador": "Hola Ana, lo conseguimos en 3 días."})
            return _Resp({"candidates": [{"content": {"parts": [{"text": texto}]}}]})

        env = {k: v for k, v in os.environ.items() if k != "GEMINI_MODEL"}
        env["GEMINI_API_KEY"] = "clave-de-prueba"
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("urllib.request.urlopen", side_effect=falso):
            r = ia.gemini_borrador({"nombre": "Ana"})
        self.assertIsNotNone(r)
        self.assertIn("thinkingConfig", pedidos[0][1]["generationConfig"])
        self.assertTrue(pedidos[-1][0].endswith("gemini-flash-lite-latest:generateContent"))
        self.assertNotIn("thinkingConfig", pedidos[-1][1]["generationConfig"])

    def test_gemini_no_baja_la_urgencia_alta(self):
        """Si las reglas marcaron alta ("para mañana"), una urgencia media de Gemini no la baja."""
        from app import main
        from app.db import conectar
        with conectar() as con:
            qid = con.execute("SELECT cotizacion_id FROM cotizaciones LIMIT 1").fetchone()[0]
            con.execute("UPDATE cotizaciones SET estado='Pendiente asesor', ia_fuente='reglas', urgencia='alta', "
                        "urgencia_motivo='El cliente indica que lo necesita pronto' WHERE cotizacion_id=?", (qid,))
        with mock.patch.object(main, "gemini_borrador", return_value=("media", "Taller", "Hola Juan, te separo 12.", "gemini-v3")):
            self.assertEqual(main.redactar_con_ia({"cotizacion_id": qid}), "alta")
        with conectar() as con:
            fila = con.execute("SELECT urgencia, ia_fuente FROM cotizaciones WHERE cotizacion_id=?", (qid,)).fetchone()
        self.assertEqual((fila[0], fila[1]), ("alta", "gemini-v3"))


if __name__ == "__main__":
    unittest.main()
