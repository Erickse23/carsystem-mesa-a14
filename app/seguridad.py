"""Autenticación con hash, sesiones y roles (controles 1 y 2)."""
import hashlib
import hmac
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta

from fastapi import Cookie, Depends, HTTPException, Request

from .db import ahora, conectar

ITERACIONES = 210_000
COOKIE = "cs_sesion"
HORAS_SESION = 8
MAX_INTENTOS = 5          # por usuario y por IP: 5 claves malas → esa IP espera 10 min
MAX_INTENTOS_CUENTA = 30  # por usuario desde cualquier IP: frena un ataque repartido sin dejar que un intruso bloquee al jurado


# ---------- límite de intentos por IP (en memoria; se reinicia con el servidor) ----------
_registro = defaultdict(deque)
_candado = threading.Lock()
MSG_ESPERA = "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."


def ip_cliente(request: Request):
    """IP real del visitante. En Render, Cloudflare la pone en CF-Connecting-IP (y la sobrescribe si el cliente la inventa)."""
    h = request.headers
    ip = h.get("cf-connecting-ip") or (h.get("x-forwarded-for") or "").split(",")[0].strip()
    return ip or (request.client.host if request.client else "?")


def _vigentes(clave, ventana):
    q = _registro[clave]
    corte = time.monotonic() - ventana
    while q and q[0] < corte:
        q.popleft()
    return q


def demasiados(clave, maximo, ventana):
    with _candado:
        return len(_vigentes(clave, ventana)) >= maximo


def anotar(clave):
    with _candado:
        if len(_registro) > 20000:  # limpieza: borra las claves sin eventos recientes
            for k in [k for k, q in _registro.items() if not q or q[-1] < time.monotonic() - 3600]:
                del _registro[k]
        _registro[clave].append(time.monotonic())


def limpiar(clave):
    with _candado:
        _registro.pop(clave, None)


def frenar_envios(request: Request, tipo, maximo, ventana=3600):
    """Formularios públicos (cotizar, contacto, checkout): máximo `maximo` envíos por IP en la ventana."""
    clave = ("envio", tipo, ip_cliente(request))
    if demasiados(clave, maximo, ventana):
        raise HTTPException(429, "Recibimos muchas solicitudes seguidas desde tu conexión. Espera un rato y vuelve a intentarlo.")
    anotar(clave)


def revisar_consulta(request: Request, objetivo):
    """Consultas con los últimos 4 dígitos del celular: 10 fallos por IP en 10 min o 10 fallos sobre el mismo pedido o solicitud en 1 h."""
    if demasiados(("consulta", ip_cliente(request)), 10, 600) or demasiados(("objetivo", objetivo), 10, 3600):
        raise HTTPException(429, MSG_ESPERA)


def fallo_consulta(request: Request, objetivo):
    anotar(("consulta", ip_cliente(request)))
    anotar(("objetivo", objetivo))


def hash_clave(clave, salt=None):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(salt), ITERACIONES).hex()
    return h, salt


def verificar_clave(clave, h, salt):
    return hmac.compare_digest(hash_clave(clave, salt)[0], h)


def crear_usuario(con, usuario, nombre, rol, clave):
    if len(clave) < 10:
        raise ValueError("La contraseña debe tener al menos 10 caracteres")
    h, s = hash_clave(clave)
    con.execute("INSERT INTO usuarios (usuario, nombre, rol, hash, salt) VALUES (?,?,?,?,?)", (usuario, nombre, rol, h, s))


def usuarios_iniciales():
    """Sin contraseñas por defecto: se toman del .env o se generan al azar y se muestran una sola vez."""
    creados = []
    with conectar() as con:
        if con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]:
            return creados
        for rol, nombre in (("asesor", "Asesor de prueba"), ("gerencia", "Gerencia de prueba")):
            usuario = os.environ.get(f"USUARIO_{rol.upper()}", rol)
            clave = os.environ.get(f"CLAVE_{rol.upper()}") or secrets.token_urlsafe(12)
            crear_usuario(con, usuario, nombre, rol, clave)
            creados.append((rol, usuario, clave if not os.environ.get(f"CLAVE_{rol.upper()}") else "(la del archivo .env)"))
    return creados


def iniciar_sesion(usuario, clave, ip="local"):
    clave_ip = ("login", usuario.lower(), ip)
    if demasiados(clave_ip, MAX_INTENTOS, 600):
        return None, "Demasiados intentos. Espera 10 minutos."
    with conectar() as con:
        u = con.execute("SELECT * FROM usuarios WHERE usuario = ? AND activo = 1", (usuario,)).fetchone()
        if not u:
            hash_clave(clave)  # mismo tiempo de respuesta exista o no el usuario
            anotar(clave_ip)
            return None, "Usuario o contraseña incorrectos"
        if u["bloqueado_hasta"] and u["bloqueado_hasta"] > ahora():
            return None, "Cuenta bloqueada por muchos intentos fallidos. Espera 30 minutos."
        if not verificar_clave(clave, u["hash"], u["salt"]):
            anotar(clave_ip)
            intentos = u["intentos_fallidos"] + 1
            bloqueo = (datetime.now() + timedelta(minutes=30)).isoformat(sep=" ") if intentos >= MAX_INTENTOS_CUENTA else None
            con.execute("UPDATE usuarios SET intentos_fallidos = ?, bloqueado_hasta = ? WHERE id = ?",
                        (0 if bloqueo else intentos, bloqueo, u["id"]))
            return None, "Usuario o contraseña incorrectos"
        limpiar(clave_ip)
        token = secrets.token_urlsafe(32)
        con.execute("UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id = ?", (u["id"],))
        con.execute("DELETE FROM sesiones WHERE expira < ?", (ahora(),))
        con.execute("INSERT INTO sesiones VALUES (?,?,?)", (
            hashlib.sha256(token.encode()).hexdigest(), u["id"],
            (datetime.now() + timedelta(hours=HORAS_SESION)).isoformat(sep=" ")))
        con.execute("INSERT INTO auditoria (fecha, usuario, accion) VALUES (?,?,?)", (ahora(), u["usuario"], "inicio_sesion"))
        return token, dict(usuario=u["usuario"], nombre=u["nombre"], rol=u["rol"])


def cerrar_sesion(token):
    if token:
        with conectar() as con:
            con.execute("DELETE FROM sesiones WHERE token_hash = ?", (hashlib.sha256(token.encode()).hexdigest(),))


def usuario_actual(cs_sesion: str = Cookie(None)):
    if not cs_sesion:
        raise HTTPException(401, "Inicia sesión")
    with conectar() as con:
        u = con.execute(
            """SELECT u.usuario, u.nombre, u.rol FROM sesiones s JOIN usuarios u ON u.id = s.usuario_id
               WHERE s.token_hash = ? AND s.expira > ? AND u.activo = 1""",
            (hashlib.sha256(cs_sesion.encode()).hexdigest(), ahora())).fetchone()
    if not u:
        raise HTTPException(401, "Tu sesión terminó. Vuelve a ingresar.")
    return dict(u)


def requiere(*roles):
    """Control 2: el rol se verifica en la API, no en la pantalla."""
    def dep(u=Depends(usuario_actual)):
        if u["rol"] not in roles:
            raise HTTPException(403, "Tu rol no tiene permiso para esta acción")
        return u
    return dep
