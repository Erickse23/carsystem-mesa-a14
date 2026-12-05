"""Panel de administración: Hoy, pedidos, clientes, productos (con fotos) y adjuntos de cotizaciones.

Roles: 'gerencia' = administrador; 'asesor' = colaborador. El rol se verifica aquí, no en la pantalla.
"""
import json
import os
import re
import secrets
from datetime import date, datetime, timedelta
from typing import Literal, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .db import BASE, ahora, auditar, conectar, regla
from .reglas import precio_minimo
from .seguridad import fallo_consulta, frenar_envios, requiere, revisar_consulta
from .tienda import PAGADOS, firma_cotizacion, pedido_publico, ruta_entrega

router = APIRouter()
FOTOS_DIR = os.path.join(BASE, "data", "fotos")
ADJ_DIR = os.path.join(BASE, "data", "adjuntos")
TIPOS_IMG = {b"\xff\xd8\xff": ".jpg", b"\x89PNG": ".png", b"RIFF": ".webp"}
MAX_IMG = 4 * 1024 * 1024
SIGUIENTE = {"Pagado": ["Alistado"], "Alistado": ["En camino", "Listo para recoger"], "En camino": ["Entregado"],
             "Listo para recoger": ["Entregado"], "Pendiente pago": ["Cancelado"], "Rechazado": ["Cancelado"]}


def _imagen_valida(data):
    for magia, ext in TIPOS_IMG.items():
        if data.startswith(magia) and (ext != ".webp" or data[8:12] == b"WEBP"):
            return ext
    return None


def guardar_imagen(archivo: UploadFile, carpeta, prefijo):
    data = archivo.file.read(MAX_IMG + 1)
    if len(data) > MAX_IMG:
        raise HTTPException(413, "La foto pesa más de 4 MB. Tómala de nuevo o redúcela.")
    ext = _imagen_valida(data)
    if not ext:
        raise HTTPException(415, "Sube una foto en JPG, PNG o WEBP")
    os.makedirs(carpeta, exist_ok=True)
    nombre = f"{prefijo}-{secrets.token_hex(5)}{ext}"
    with open(os.path.join(carpeta, nombre), "wb") as f:
        f.write(data)
    return nombre


def wa_link(telefono, texto):
    return f"https://wa.me/57{telefono}?text={quote(texto)}" if telefono else None


# ---------- Hoy ----------
@router.get("/api/hoy")
def hoy(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        hoy_txt = date.today().isoformat()
        semana = (date.today() - timedelta(days=date.today().weekday())).isoformat()
        nuevos = [dict(r) for r in con.execute("SELECT pedido_id, nombre, total, entrega, pagado_en, problema FROM pedidos WHERE estado = 'Pagado' ORDER BY pagado_en").fetchall()]
        en_proceso = con.execute("SELECT COUNT(*) FROM pedidos WHERE estado IN ('Alistado','En camino','Listo para recoger')").fetchone()[0]
        pend = [dict(r) for r in con.execute("""SELECT c.cotizacion_id, c.fecha, c.urgencia, c.cantidad, p.producto, cl.nombre AS cliente
                                                FROM cotizaciones c JOIN productos p ON p.sku = c.sku LEFT JOIN clientes cl ON cl.cliente_id = c.cliente_id
                                                WHERE c.estado = 'Pendiente asesor' ORDER BY c.fecha""").fetchall()]
        for r in pend:
            r["minutos"] = int((datetime.now() - datetime.fromisoformat(r["fecha"])).total_seconds() // 60)
        ventas_hoy = con.execute("SELECT COALESCE(SUM(valor_cop),0), COUNT(*) FROM ventas WHERE fecha = ?", (hoy_txt,)).fetchone()
        ventas_sem = con.execute("SELECT COALESCE(SUM(valor_cop),0), COUNT(*) FROM ventas WHERE fecha >= ?", (semana,)).fetchone()
        bajos = [dict(r) for r in con.execute("SELECT sku, producto, stock, stock_minimo FROM productos WHERE activo = 1 AND stock <= stock_minimo ORDER BY stock").fetchall()]
        sin_pagar = con.execute("SELECT COUNT(*) FROM pedidos WHERE estado = 'Pendiente pago'").fetchone()[0]
    return {"pedidos_nuevos": nuevos, "pedidos_en_proceso": en_proceso, "cotizaciones": pend,
            "ventas_hoy": {"valor": ventas_hoy[0], "n": ventas_hoy[1]}, "ventas_semana": {"valor": ventas_sem[0], "n": ventas_sem[1]},
            "bajo_minimo": bajos, "sin_pagar": sin_pagar}


# ---------- Pedidos ----------
@router.get("/api/admin/pedidos")
def listar_pedidos(estado: Optional[str] = None, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        q = "SELECT * FROM pedidos" + (" WHERE estado = ?" if estado else "") + " ORDER BY fecha DESC LIMIT 200"
        rows = con.execute(q, (estado,) if estado else ()).fetchall()
        out = []
        for p in rows:
            d = pedido_publico(con, p)
            d.update(nombre=p["nombre"], telefono=p["telefono"], correo=p["correo"], tipo_cliente=p["tipo_cliente"], notas=p["notas"],
                     problema=p["problema"], cliente_id=p["cliente_id"], canal=p["canal"], campana_id=p["campana_id"],
                     recordatorios=p["recordatorios"], siguientes=SIGUIENTE.get(p["estado"], []),
                     seguimiento=f"/seguimiento?pedido={p['pedido_id']}&t={p['token']}")
            out.append(d)
    return out


class CambioEstado(BaseModel):
    estado: Literal["Alistado", "En camino", "Listo para recoger", "Entregado", "Cancelado"]


MENSAJES = {
    "Alistado": "Hola {n}, tu pedido {id} de Carsystem ya está alistado. {cuando}.",
    "En camino": "Hola {n}, tu pedido {id} de Carsystem va en camino 🚚. Te avisamos al llegar.",
    "Listo para recoger": "Hola {n}, tu pedido {id} ya está listo para recoger en {dir}. Trae tu número de pedido.",
    "Entregado": "Hola {n}, tu pedido {id} fue entregado. ¡Gracias por comprar en Carsystem! Cualquier cosa con la garantía, escríbenos.",
    "Cancelado": "Hola {n}, tu pedido {id} fue cancelado. Si tienes dudas, escríbenos por aquí.",
}


@router.post("/api/admin/pedidos/{pid}/estado")
def cambiar_estado(pid: str, datos: CambioEstado, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
        if not p:
            raise HTTPException(404, "Pedido no encontrado")
        if datos.estado not in SIGUIENTE.get(p["estado"], []):
            raise HTTPException(409, f"Un pedido en '{p['estado']}' no puede pasar a '{datos.estado}'")
        if datos.estado == "En camino" and p["entrega"] != "domicilio":
            raise HTTPException(409, "Este pedido es para recoger en tienda")
        if datos.estado == "Listo para recoger" and p["entrega"] != "recoger":
            raise HTTPException(409, "Este pedido es a domicilio")
        if datos.estado == "Cancelado" and p["estado"] in PAGADOS:
            raise HTTPException(409, "Un pedido pagado no se cancela desde aquí: gestiona la devolución con gerencia")
        con.execute("UPDATE pedidos SET estado = ?, actualizado = ? WHERE pedido_id = ?", (datos.estado, ahora(), pid))
        auditar(con, u["usuario"], "estado_pedido", "pedido", pid, p["estado"], datos.estado)
        texto = MENSAJES[datos.estado].format(n=(p["nombre"] or "").split(" ")[0], id=pid, cuando=ruta_entrega(p["entrega"], con),
                                              dir=regla(con, "recogida_direccion", str, "la tienda"))
    if p["correo"]:
        avisar_make("estado_pedido", pid, "cliente", {"correo": p["correo"], "nombre": p["nombre"], "estado": datos.estado, "texto": texto, "entrega": p["entrega"],
                                                      "seguimiento": f"/seguimiento?pedido={pid}&t={p['token']}"})
    return {"ok": True, "whatsapp": wa_link(p["telefono"], texto), "mensaje": texto}


@router.get("/api/admin/pedidos/{pid}/guia")
def guia(pid: str, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        p = con.execute("SELECT * FROM pedidos WHERE pedido_id = ?", (pid,)).fetchone()
        if not p:
            raise HTTPException(404, "Pedido no encontrado")
        d = pedido_publico(con, p)
        d.update(nombre=p["nombre"], telefono=p["telefono"], direccion=p["direccion"], notas=p["notas"])
    return d


# ---------- Clientes ----------
@router.get("/api/admin/clientes")
def clientes(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        rows = con.execute("""SELECT cl.*, (SELECT COALESCE(SUM(valor_cop),0) FROM ventas v WHERE v.cliente_id = cl.cliente_id) AS compras,
                              (SELECT COUNT(*) FROM cotizaciones c WHERE c.cliente_id = cl.cliente_id) AS cotizaciones,
                              (SELECT COUNT(*) FROM pedidos p WHERE p.cliente_id = cl.cliente_id) AS pedidos
                              FROM clientes cl ORDER BY compras DESC""").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["telefono"] = ("*** *** " + d["telefono"][-4:]) if d.get("telefono") and u["rol"] != "gerencia" else d.get("telefono")
        out.append(d)
    return out


@router.get("/api/admin/clientes/{cid}")
def cliente(cid: str, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        c = con.execute("SELECT * FROM clientes WHERE cliente_id = ?", (cid,)).fetchone()
        if not c:
            raise HTTPException(404, "Cliente no encontrado")
        cot = [dict(r) for r in con.execute("""SELECT c.cotizacion_id, c.fecha, c.estado, c.motivo_perdida, c.cantidad, c.total, p.producto
                                               FROM cotizaciones c JOIN productos p ON p.sku = c.sku WHERE c.cliente_id = ? ORDER BY c.fecha DESC""", (cid,)).fetchall()]
        ped = [dict(r) for r in con.execute("SELECT pedido_id, fecha, estado, total, entrega FROM pedidos WHERE cliente_id = ? ORDER BY fecha DESC", (cid,)).fetchall()]
        ven = [dict(r) for r in con.execute("""SELECT v.venta_id, v.fecha, v.cantidad, v.valor_cop, p.producto FROM ventas v
                                               JOIN productos p ON p.sku = v.sku WHERE v.cliente_id = ? ORDER BY v.fecha DESC""", (cid,)).fetchall()]
        pqr = [dict(r) for r in con.execute("SELECT pqr_id, fecha, tipo, estado, descripcion FROM pqr WHERE cliente_id = ?", (cid,)).fetchall()]
    d = dict(c)
    if u["rol"] != "gerencia" and d.get("telefono"):
        d["telefono"] = "*** *** " + d["telefono"][-4:]
    return {"cliente": d, "cotizaciones": cot, "pedidos": ped, "ventas": ven, "pqr": pqr}


# ---------- Productos (crear, editar ficha, fotos) ----------
class NuevoProducto(BaseModel):
    sku: str = Field(pattern=r"^[A-Z]{2}-\d{3}$")
    producto: str = Field(min_length=3, max_length=80)
    categoria: str = Field(min_length=3, max_length=30)
    marca: str = Field(min_length=2, max_length=40)
    referencia_fabricante: str = Field("", max_length=40)
    precio_cop: int = Field(gt=0, le=50_000_000)
    costo_promedio_cop: int = Field(gt=0, le=50_000_000)
    stock: int = Field(ge=0, le=100_000)
    stock_minimo: int = Field(ge=0, le=10_000)
    garantia_meses: int = Field(ge=0, le=60)
    compatibilidad: str = Field("", max_length=300)
    especificacion: str = Field("", max_length=300)
    descripcion: str = Field("", max_length=1500)


class Ficha(BaseModel):
    producto: Optional[str] = Field(None, min_length=3, max_length=80)
    categoria: Optional[str] = Field(None, min_length=3, max_length=30)
    descripcion: Optional[str] = Field(None, max_length=1500)
    especificacion: Optional[str] = Field(None, max_length=300)
    garantia_meses: Optional[int] = Field(None, ge=0, le=60)
    stock_minimo: Optional[int] = Field(None, ge=0, le=10_000)
    costo_promedio_cop: Optional[int] = Field(None, gt=0, le=50_000_000)
    video_url: Optional[str] = Field(None, max_length=200)
    activo: Optional[bool] = None
    nuevo: Optional[bool] = None


@router.post("/api/admin/productos", status_code=201)
def crear_producto(n: NuevoProducto, u=Depends(requiere("gerencia"))):
    with conectar() as con:
        if con.execute("SELECT 1 FROM productos WHERE sku = ?", (n.sku,)).fetchone():
            raise HTTPException(409, "Ya existe un producto con esa referencia")
        piso = precio_minimo(n.costo_promedio_cop, regla(con, "margen_minimo", float, 0.2))
        if n.precio_cop < piso:
            raise HTTPException(422, f"Con ese costo, el precio mínimo es ${piso:,}".replace(",", "."))
        con.execute("""INSERT INTO productos (sku, producto, categoria, precio_cop, marca, referencia_fabricante, compatibilidad, especificacion,
                       garantia_meses, proveedor, ubicacion, stock, stock_registrado_hoja, stock_minimo, tiempo_reposicion_dias, costo_promedio_cop,
                       unidades_vendidas_jul_sep, descripcion, fotos, activo, nuevo) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,1)""",
                    (n.sku, n.producto, n.categoria, n.precio_cop, n.marca, n.referencia_fabricante, n.compatibilidad, n.especificacion,
                     n.garantia_meses, None, None, n.stock, None, n.stock_minimo, None, n.costo_promedio_cop, 0, n.descripcion, "[]"))
        auditar(con, u["usuario"], "crear_producto", "producto", n.sku, None, f"{n.producto} {n.precio_cop}")
    return {"ok": True}


@router.put("/api/admin/productos/{sku}/ficha")
def editar_ficha(sku: str, f: Ficha, u=Depends(requiere("gerencia"))):
    cambios = {k: v for k, v in f.model_dump().items() if v is not None}
    if "video_url" in cambios and cambios["video_url"] and not re.match(r"^https://(www\.)?(youtube\.com|youtu\.be|vimeo\.com)/", cambios["video_url"]):
        raise HTTPException(422, "El video debe ser un enlace de YouTube o Vimeo")
    if not cambios:
        return {"ok": True}
    with conectar() as con:
        p = con.execute("SELECT * FROM productos WHERE sku = ?", (sku,)).fetchone()
        if not p:
            raise HTTPException(404, "Producto no encontrado")
        for k in ("activo", "nuevo"):
            if k in cambios:
                cambios[k] = int(cambios[k])
        sets = ", ".join(f"{k} = ?" for k in cambios)
        con.execute(f"UPDATE productos SET {sets} WHERE sku = ?", (*cambios.values(), sku))
        auditar(con, u["usuario"], "editar_ficha", "producto", sku, {k: p[k] for k in cambios}, cambios)
    return {"ok": True}


@router.post("/api/admin/productos/{sku}/fotos")
def subir_foto(sku: str, foto: UploadFile = File(...), u=Depends(requiere("gerencia"))):
    with conectar() as con:
        p = con.execute("SELECT fotos FROM productos WHERE sku = ?", (sku,)).fetchone()
        if not p:
            raise HTTPException(404, "Producto no encontrado")
        nombre = guardar_imagen(foto, FOTOS_DIR, sku.lower())
        fotos = json.loads(p["fotos"] or "[]")
        fotos.insert(0, f"/fotos/{nombre}")
        con.execute("UPDATE productos SET fotos = ? WHERE sku = ?", (json.dumps(fotos[:8]), sku))
        auditar(con, u["usuario"], "subir_foto", "producto", sku, None, nombre)
    return {"fotos": fotos[:8]}


@router.post("/api/admin/productos/{sku}/fotos/quitar")
def quitar_foto(sku: str, url: str = Form(..., max_length=300), u=Depends(requiere("gerencia"))):
    with conectar() as con:
        p = con.execute("SELECT fotos FROM productos WHERE sku = ?", (sku,)).fetchone()
        if not p:
            raise HTTPException(404, "Producto no encontrado")
        fotos = [x for x in json.loads(p["fotos"] or "[]") if x != url]
        con.execute("UPDATE productos SET fotos = ? WHERE sku = ?", (json.dumps(fotos), sku))
        auditar(con, u["usuario"], "quitar_foto", "producto", sku, url, None)
    return {"fotos": fotos}


# ---------- Cotizaciones: enlace de pago y foto adjunta ----------
@router.get("/api/admin/cotizaciones/{qid}/enlace-pago")
def enlace_pago(qid: str, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        c = con.execute("""SELECT c.grupo, c.estado, cl.telefono, cl.nombre FROM cotizaciones c LEFT JOIN clientes cl ON cl.cliente_id = c.cliente_id
                           WHERE c.cotizacion_id = ?""", (qid,)).fetchone()
        if not c:
            raise HTTPException(404, "Cotización no encontrada")
        if c["estado"] != "Enviada":
            raise HTTPException(409, "Primero envía la cotización con precio")
        enlace = f"/pagar?cotizacion={c['grupo']}&k={firma_cotizacion(con, c['grupo'])}"
    texto = f"Hola {(c['nombre'] or '').split(' ')[0]}, aquí puedes pagar tu cotización de Carsystem en un paso: "
    return {"enlace": enlace, "texto": texto, "telefono": c["telefono"]}


@router.get("/api/admin/adjuntos/{aid}")
def ver_adjunto(aid: int, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        a = con.execute("SELECT * FROM adjuntos WHERE id = ?", (aid,)).fetchone()
    if not a:
        raise HTTPException(404, "Archivo no encontrado")
    ruta = os.path.join(ADJ_DIR, os.path.basename(a["archivo"]))
    if not os.path.exists(ruta):
        raise HTTPException(404, "Archivo no encontrado")
    return FileResponse(ruta, headers={"Cache-Control": "no-store"})


@router.post("/api/solicitudes/{codigo}/foto", status_code=201)
def foto_solicitud(codigo: str, request: Request, tel4: str = Form(..., pattern=r"^\d{4}$"), foto: UploadFile = File(...)):
    """El cliente adjunta la foto de la pieza o de la placa (opcional). Solo la ve el equipo con sesión."""
    revisar_consulta(request, "sol:" + codigo.upper())
    with conectar() as con:
        r = con.execute("""SELECT cl.telefono FROM cotizaciones c JOIN clientes cl ON cl.cliente_id = c.cliente_id
                           WHERE c.grupo = ? LIMIT 1""", (codigo.upper(),)).fetchone()
        if not r or not (r["telefono"] or "").endswith(tel4):
            fallo_consulta(request, "sol:" + codigo.upper())
            raise HTTPException(404, "No encontramos esa solicitud")
        if con.execute("SELECT COUNT(*) FROM adjuntos WHERE grupo = ?", (codigo.upper(),)).fetchone()[0] >= 3:
            raise HTTPException(409, "Ya adjuntaste 3 fotos a esta solicitud")
        nombre = guardar_imagen(foto, ADJ_DIR, codigo.lower())
        con.execute("INSERT INTO adjuntos (grupo, archivo, tipo, fecha) VALUES (?,?,?,?)", (codigo.upper(), nombre, "foto", ahora()))
    return {"ok": True}


@router.get("/api/faq")
def faq_publica():
    """Base de conocimiento que llena el frente de Contenidos (docs/negocio/faq.csv)."""
    with conectar() as con:
        return [dict(r) for r in con.execute("SELECT pregunta, respuesta FROM faq ORDER BY id").fetchall()]


# ---------- Contacto desde el sitio ----------
from pydantic import field_validator  # noqa: E402

from .integraciones import avisar_make  # noqa: E402


class Contacto(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    telefono: str
    tipo: Literal["Taller", "Particular"] = "Particular"
    vehiculo: Optional[str] = Field(None, max_length=80)
    mensaje: str = Field(min_length=3, max_length=600)
    acepta_datos: bool
    acepta_promos: bool = False

    @field_validator("nombre", "vehiculo", "mensaje")
    @classmethod
    def limpio(cls, v):
        return re.sub(r"[<>]", "", v).strip() if v else v

    @field_validator("telefono")
    @classmethod
    def celular(cls, v):
        d = re.sub(r"\D", "", v or "")
        d = d[2:] if d.startswith("57") and len(d) == 12 else d
        if not re.fullmatch(r"3\d{9}", d):
            raise ValueError("El WhatsApp debe tener 10 dígitos y empezar por 3")
        return d


@router.post("/api/contacto", status_code=201)
def contacto(c: Contacto, request: Request):
    frenar_envios(request, "contacto", 10)
    if not c.acepta_datos:
        raise HTTPException(422, "Necesitamos tu autorización de datos para responderte")
    with conectar() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS contactos_web (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, nombre TEXT,
                       telefono TEXT, tipo TEXT, vehiculo TEXT, mensaje TEXT, acepta_promos INTEGER, atendido INTEGER NOT NULL DEFAULT 0, atendido_por TEXT)""")
        cur = con.execute("INSERT INTO contactos_web (fecha, nombre, telefono, tipo, vehiculo, mensaje, acepta_promos) VALUES (?,?,?,?,?,?,?)",
                          (ahora(), c.nombre, c.telefono, c.tipo, c.vehiculo, c.mensaje, int(c.acepta_promos)))
        mid = cur.lastrowid
    avisar_make("contacto_web", f"M-{mid}", "asesor", {"nombre": c.nombre, "tipo": c.tipo, "vehiculo": c.vehiculo, "mensaje": c.mensaje})
    return {"ok": True, "id": mid}


@router.get("/api/admin/contactos")
def ver_contactos(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS contactos_web (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, nombre TEXT,
                       telefono TEXT, tipo TEXT, vehiculo TEXT, mensaje TEXT, acepta_promos INTEGER, atendido INTEGER NOT NULL DEFAULT 0, atendido_por TEXT)""")
        return [dict(r) for r in con.execute("SELECT * FROM contactos_web ORDER BY atendido, fecha DESC LIMIT 50").fetchall()]


@router.post("/api/admin/contactos/{mid}/atendido")
def marcar_contacto(mid: int, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        con.execute("UPDATE contactos_web SET atendido = 1, atendido_por = ? WHERE id = ?", (u["usuario"], mid))
        auditar(con, u["usuario"], "contacto_atendido", "contacto", str(mid))
    return {"ok": True}
