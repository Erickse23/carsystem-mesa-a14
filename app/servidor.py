"""Punto de arranque: lee .env, crea la base si no existe, crea los usuarios de prueba y levanta la API."""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cargar_env():
    ruta = os.path.join(BASE, ".env")
    if not os.path.exists(ruta):
        return
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main():
    cargar_env()
    from app import db
    from app.seguridad import usuarios_iniciales
    nueva = db.inicializar()
    print("Base de datos:", db.DB_PATH, "(creada y cargada con los CSV)" if nueva else "(existente)")
    creados = usuarios_iniciales()
    if creados:
        print("\n=== Usuarios de prueba (se muestran SOLO esta vez; guárdalos) ===")
        for rol, usuario, clave in creados:
            print(f"  {rol:9} usuario: {usuario:10} contraseña: {clave}")
        print("=================================================================\n")
    import uvicorn
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    print(f"Carsystem Conecta en http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}")
    uvicorn.run("app.main:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    sys.path.insert(0, BASE)
    main()
