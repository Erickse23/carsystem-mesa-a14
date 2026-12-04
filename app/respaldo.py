"""Control 7: respaldo y restauración de la base SQLite.

Uso:
  python app/respaldo.py crear                 → guarda una copia en respaldos/
  python app/respaldo.py listar
  python app/respaldo.py restaurar <archivo>   → reemplaza la base (detén la API antes)
"""
import os
import shutil
import sqlite3
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.servidor import cargar_env  # noqa: E402

cargar_env()
from app.db import BASE, DB_PATH  # noqa: E402

CARPETA = os.path.join(BASE, "respaldos")


def crear():
    os.makedirs(CARPETA, exist_ok=True)
    destino = os.path.join(CARPETA, f"carsystem-{datetime.now():%Y%m%d-%H%M%S}.db")
    origen = sqlite3.connect(DB_PATH)
    copia = sqlite3.connect(destino)
    with copia:
        origen.backup(copia)  # copia consistente aunque la API esté corriendo
    origen.close()
    copia.close()
    print("Respaldo creado:", destino)


def listar():
    if not os.path.isdir(CARPETA):
        print("No hay respaldos todavía.")
        return
    for f in sorted(os.listdir(CARPETA)):
        print(" ", f)


def restaurar(nombre):
    ruta = nombre if os.path.isabs(nombre) else os.path.join(CARPETA, nombre)
    if not os.path.exists(ruta):
        sys.exit(f"No existe {ruta}")
    con = sqlite3.connect(ruta)
    ok = con.execute("PRAGMA integrity_check").fetchone()[0]
    con.close()
    if ok != "ok":
        sys.exit("El respaldo está dañado; no se restaura.")
    if os.path.exists(DB_PATH):
        shutil.copy2(DB_PATH, DB_PATH + ".antes-de-restaurar")
    shutil.copy2(ruta, DB_PATH)
    print("Base restaurada desde", ruta)


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "crear"
    {"crear": crear, "listar": listar}.get(accion, lambda: restaurar(sys.argv[2]) if accion == "restaurar" and len(sys.argv) > 2 else sys.exit(__doc__))()
