"""Crear o cambiar la contraseña de un usuario desde la consola (la contraseña no se escribe en ningún archivo).

Uso:
  python app/usuarios.py crear <usuario> <asesor|gerencia> "<Nombre visible>"
  python app/usuarios.py clave <usuario>
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.servidor import cargar_env  # noqa: E402

cargar_env()
from app.db import auditar, conectar, inicializar  # noqa: E402
from app.seguridad import crear_usuario, hash_clave  # noqa: E402


def pedir_clave():
    c1 = getpass.getpass("Contraseña (mínimo 10 caracteres): ")
    if len(c1) < 10 or c1 != getpass.getpass("Repítela: "):
        sys.exit("No coinciden o es muy corta.")
    return c1


if __name__ == "__main__":
    inicializar()
    if len(sys.argv) >= 5 and sys.argv[1] == "crear" and sys.argv[3] in ("asesor", "gerencia"):
        with conectar() as con:
            crear_usuario(con, sys.argv[2], sys.argv[4], sys.argv[3], pedir_clave())
            auditar(con, "consola", "crear_usuario", "usuario", sys.argv[2], None, sys.argv[3])
        print("Usuario creado.")
    elif len(sys.argv) == 3 and sys.argv[1] == "clave":
        h, s = hash_clave(pedir_clave())
        with conectar() as con:
            n = con.execute("UPDATE usuarios SET hash = ?, salt = ?, intentos_fallidos = 0, bloqueado_hasta = NULL WHERE usuario = ?",
                            (h, s, sys.argv[2])).rowcount
            con.execute("DELETE FROM sesiones WHERE usuario_id = (SELECT id FROM usuarios WHERE usuario = ?)", (sys.argv[2],))
            auditar(con, "consola", "cambio_clave", "usuario", sys.argv[2])
        print("Contraseña actualizada." if n else "No existe ese usuario.")
    else:
        sys.exit(__doc__)
