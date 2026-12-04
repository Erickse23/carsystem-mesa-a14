"""Pruebas de la tienda: firma de Wompi, pago aprobado/rechazado e idempotencia.

Ejecutar:  .venv/bin/python -m unittest discover -s tests -v
"""
import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "tienda.db")

from app import db  # noqa: E402
from app.tienda import aplicar_pago, firma_integridad  # noqa: E402

db.inicializar()


def crear_pedido(con, pid, sku, cant, total=100000):
    con.execute("""INSERT INTO pedidos (pedido_id, fecha, cliente_id, nombre, telefono, correo, entrega, subtotal, envio, total, estado,
                   referencia, token) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (pid, db.ahora(), "C001", "Prueba", "3000000000", "a@b.co", "recoger", total, 0, total, "Pendiente pago", pid + "-1", "tok"))
    con.execute("INSERT INTO pedido_items (pedido_id, sku, cantidad, precio_lista, precio_unitario, total) VALUES (?,?,?,?,?,?)",
                (pid, sku, cant, total // cant, total // cant, total))
    return con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()


class PruebasWompi(unittest.TestCase):
    def test_firma_de_integridad(self):
        esperado = hashlib.sha256(b"P-10001-125000000COPtest_integrity_abc").hexdigest()
        self.assertEqual(firma_integridad("P-10001-1", 25000000, "COP", "test_integrity_abc"), esperado)


class PruebasPago(unittest.TestCase):
    def test_pago_aprobado_descuenta_existencias_y_registra_venta(self):
        with db.conectar() as con:
            antes = con.execute("SELECT stock FROM productos WHERE sku = 'MO-201'").fetchone()[0]
            ventas = con.execute("SELECT COUNT(*) FROM ventas").fetchone()[0]
            p = crear_pedido(con, "P-90001", "MO-201", 2)
            self.assertEqual(aplicar_pago(con, p, "APPROVED", "tx1", "PSE"), "Pagado")
            self.assertEqual(con.execute("SELECT stock FROM productos WHERE sku = 'MO-201'").fetchone()[0], antes - 2)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM ventas").fetchone()[0], ventas + 1)

    def test_pago_repetido_no_descuenta_dos_veces(self):
        with db.conectar() as con:
            p = crear_pedido(con, "P-90002", "FI-602", 1)
            aplicar_pago(con, p, "APPROVED", "tx2", "NEQUI")
            stock = con.execute("SELECT stock FROM productos WHERE sku = 'FI-602'").fetchone()[0]
            p = con.execute("SELECT * FROM pedidos WHERE pedido_id = 'P-90002'").fetchone()
            aplicar_pago(con, p, "APPROVED", "tx2", "NEQUI")  # el evento de Wompi llega dos veces
            self.assertEqual(con.execute("SELECT stock FROM productos WHERE sku = 'FI-602'").fetchone()[0], stock)

    def test_pago_rechazado_no_toca_existencias(self):
        with db.conectar() as con:
            antes = con.execute("SELECT stock FROM productos WHERE sku = 'SU-302'").fetchone()[0]
            p = crear_pedido(con, "P-90003", "SU-302", 1)
            self.assertEqual(aplicar_pago(con, p, "DECLINED", "tx3", "CARD"), "Rechazado")
            self.assertEqual(con.execute("SELECT stock FROM productos WHERE sku = 'SU-302'").fetchone()[0], antes)


if __name__ == "__main__":
    unittest.main()
