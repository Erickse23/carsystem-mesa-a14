"""Si Gemini falla (clave inválida, sin red, cuota), la cotización sin existencias igual se guarda con borrador por reglas.

Regresión: el error se anotaba con una conexión nueva mientras la solicitud tenía la base ocupada → «database is locked».
"""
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


if __name__ == "__main__":
    unittest.main()
