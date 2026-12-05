"""Tienda en línea: pago con Wompi (modo pruebas), pedidos, seguimiento y recordatorio de compra.

Reglas de seguridad:
- Wompi recibe la tarjeta en su propia página; aquí solo guardamos referencia y estado.
- El estado "pagado" solo se acepta si Wompi lo confirma (consulta de la transacción o evento con firma verificada).
- El precio lo calcula la API; el navegador solo envía referencias y cantidades.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from typing import List, Literal, Optional

from fastapi import APIRouter, Body, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator

from .db import ahora, auditar, conectar, regla
from .integraciones import avisar_make
from .reglas import cotizar
from .seguridad import fallo_consulta, frenar_envios, revisar_consulta

router = APIRouter()
ESTADOS = ["Pendiente pago", "Pagado", "Alistado", "En camino", "Listo para recoger", "Entregado", "Rechazado", "Cancelado"]
PAGADOS = ("Pagado", "Alistado", "En camino", "Listo para recoger", "Entregado")


# ---------- utilidades ----------
def tel_normal(t):
    d = re.sub(r"\D", "", t or "")
    return d[2:] if d.startswith("57") and len(d) == 12 else d


def secreto_app(con):
    s = os.environ.get("APP_SECRET")
    if s:
        return s
    fila = con.execute("SELECT valor FROM reglas WHERE clave = 'app_secret'").fetchone()
    if fila:
        return fila["valor"]
    s = secrets.token_hex(32)
    con.execute("INSERT INTO reglas VALUES ('app_secret', ?, 'Interno: firma de enlaces (no editar)')", (s,))
    return s


def firma_cotizacion(con, grupo):
    return hmac.new(secreto_app(con).encode(), f"cot:{grupo}".encode(), hashlib.sha256).hexdigest()[:24]


def wompi_config():
    pub = os.environ.get("WOMPI_PUBLIC_KEY", "")
    integ = os.environ.get("WOMPI_INTEGRITY_SECRET", "")
    if not (pub and integ):
        return None
    base = "https://sandbox.wompi.co/v1" if pub.startswith("pub_test") else "https://production.wompi.co/v1"
    return {"public_key": pub, "integrity": integ, "api": base, "pruebas": pub.startswith("pub_test")}


def firma_integridad(referencia, monto_centavos, moneda, secreto):
    """Wompi: SHA256(referencia + monto_en_centavos + moneda + secreto_de_integridad)."""
    return hashlib.sha256(f"{referencia}{monto_centavos}{moneda}{secreto}".encode()).hexdigest()


def base_url(request: Request):
    return os.environ.get("BASE_URL") or str(request.base_url).rstrip("/")


def datos_pago(con, pedido, request):
    cfg = wompi_config()
    if not cfg:
        return {"modo": "simulado"}
    centavos = int(pedido["total"]) * 100
    return {
        "modo": "wompi", "pruebas": cfg["pruebas"], "url": "https://checkout.wompi.co/p/",
        "params": {
            "public-key": cfg["public_key"], "currency": "COP", "amount-in-cents": str(centavos),
            "reference": pedido["referencia"],
            "signature:integrity": firma_integridad(pedido["referencia"], centavos, "COP", cfg["integrity"]),
            "redirect-url": f"{base_url(request)}/pagar/resultado?pedido={pedido['pedido_id']}&t={pedido['token']}",
            "customer-data:email": pedido["correo"] or "", "customer-data:full-name": pedido["nombre"] or "",
            "customer-data:phone-number": pedido["telefono"] or "",
        },
    }


def obtener_cliente(con, nombre, telefono, correo, tipo, canal, campana_id, acepta_rec):
    cli = con.execute("SELECT * FROM clientes WHERE telefono = ?", (telefono,)).fetchone()
    if cli:
        con.execute("""UPDATE clientes SET autoriza_datos = 'Sí', autoriza_datos_fecha = ?, correo = COALESCE(?, correo),
                       autoriza_seguimiento = MAX(autoriza_seguimiento, ?) WHERE cliente_id = ?""",
                    (ahora(), correo, int(acepta_rec), cli["cliente_id"]))
        return cli["cliente_id"], cli["segmento"]
    nums = [int(re.sub(r"\D", "", r[0]) or 0) for r in con.execute("SELECT cliente_id FROM clientes").fetchall()]
    cid = "C" + str(max(nums + [12]) + 1).zfill(3)
    con.execute("""INSERT INTO clientes (cliente_id, nombre, segmento, canal_preferido, fecha_registro, telefono, correo,
                   condicion_pago, autoriza_datos, autoriza_datos_fecha, autoriza_seguimiento, origen)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (cid, nombre, tipo, canal, ahora()[:10], telefono, correo, "Contado", "Sí", ahora(), int(acepta_rec), campana_id or canal))
    return cid, tipo


def leer_campana(codigo):
    if not codigo:
        return None, None
    m = re.fullmatch(r"([A-Z]{2})-([A-Z]{2,6})(\d{2})", codigo.strip().upper())
    canales = {"WA": "WhatsApp", "IG": "Instagram", "FB": "Facebook", "GO": "Google", "EM": "Correo", "WE": "Web", "TE": "Teléfono", "MO": "Mostrador"}
    return (f"{m.group(2)}-{m.group(3)}", canales.get(m.group(1))) if m else (None, None)


def siguiente(con, tabla, campo, prefijo, inicio, relleno=0):
    nums = [int(re.sub(r"\D", "", r[0]) or 0) for r in con.execute(f"SELECT {campo} FROM {tabla} WHERE {campo} LIKE ?", (prefijo + "%",)).fetchall()]
    n = max(nums + [inicio - 1]) + 1
    return prefijo + (str(n).zfill(relleno) if relleno else str(n))


def ruta_entrega(entrega, con, cuando=None):
    d = cuando or datetime.now()
    if entrega == "recoger":
        return f"Listo para recoger en {regla(con, 'recogida_tiempo', str, '1 hora')} en horario de atención"
    manana = regla(con, "corte_manana", str, "10:00")
    tarde = regla(con, "corte_tarde", str, "15:00")
    hh = d.strftime("%H:%M")
    if d.weekday() < 5:
        if hh < manana:
            return "Hoy, en la ruta de la mañana"
        if hh < tarde:
            return "Hoy, en la ruta de la tarde"
    if d.weekday() == 5 and hh < manana:
        return "Hoy, en la ruta de la mañana"
    return "Primera ruta del siguiente día hábil"


def pedido_publico(con, p):
    items = con.execute("""SELECT i.*, pr.producto, pr.fotos FROM pedido_items i JOIN productos pr ON pr.sku = i.sku
                           WHERE i.pedido_id = ?""", (p["pedido_id"],)).fetchall()
    out = {k: p[k] for k in ("pedido_id", "fecha", "entrega", "subtotal", "ahorro", "envio", "total", "estado", "metodo_pago", "pagado_en", "origen")}
    out["direccion"] = p["direccion"]
    out["nombre"] = (p["nombre"] or "").split(" ")[0]
    out["telefono_final"] = (p["telefono"] or "")[-4:]
    out["cuando"] = ruta_entrega(p["entrega"], con)
    out["items"] = [{"sku": i["sku"], "producto": i["producto"], "cantidad": i["cantidad"], "precio_lista": i["precio_lista"],
                     "precio_unitario": i["precio_unitario"], "total": i["total"], "regla": i["regla"],
                     "foto": (json.loads(i["fotos"] or "[]") or [None])[0]} for i in items]
    return out


# ---------- modelos ----------
class ItemC(BaseModel):
    sku: str = Field(pattern=r"^[A-Z]{2}-\d{3}$")
    cantidad: int = Field(ge=1, le=50)


class RefCotizacion(BaseModel):
    codigo: str = Field(pattern=r"^[A-Za-z0-9]{4,8}$")
    tel4: Optional[str] = Field(None, pattern=r"^\d{4}$")
    k: Optional[str] = Field(None, max_length=40)


class Checkout(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    telefono: str
    correo: str = Field(max_length=120)
    tipo_cliente: Literal["Taller", "Particular"] = "Particular"
    entrega: Literal["domicilio", "recoger"]
    direccion: Optional[str] = Field(None, max_length=160)
    notas: Optional[str] = Field(None, max_length=300)
    items: List[ItemC] = Field(default_factory=list, max_length=10)
    cotizacion: Optional[RefCotizacion] = None
    acepta_datos: bool
    acepta_recordatorio: bool = False
    campana: Optional[str] = Field(None, max_length=20)
    canal: str = Field("Web", max_length=20)

    @field_validator("nombre", "direccion", "notas")
    @classmethod
    def limpio(cls, v):
        return re.sub(r"[<>]", "", v).strip() or None if v else v

    @field_validator("telefono")
    @classmethod
    def celular(cls, v):
        d = tel_normal(v)
        if not re.fullmatch(r"3\d{9}", d):
            raise ValueError("El celular debe tener 10 dígitos y empezar por 3")
        return d

    @field_validator("correo")
    @classmethod
    def email(cls, v):
        v = (v or "").strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", v):
            raise ValueError("Revisa el correo: ahí te llega la confirmación")
        return v


# ---------- pago ----------
@router.get("/api/pago/config")
def config_pago():
    cfg = wompi_config()
    with conectar() as con:
        return {"modo": "wompi" if cfg else "simulado", "pruebas": bool(cfg and cfg["pruebas"]) if cfg else True,
                "domicilio_valor": regla(con, "domicilio_valor", int, 8000), "domicilio_zona": regla(con, "domicilio_zona", str, ""),
                "recogida_direccion": regla(con, "recogida_direccion", str, ""), "recogida_tiempo": regla(con, "recogida_tiempo", str, ""),
                "ruta_domicilio": ruta_entrega("domicilio", con), "ruta_recoger": ruta_entrega("recoger", con)}


@router.post("/api/cotizacion-para-pago")
def cotizacion_para_pago(ref: RefCotizacion, request: Request):
    """Trae una cotización vigente para pagarla con el precio que se le dio al cliente."""
    with conectar() as con:
        return _items_de_cotizacion(con, ref, request)


def _items_de_cotizacion(con, ref, request: Request = None):
    objetivo = "sol:" + ref.codigo.upper()  # mismo límite que la consulta de /seguimiento con tel4
    if request is not None:
        revisar_consulta(request, objetivo)
    rows = con.execute("""SELECT c.*, p.producto, p.fotos, p.precio_cop, p.stock, cl.telefono, cl.nombre AS cliente, cl.correo, cl.segmento
                          FROM cotizaciones c JOIN productos p ON p.sku = c.sku JOIN clientes cl ON cl.cliente_id = c.cliente_id
                          WHERE c.grupo = ?""", (ref.codigo.upper(),)).fetchall()
    if not rows:
        if request is not None:
            fallo_consulta(request, objetivo)
        raise HTTPException(404, "No encontramos esa cotización")
    ok = (ref.tel4 and (rows[0]["telefono"] or "").endswith(ref.tel4)) or \
         (ref.k and hmac.compare_digest(ref.k, firma_cotizacion(con, ref.codigo.upper())))
    if not ok:
        if request is not None:
            fallo_consulta(request, objetivo)
        raise HTTPException(404, "No encontramos esa cotización")
    vigentes = [r for r in rows if r["estado"] == "Enviada" and r["precio_unitario"] and (r["vigencia_hasta"] or "") >= ahora()]
    if not vigentes:
        raise HTTPException(409, "Esta cotización ya venció o está en revisión. Pide una nueva y te respondemos rápido.")
    return {"codigo": ref.codigo.upper(), "cliente": {"nombre": rows[0]["cliente"], "telefono_final": (rows[0]["telefono"] or "")[-4:], "segmento": rows[0]["segmento"]},
            "items": [{"cotizacion_id": r["cotizacion_id"], "sku": r["sku"], "producto": r["producto"], "cantidad": r["cantidad"],
                       "precio_lista": r["precio_cop"], "precio_unitario": r["precio_unitario"], "total": r["total"],
                       "vigencia_hasta": r["vigencia_hasta"], "foto": (json.loads(r["fotos"] or "[]") or [None])[0]} for r in vigentes]}


@router.post("/api/checkout", status_code=201)
def checkout(c: Checkout, request: Request):
    frenar_envios(request, "checkout", 30)
    if not c.acepta_datos:
        raise HTTPException(422, "Necesitamos tu autorización de datos para entregarte el pedido (Ley 1581 de 2012)")
    if c.entrega == "domicilio" and (not c.direccion or len(c.direccion) < 6):
        raise HTTPException(422, "Escribe la dirección de entrega, con barrio")
    if not c.items and not c.cotizacion:
        raise HTTPException(422, "Tu carrito está vacío")
    campana_id, canal_c = leer_campana(c.campana)
    with conectar() as con:
        cid, segmento = obtener_cliente(con, c.nombre, c.telefono, c.correo, c.tipo_cliente, canal_c or c.canal, campana_id, c.acepta_recordatorio)
        lineas, grupo = [], None
        if c.cotizacion:
            cot = _items_de_cotizacion(con, c.cotizacion, request)
            grupo = cot["codigo"]
            for it in cot["items"]:
                lineas.append((it["sku"], it["cantidad"], it["precio_lista"], it["precio_unitario"], "Precio de tu cotización " + it["cotizacion_id"]))
        else:
            vistos = {}
            for it in c.items:
                vistos[it.sku] = vistos.get(it.sku, 0) + it.cantidad
            for sku, cant in vistos.items():
                p = con.execute("SELECT * FROM productos WHERE sku = ? AND activo = 1", (sku,)).fetchone()
                if not p:
                    raise HTTPException(404, f"La referencia {sku} ya no está disponible")
                if p["stock"] < cant:
                    raise HTTPException(409, f"Solo hay {p['stock']} de {p['producto']}. Ajusta la cantidad o pide cotización por el resto.")
                pr = cotizar(con, p, cant, segmento)
                lineas.append((sku, cant, pr["precio_lista"], pr["precio_unitario"], pr["regla"]))
        subtotal = sum(l[1] * l[2] for l in lineas)
        items_total = sum(l[1] * l[3] for l in lineas)
        envio = regla(con, "domicilio_valor", int, 8000) if c.entrega == "domicilio" else 0
        pid = siguiente(con, "pedidos", "pedido_id", "P-", 10001)
        token = secrets.token_urlsafe(16)
        con.execute("""INSERT INTO pedidos (pedido_id, fecha, cliente_id, nombre, telefono, correo, tipo_cliente, entrega, direccion, notas,
                       subtotal, ahorro, envio, total, estado, referencia, token, origen, cotizacion_grupo, canal, campana_id,
                       autoriza_recordatorio, actualizado) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (pid, ahora(), cid, c.nombre, c.telefono, c.correo, segmento, c.entrega, c.direccion if c.entrega == "domicilio" else None,
                     c.notas, subtotal, subtotal - items_total, envio, items_total + envio, "Pendiente pago", f"{pid}-1", token,
                     "cotizacion" if grupo else "carrito", grupo, canal_c or c.canal, campana_id, int(c.acepta_recordatorio), ahora()))
        for sku, cant, lista, unit, nombre_regla in lineas:
            con.execute("INSERT INTO pedido_items (pedido_id, sku, cantidad, precio_lista, precio_unitario, total, regla) VALUES (?,?,?,?,?,?,?)",
                        (pid, sku, cant, lista, unit, unit * cant, nombre_regla))
        auditar(con, f"cliente:{cid}", "crear_pedido", "pedido", pid, None, f"{items_total + envio}")
        p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
        return {"pedido": pedido_publico(con, p), "token": token, "pago": datos_pago(con, p, request)}


def _cargar(con, pid, t):
    p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
    if not p or not t or not hmac.compare_digest(p["token"], t):
        raise HTTPException(404, "No encontramos ese pedido")
    return p


def consultar_wompi(tx_id):
    cfg = wompi_config()
    if not cfg or not re.fullmatch(r"[\w-]{4,80}", tx_id or ""):
        return None
    try:
        with urllib.request.urlopen(f"{cfg['api']}/transactions/{tx_id}", timeout=15) as r:
            return json.loads(r.read()).get("data")
    except (urllib.error.URLError, ValueError, TimeoutError):
        return None


def aplicar_pago(con, p, estado_wompi, tx_id=None, metodo=None, usuario="wompi"):
    """Única función que marca un pedido como pagado. Descuenta existencias y registra la venta."""
    if p["estado"] in PAGADOS or p["estado"] == "Cancelado":
        return p["estado"]
    if estado_wompi == "APPROVED":
        items = con.execute("SELECT * FROM pedido_items WHERE pedido_id = ?", (p["pedido_id"],)).fetchall()
        faltan = []
        for i in items:
            s = con.execute("SELECT stock FROM productos WHERE sku = ?", (i["sku"],)).fetchone()["stock"]
            if s < i["cantidad"]:
                faltan.append(f"{i['sku']} (pedido {i['cantidad']}, hay {s})")
        for i in items:
            con.execute("UPDATE productos SET stock = MAX(0, stock - ?) WHERE sku = ?", (i["cantidad"], i["sku"]))
            vid = siguiente(con, "ventas", "venta_id", "V", 45, 3)
            con.execute("INSERT INTO ventas VALUES (?,?,?,?,?,?,?)", (vid, None, ahora()[:10], p["cliente_id"], i["sku"], i["cantidad"], i["total"]))
        if p["cotizacion_grupo"]:
            con.execute("""UPDATE cotizaciones SET estado = 'Ganada', cerrada_en = ?, recuperada = CASE WHEN recordatorios_enviados > 0 THEN 1 ELSE 0 END
                           WHERE grupo = ? AND estado = 'Enviada'""", (ahora(), p["cotizacion_grupo"]))
        con.execute("""UPDATE pedidos SET estado = 'Pagado', pagado_en = ?, wompi_tx = ?, metodo_pago = ?, recuperado = ?, problema = ?, actualizado = ?
                       WHERE pedido_id = ?""", (ahora(), tx_id, metodo, int((p["recordatorios"] or 0) > 0),
                                                 ("Sin existencias suficientes: " + ", ".join(faltan)) if faltan else None, ahora(), p["pedido_id"]))
        auditar(con, usuario, "pago_aprobado", "pedido", p["pedido_id"], p["estado"], f"Pagado {metodo or ''}".strip())
        return "Pagado"
    if estado_wompi in ("DECLINED", "ERROR"):
        con.execute("UPDATE pedidos SET estado = 'Rechazado', wompi_tx = ?, actualizado = ? WHERE pedido_id = ?", (tx_id, ahora(), p["pedido_id"]))
        auditar(con, usuario, "pago_rechazado", "pedido", p["pedido_id"], p["estado"], estado_wompi)
        return "Rechazado"
    if estado_wompi == "VOIDED":
        con.execute("UPDATE pedidos SET estado = 'Cancelado', actualizado = ? WHERE pedido_id = ?", (ahora(), p["pedido_id"]))
        return "Cancelado"
    return p["estado"]


def _avisar_pago(pid):
    """Correos al cambiar el pago: comprobante al cliente y aviso al asesor si se aprobó; reintento si se rechazó."""
    with conectar() as con:
        p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
        if not p or p["estado"] not in ("Pagado", "Rechazado"):
            return
        info = pedido_publico(con, p)
    if p["estado"] == "Rechazado":
        avisar_make("pago_rechazado", pid, "cliente", {"correo": p["correo"], "nombre": p["nombre"], "total": p["total"],
                                                        "enlace": f"/pagar?pedido={pid}&t={p['token']}"})
        return
    avisar_make("pedido_confirmado", pid, "cliente", {"correo": p["correo"], "nombre": p["nombre"], "total": p["total"],
                                                       "subtotal": p["subtotal"], "ahorro": p["ahorro"], "envio": p["envio"],
                                                       "metodo": p["metodo_pago"], "pagado_en": p["pagado_en"],
                                                       "items": [{"sku": i["sku"], "foto": i["foto"], "producto": i["producto"], "cantidad": i["cantidad"], "total": i["total"]}
                                                                 for i in info["items"]],
                                                       "entrega": p["entrega"], "cuando": info["cuando"],
                                                       "seguimiento": f"/seguimiento?pedido={pid}&t={p['token']}"})
    avisar_make("pedido_nuevo", pid, "asesor", {"total": p["total"], "entrega": p["entrega"], "problema": p["problema"]})


@router.get("/api/pedidos/{pid}")
def ver_pedido(pid: str, request: Request, t: str = Query(..., max_length=40), tx: Optional[str] = Query(None, max_length=80)):
    cambio = False
    with conectar() as con:
        p = _cargar(con, pid, t)
        if tx and p["estado"] in ("Pendiente pago", "Rechazado"):
            data = consultar_wompi(tx)
            if data and data.get("reference") == p["referencia"] and int(data.get("amount_in_cents", 0)) == p["total"] * 100:
                antes = p["estado"]
                nuevo = aplicar_pago(con, p, data.get("status"), tx, data.get("payment_method_type"))
                cambio = nuevo in ("Pagado", "Rechazado") and antes != nuevo
                p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
        out = pedido_publico(con, p)
        if p["estado"] in ("Pendiente pago", "Rechazado"):
            out["pago"] = datos_pago(con, p, request)
    if cambio:
        _avisar_pago(pid)
    return out


@router.post("/api/pedidos/{pid}/reintentar")
def reintentar(pid: str, request: Request, t: str = Body(..., embed=True, max_length=40)):
    with conectar() as con:
        p = _cargar(con, pid, t)
        if p["estado"] not in ("Pendiente pago", "Rechazado"):
            raise HTTPException(409, "Este pedido ya no se puede pagar de nuevo")
        n = int(p["referencia"].rsplit("-", 1)[1]) + 1 if p["referencia"] else 1
        con.execute("UPDATE pedidos SET referencia = ?, estado = 'Pendiente pago', actualizado = ? WHERE pedido_id = ?", (f"{pid}-{n}", ahora(), pid))
        p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
        return {"pago": datos_pago(con, p, request)}


@router.post("/api/pedidos/{pid}/simular")
def simular_pago(pid: str, t: str = Body(..., max_length=40), resultado: Literal["APPROVED", "DECLINED"] = Body(...)):
    """Solo existe cuando NO hay llaves de Wompi: permite probar el flujo completo sin pasarela."""
    if wompi_config():
        raise HTTPException(403, "Con Wompi configurado el pago se confirma solo en Wompi")
    with conectar() as con:
        p = _cargar(con, pid, t)
        antes = p["estado"]
        nuevo = aplicar_pago(con, p, resultado, f"SIM-{secrets.token_hex(4)}", "SIMULADO", "simulador")
    if nuevo in ("Pagado", "Rechazado") and antes != nuevo:
        _avisar_pago(pid)
    return {"estado": nuevo}


@router.post("/api/wompi/eventos")
async def eventos_wompi(request: Request):
    """Webhook de Wompi. Se acepta solo si la firma (checksum) coincide con el secreto de eventos."""
    secreto = os.environ.get("WOMPI_EVENTS_SECRET")
    if not secreto:
        raise HTTPException(503, "Eventos de Wompi no configurados")
    ev = await request.json()
    try:
        tx = ev["data"]["transaction"]
        props = ev["signature"]["properties"]
        cadena = "".join(str(_dig(ev["data"], prop)) for prop in props) + str(ev["timestamp"]) + secreto
        if not hmac.compare_digest(hashlib.sha256(cadena.encode()).hexdigest(), str(ev["signature"]["checksum"]).lower()):
            raise HTTPException(401, "Firma inválida")
    except (KeyError, TypeError):
        raise HTTPException(400, "Evento incompleto")
    cambio = None
    with conectar() as con:
        p = con.execute("SELECT * FROM pedidos WHERE referencia = ?", (tx.get("reference"),)).fetchone()
        if p and int(tx.get("amount_in_cents", 0)) == p["total"] * 100:
            antes = p["estado"]
            nuevo = aplicar_pago(con, p, tx.get("status"), tx.get("id"), tx.get("payment_method_type"))
            cambio = p["pedido_id"] if nuevo in ("Pagado", "Rechazado") and antes != nuevo else None
    if cambio:
        _avisar_pago(cambio)
    return {"ok": True}


def _dig(d, ruta):
    for k in ruta.split("."):
        d = d[k]
    return d


# ---------- seguimiento sin iniciar sesión ----------
@router.get("/api/seguimiento-pedido/{pid}")
def seguimiento_pedido(pid: str, request: Request, t: Optional[str] = Query(None, max_length=40),
                       tel4: Optional[str] = Query(None, pattern=r"^\d{4}$")):
    if not t:  # con el enlace de la confirmación (token) no hay límite; con los 4 dígitos del celular sí
        revisar_consulta(request, "ped:" + pid.upper())
    with conectar() as con:
        p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid.upper(),)).fetchone()
        ok = p and ((t and hmac.compare_digest(p["token"], t)) or (tel4 and (p["telefono"] or "").endswith(tel4)))
        if not ok:
            if not t:
                fallo_consulta(request, "ped:" + pid.upper())
            raise HTTPException(404, "No encontramos un pedido con esos datos")
        return pedido_publico(con, p)


@router.post("/api/seguimiento-pedido/{pid}/baja")
def baja_pedido(pid: str, t: str = Body(..., embed=True, max_length=40)):
    with conectar() as con:
        p = _cargar(con, pid.upper(), t)
        con.execute("UPDATE pedidos SET autoriza_recordatorio = 0 WHERE pedido_id = ?", (p["pedido_id"],))
        con.execute("UPDATE clientes SET autoriza_seguimiento = 0 WHERE cliente_id = ?", (p["cliente_id"],))
        auditar(con, f"cliente:{p['cliente_id']}", "baja_recordatorios", "pedido", p["pedido_id"])
    return {"ok": True, "mensaje": "Listo. No te enviaremos más recordatorios."}


# ---------- recordatorio de compra sin terminar (máximo 2, solo con autorización) ----------
def ciclo_compras():
    primero = float(os.environ.get("RECORDATORIO_CARRITO_MINUTOS") or 0)
    segundo = float(os.environ.get("RECORDATORIO_CARRITO_SEGUNDO_MINUTOS", "1440"))
    envios = []
    with conectar() as con:
        primero = primero or regla(con, "recordatorio_carrito_minutos", float, 60)
        rows = con.execute("""SELECT * FROM pedidos WHERE estado IN ('Pendiente pago','Rechazado') AND autoriza_recordatorio = 1
                              AND recordatorios < 2""").fetchall()
        for p in rows:
            ref = p["ultimo_recordatorio"] or p["fecha"]
            espera = primero if not p["recordatorios"] else segundo
            if (datetime.now() - datetime.fromisoformat(ref)).total_seconds() / 60 >= espera:
                con.execute("UPDATE pedidos SET recordatorios = recordatorios + 1, ultimo_recordatorio = ? WHERE pedido_id = ?", (ahora(), p["pedido_id"]))
                auditar(con, "sistema", "recordatorio_compra", "pedido", p["pedido_id"], None, f"#{p['recordatorios'] + 1}")
                envios.append((p["pedido_id"], {"correo": p["correo"], "nombre": (p["nombre"] or "").split(" ")[0], "total": p["total"],
                                                "numero": p["recordatorios"] + 1,
                                                "texto": f"Hola {(p['nombre'] or '').split(' ')[0]}, tu pedido {p['pedido_id']} quedó a un paso. "
                                                         "Puedes terminar el pago aquí:",
                                                "enlace": f"/pagar?pedido={p['pedido_id']}&t={p['token']}",
                                                "baja": "Para no recibir más mensajes responde BAJA"}))
    for pid, datos in envios:
        avisar_make("recordatorio_compra", pid, "cliente", datos)
