"""API de Carsystem Conecta (FastAPI). Es la única puerta a la base de datos y también sirve la web."""
import asyncio
import json
import os
import random
import re
import secrets
import sqlite3
import statistics
from datetime import date, datetime
from typing import List, Literal, Optional

from fastapi import BackgroundTasks, Body, Cookie, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import db
from .db import ahora, auditar, conectar, regla
from .integraciones import alerta_pendiente, alerta_unica, avisar_make, gemini_borrador, registrar
from .reglas import borrador_por_reglas, bajo_reorden, cotizar, precio_minimo, saludo, urgencia_por_reglas
from .seguridad import (COOKIE, HORAS_SESION, cerrar_sesion, fallo_consulta, frenar_envios, iniciar_sesion, ip_cliente,
                        requiere, revisar_consulta, usuario_actual)

BASE = db.BASE
app = FastAPI(title="Carsystem Conecta API", version="1.0", docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")

CANALES = ("Web", "WhatsApp", "Instagram", "Facebook", "Google", "Teléfono", "Mostrador", "Correo")
PREFIJO_CANAL = {"WA": "WhatsApp", "IG": "Instagram", "FB": "Facebook", "GO": "Google", "EM": "Correo", "WE": "Web", "TE": "Teléfono", "MO": "Mostrador"}
MOTIVOS = ("Precio", "Compró a competidor", "Respuesta tardía", "Sin disponibilidad", "Sin seguimiento", "No registrado")
INTERNOS = ("Respuesta tardía", "Sin disponibilidad", "Sin seguimiento", "No registrado")
ORDEN_URG = {"alta": 0, "media": 1, "baja": 2}
app.add_middleware(GZipMiddleware, minimum_size=800)  # ~70 % menos peso en HTML, CSS y JS


# ---------- seguridad HTTP ----------
OCULTAS = ("/_v1", "/muestras")  # páginas de trabajo: no se publican si OCULTAR_MUESTRAS=1 (render.yaml)


@app.middleware("http")
async def cabeceras(request: Request, call_next):
    if os.environ.get("OCULTAR_MUESTRAS") == "1" and request.url.path.startswith(OCULTAS):
        return HTMLResponse(open(os.path.join(WEB, "404.html"), encoding="utf-8").read(), status_code=404)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
    if os.environ.get("COOKIE_SECURE") == "1":  # solo con HTTPS (producción)
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob: https://images.unsplash.com https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
        "script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-src 'none'; "
        "form-action 'self' https://checkout.wompi.co; frame-ancestors 'none'")
    if request.url.path == "/api/docs":  # Swagger UI carga su JS y CSS desde jsDelivr: solo esta página lo permite
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: https://fastapi.tiangolo.com https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "connect-src 'self'; frame-src 'none'; form-action 'self'; frame-ancestors 'none'")
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    elif request.url.path.startswith("/fotos/"):
        resp.headers["Cache-Control"] = "public, max-age=86400"
    else:
        resp.headers["Cache-Control"] = "no-cache"  # el navegador revalida (ETag → 304): los cambios se ven al recargar
    return resp


@app.exception_handler(sqlite3.Error)
async def error_bd(_, exc):
    return JSONResponse({"detail": "Error interno de base de datos"}, status_code=500)


# ---------- utilidades ----------
def fila(r):
    return dict(r) if r else None


def horas_entre(a, b):
    fa = datetime.fromisoformat(a)
    fb = datetime.fromisoformat(b)
    return round((fb - fa).total_seconds() / 3600, 4)


def pesos(n):
    return "$" + f"{int(n):,}".replace(",", ".")


def tel_normal(t):
    d = re.sub(r"\D", "", t or "")
    if d.startswith("57") and len(d) == 12:
        d = d[2:]
    return d


def leer_campana(codigo):
    """?c=WA-CMP01 → ('CMP-01', 'WhatsApp'). Código propio de lanzamiento: WA-LANZ01 → ('LANZ-01', 'WhatsApp')."""
    if not codigo:
        return None, None
    m = re.fullmatch(r"([A-Z]{2})-([A-Z]{2,6})(\d{2})", codigo.strip().upper())
    if not m:
        return None, None
    return f"{m.group(2)}-{m.group(3)}", PREFIJO_CANAL.get(m.group(1))


def siguiente_id(con, tabla, campo, prefijo, inicio):
    filas = con.execute(f"SELECT {campo} FROM {tabla} WHERE {campo} LIKE ?", (prefijo + "%",)).fetchall()
    nums = [int(re.sub(r"\D", "", r[0]) or 0) for r in filas]
    return f"{prefijo}{max(nums + [inicio - 1]) + 1}"


# ---------- modelos ----------
class Item(BaseModel):
    sku: str = Field(pattern=r"^[A-Z]{2}-\d{3}$")
    cantidad: int = Field(ge=1, le=50)
    vehiculo: Optional[str] = Field(None, max_length=80)  # un taller cotiza repuestos para carros distintos

    @field_validator("vehiculo")
    @classmethod
    def limpio(cls, v):
        if v is None:
            return v
        v = re.sub(r"[<>]", "", v).strip()
        return v or None


class Solicitud(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    tipo_cliente: Literal["Taller", "Particular"]
    telefono: str
    correo: Optional[str] = Field(None, max_length=120)
    canal: Literal[CANALES] = "Web"
    campana: Optional[str] = Field(None, max_length=20)
    vehiculo: Optional[str] = Field(None, max_length=80)
    mensaje: Optional[str] = Field(None, max_length=500)
    items: List[Item] = Field(min_length=1, max_length=5)
    acepta_datos: bool
    acepta_seguimiento: bool = False

    @field_validator("nombre", "vehiculo", "mensaje")
    @classmethod
    def limpio(cls, v):
        if v is None:
            return v
        v = re.sub(r"[<>]", "", v).strip()
        return v or None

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
        if v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}", v.strip()):
            raise ValueError("Correo no válido")
        return v.strip().lower() if v else None


class Login(BaseModel):
    usuario: str = Field(min_length=2, max_length=40)
    clave: str = Field(min_length=1, max_length=128)


class Respuesta(BaseModel):
    mensaje: str = Field(min_length=10, max_length=1200)


class Cierre(BaseModel):
    resultado: Literal["Ganada", "Perdida"]
    motivo: Optional[Literal[MOTIVOS]] = None


class CambioProducto(BaseModel):
    precio_cop: Optional[int] = Field(None, gt=0, le=50_000_000)
    stock: Optional[int] = Field(None, ge=0, le=100_000)


class CambioRegla(BaseModel):
    valor: str = Field(min_length=1, max_length=120)


# ---------- catálogo (público) ----------
def producto_publico(p, compat, oferta=None):
    import json as _j
    fotos = _j.loads(p["fotos"] or "[]") if "fotos" in p.keys() else []
    return {
        "fotos": fotos, "foto": fotos[0] if fotos else None, "descripcion": p["descripcion"] if "descripcion" in p.keys() else None,
        "video_url": p["video_url"] if "video_url" in p.keys() else None, "nuevo": bool(p["nuevo"]) if "nuevo" in p.keys() else False, "vendidos": p["unidades_vendidas_jul_sep"] or 0,
        "proveedor": p["proveedor"], "precio_oferta": oferta["precio_unitario"] if oferta and oferta["precio_unitario"] < p["precio_cop"] else None,
        "oferta_nombre": oferta["regla"] if oferta and oferta["precio_unitario"] < p["precio_cop"] else None,
        "sku": p["sku"], "producto": p["producto"], "categoria": p["categoria"], "precio_cop": p["precio_cop"],
        "marca": p["marca"], "referencia_fabricante": p["referencia_fabricante"], "especificacion": p["especificacion"],
        "garantia_meses": p["garantia_meses"], "compatibilidad_texto": p["compatibilidad"],
        "existencias": p["stock"], "disponible": p["stock"] > 0,
        "estado_stock": "agotado" if p["stock"] == 0 else ("ultimas" if p["stock"] <= (p["stock_minimo"] or 0) else "disponible"),
        "tiempo_reposicion_dias": p["tiempo_reposicion_dias"],
        "compatibilidad": compat,
    }


@app.get("/api/catalogo")
def catalogo(marca: Optional[str] = None, linea: Optional[str] = None, anio: Optional[int] = Query(None, ge=1990, le=2030),
             categoria: Optional[str] = None, q: Optional[str] = Query(None, max_length=60)):
    with conectar() as con:
        productos = con.execute("SELECT * FROM productos WHERE activo = 1 ORDER BY categoria, sku").fetchall()
        compat = con.execute("SELECT * FROM compatibilidad").fetchall()
        ofertas = {p["sku"]: cotizar(con, p, 1, "Particular") for p in productos}
    out = []
    for p in productos:
        cs = [dict(c) for c in compat if c["sku"] == p["sku"]]
        if categoria and p["categoria"] != categoria:
            continue
        if marca or linea or anio:
            def coincide(c):
                if marca and c["marca"] != marca:
                    return False
                if linea and c["linea"] != linea:
                    return False
                if anio and c["anio_desde"] and not (c["anio_desde"] <= anio <= c["anio_hasta"]):
                    return False
                return True
            if not any(coincide(c) for c in cs):
                continue
        if q:
            texto = " ".join([p["sku"], p["producto"], p["categoria"], p["marca"] or "", p["compatibilidad"] or ""]).lower()
            if q.lower().strip() not in texto:
                continue
        out.append(producto_publico(p, [{k: c[k] for k in ("marca", "linea", "anio_desde", "anio_hasta", "nota")} for c in cs], ofertas[p["sku"]]))
    return {"total": len(out), "productos": out}


@app.get("/api/producto/{sku}")
def producto_detalle(sku: str):
    with conectar() as con:
        p = con.execute("SELECT * FROM productos WHERE sku = ? AND activo = 1", (sku.upper(),)).fetchone()
        if not p:
            raise HTTPException(404, "Ese producto no existe o ya no está disponible")
        cs = [{k: c[k] for k in ("marca", "linea", "anio_desde", "anio_hasta", "nota")}
              for c in con.execute("SELECT * FROM compatibilidad WHERE sku = ? ORDER BY marca, linea", (p["sku"],)).fetchall()]
        d = producto_publico(p, cs, cotizar(con, p, 1, "Particular"))
        sim = con.execute("""SELECT DISTINCT p.* FROM compatibilidad a JOIN compatibilidad b ON a.marca = b.marca AND a.linea = b.linea
                             JOIN productos p ON p.sku = b.sku WHERE a.sku = ? AND b.sku <> ? AND p.activo = 1 LIMIT 4""", (p["sku"], p["sku"])).fetchall()
        cat = con.execute("SELECT * FROM productos WHERE categoria = ? AND sku <> ? AND activo = 1 LIMIT 4", (p["categoria"], p["sku"])).fetchall()
        d["similares"] = [producto_publico(x, [], cotizar(con, x, 1, "Particular")) for x in sim]
        d["misma_categoria"] = [producto_publico(x, [], cotizar(con, x, 1, "Particular")) for x in cat if x["sku"] not in {s["sku"] for s in sim}]
        d["garantia_texto"] = f"{p['garantia_meses']} meses gestionada por Carsystem con el proveedor"
    return d


@app.get("/api/vehiculos")
def vehiculos():
    with conectar() as con:
        rows = con.execute("SELECT marca, linea, MIN(anio_desde) d, MAX(anio_hasta) h FROM compatibilidad GROUP BY marca, linea ORDER BY marca, linea").fetchall()
    res = {}
    for r in rows:
        res.setdefault(r["marca"], []).append({"linea": r["linea"], "anios": list(range(r["d"], r["h"] + 1)) if r["d"] else []})
    return res


@app.get("/api/sugerencias/{sku}")
def sugerencias(sku: str):
    with conectar() as con:
        rows = con.execute(
            """SELECT DISTINCT p.* FROM compatibilidad a JOIN compatibilidad b ON a.marca = b.marca AND a.linea = b.linea
               JOIN productos p ON p.sku = b.sku WHERE a.sku = ? AND b.sku <> ? AND p.stock > 0 AND p.activo = 1 LIMIT 3""", (sku, sku)).fetchall()
    return [{"sku": r["sku"], "producto": r["producto"], "precio_cop": r["precio_cop"], "categoria": r["categoria"]} for r in rows]


@app.get("/api/oferta")
def oferta():
    with conectar() as con:
        hoy = date.today().isoformat()
        d, h = regla(con, "oferta_desde", str, ""), regla(con, "oferta_hasta", str, "")
        return {"nombre": regla(con, "oferta_nombre", str, ""), "descuento": regla(con, "oferta_descuento", float, 0),
                "segmentos": regla(con, "oferta_segmentos", str, ""), "desde": d, "hasta": h, "activa": bool(d and h and d <= hoy <= h),
                "vigencia_horas": regla(con, "vigencia_horas", int, 48)}


# ---------- solicitud de cotización (pública) ----------
def redactar_con_ia(caso):
    """Pide a Gemini urgencia y borrador para una cotización ya guardada y la actualiza si el asesor aún no respondió."""
    with conectar() as con:
        caso = {**caso, "base_conocimiento": [dict(f) for f in con.execute("SELECT pregunta, respuesta FROM faq ORDER BY id LIMIT 12").fetchall()]}
    qid = caso.pop("cotizacion_id")
    ia = gemini_borrador(caso)  # sin conexión abierta: mientras la IA piensa, la base queda libre
    if not ia:
        return None
    urg, motivo, borrador, fuente = ia
    with conectar() as con:
        antes = con.execute("SELECT urgencia, urgencia_motivo FROM cotizaciones WHERE cotizacion_id = ?", (qid,)).fetchone()
        # si las reglas ya la marcaron alta (el cliente escribió "hoy", "ya", "mañana", "urgente"...), Gemini no la baja
        if antes and antes["urgencia"] == "alta" and urg != "alta":
            urg, motivo = "alta", antes["urgencia_motivo"]
        con.execute("""UPDATE cotizaciones SET urgencia = ?, urgencia_motivo = ?, borrador_ia = COALESCE(?, borrador_ia), ia_fuente = ?
                       WHERE cotizacion_id = ? AND estado = 'Pendiente asesor' AND ia_fuente = 'reglas'""",
                    (urg, motivo, borrador, fuente, qid))
    return urg


def despues_de_solicitud(resultados, para_ia, cliente):
    """Segundo plano: un solo correo al cliente y uno al asesor por solicitud, y los borradores de Gemini.

    El cliente recibe de una vez su código, lo que ya tiene precio (con botón de pagar) y lo que revisa un asesor."""
    codigo = cliente.get("codigo")
    con_precio = [r for r in resultados if r["tipo"] == "automatica"]
    pendientes = [r for r in resultados if r["tipo"] != "automatica"]
    if cliente.get("correo"):
        pagar = ""
        if con_precio:
            from .tienda import firma_cotizacion
            with conectar() as con:
                pagar = f"/pagar?cotizacion={codigo}&k={firma_cotizacion(con, codigo)}"
        avisar_make("cotizacion_lista", codigo, "cliente", {
            **cliente, "pagar": pagar, "total": sum(r["total"] for r in con_precio),
            "vigencia_hasta": min((r["vigencia_hasta"] for r in con_precio), default=""),
            "con_precio": [{k: r.get(k) for k in ("sku", "producto", "cantidad", "precio_unitario", "total", "vehiculo")} for r in con_precio],
            "pendientes": [{k: r.get(k) for k in ("sku", "producto", "cantidad", "vehiculo")} for r in pendientes]})
    urgencias = {}
    for caso in para_ia:
        qid = caso["cotizacion_id"]
        try:
            urgencias[qid] = redactar_con_ia(caso)
        except Exception as e:  # noqa: BLE001 - si la IA falla, queda el borrador por reglas
            print("IA en segundo plano:", e, flush=True)
    if pendientes:
        items = [{"cotizacion_id": r["cotizacion_id"], "producto": r["producto"], "cantidad": r["cantidad"], "vehiculo": r.get("vehiculo"),
                  "urgencia": urgencias.get(r["cotizacion_id"]) or r["urgencia"]} for r in pendientes]
        mayor = min((i["urgencia"] for i in items), key=lambda u: ORDEN_URG.get(u, 1))
        avisar_make("solicitud_para_asesor", pendientes[0]["cotizacion_id"] if len(pendientes) == 1 else codigo, "asesor",
                    {"codigo": codigo, "urgencia": mayor, "items": items,
                     "producto": items[0]["producto"], "cantidad": items[0]["cantidad"]})


@app.post("/api/solicitudes", status_code=201)
def crear_solicitud(s: Solicitud, request: Request = None, tareas: BackgroundTasks = None):
    if request is not None:  # las pruebas llaman la función directo, sin petición HTTP
        frenar_envios(request, "solicitud", 20)
    if not s.acepta_datos:
        raise HTTPException(422, "Para cotizar necesitamos tu autorización de tratamiento de datos (Ley 1581 de 2012)")
    campana_id, canal_campana = leer_campana(s.campana)
    canal = canal_campana or s.canal
    ahora_txt = ahora()
    resultados = []
    para_ia = []  # cotizaciones sin existencias: Gemini redacta su borrador después de responder al cliente
    # Escritura corta: cliente, cotizaciones y auditoría en una sola transacción. El cliente recibe su código al instante.
    with conectar() as con:
        cli = con.execute("SELECT * FROM clientes WHERE telefono = ?", (s.telefono,)).fetchone()
        if cli:
            cid = cli["cliente_id"]
            con.execute("""UPDATE clientes SET autoriza_datos = 'Sí', autoriza_datos_fecha = ?, autoriza_seguimiento = ?,
                           correo = COALESCE(?, correo) WHERE cliente_id = ?""", (ahora_txt, int(s.acepta_seguimiento), s.correo, cid))
            segmento = cli["segmento"]
            condicion = cli["condicion_pago"]
        else:
            cid = siguiente_id(con, "clientes", "cliente_id", "C", 13)
            cid = "C" + cid[1:].zfill(3)
            con.execute("""INSERT INTO clientes (cliente_id, nombre, segmento, canal_preferido, fecha_registro, telefono, correo,
                           vehiculo_o_especialidad, condicion_pago, autoriza_datos, autoriza_datos_fecha, autoriza_seguimiento, origen)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (cid, s.nombre, s.tipo_cliente, canal, ahora_txt[:10], s.telefono, s.correo, s.vehiculo, "Contado",
                         "Sí", ahora_txt, int(s.acepta_seguimiento), campana_id or canal))
            segmento, condicion = s.tipo_cliente, "Contado"
        grupo = secrets.token_hex(3).upper()
        for it in s.items:
            p = con.execute("SELECT * FROM productos WHERE sku = ?", (it.sku,)).fetchone()
            if not p:
                raise HTTPException(404, f"No existe la referencia {it.sku}")
            qid = siguiente_id(con, "cotizaciones", "cotizacion_id", "COT-", 1001)
            version = random.choice("AB") if s.acepta_seguimiento else None
            precio = cotizar(con, p, it.cantidad, segmento)
            base = dict(cotizacion_id=qid, origen_registro="mvp", fecha=ahora_txt, cliente_id=cid, sku=it.sku, cantidad=it.cantidad, canal=canal,
                        campana_id=campana_id, grupo=grupo, vehiculo=it.vehiculo or s.vehiculo, mensaje_cliente=s.mensaje, version_recordatorio=version)
            if p["stock"] >= it.cantidad:
                # Rama 1: hay existencias → respuesta automática en segundos
                respondida = ahora()
                base.update(estado="Enviada", tipo_respuesta="automatica", respondida_en=respondida,
                            horas_respuesta=horas_entre(ahora_txt, respondida), precio_unitario=precio["precio_unitario"],
                            descuento_pct=precio["descuento_pct"], total=precio["total"], regla_aplicada=precio["regla"],
                            vigencia_hasta=precio["vigencia_hasta"])
                cols = ",".join(base)
                con.execute(f"INSERT INTO cotizaciones ({cols}) VALUES ({','.join('?' * len(base))})", list(base.values()))
                resultados.append({"cotizacion_id": qid, "sku": it.sku, "producto": p["producto"], "cantidad": it.cantidad,
                                   "tipo": "automatica", "precio_unitario": precio["precio_unitario"], "precio_lista": precio["precio_lista"],
                                   "total": precio["total"], "regla": precio["regla"], "vigencia_hasta": precio["vigencia_hasta"],
                                   "garantia_meses": p["garantia_meses"], "respondida_en": respondida, "vehiculo": it.vehiculo or s.vehiculo})
            else:
                # Rama 2: sin existencias → IA clasifica y redacta; el asesor revisa y envía
                # Primero queda con urgencia y borrador por reglas; Gemini lo mejora en segundo plano (ver redactar_con_ia)
                urg, motivo = urgencia_por_reglas(segmento, s.mensaje, condicion)
                borrador, fuente = borrador_por_reglas(s.nombre, p, it.cantidad), "reglas"
                para_ia.append({"cotizacion_id": qid, "segmento": segmento, "producto": p["producto"], "sku": p["sku"],
                                "cantidad": it.cantidad, "existencias": p["stock"], "tiempo_reposicion_dias": p["tiempo_reposicion_dias"],
                                "vehiculo": it.vehiculo or s.vehiculo, "mensaje_cliente": s.mensaje, "nombre": saludo(s.nombre).removeprefix("Hola").strip()})
                base.update(estado="Pendiente asesor", tipo_respuesta=None, urgencia=urg, urgencia_motivo=motivo,
                            borrador_ia=borrador, ia_fuente=fuente)
                cols = ",".join(base)
                con.execute(f"INSERT INTO cotizaciones ({cols}) VALUES ({','.join('?' * len(base))})", list(base.values()))
                resultados.append({"cotizacion_id": qid, "sku": it.sku, "producto": p["producto"], "cantidad": it.cantidad,
                                   "tipo": "asesor", "urgencia": urg, "vehiculo": it.vehiculo or s.vehiculo})
        auditar(con, f"cliente:{cid}", "solicitud_cotizacion", "grupo", grupo, None, ",".join(r["cotizacion_id"] for r in resultados))
    datos_cliente = {"correo": s.correo, "nombre": s.nombre, "codigo": grupo}
    if tareas is not None:
        tareas.add_task(despues_de_solicitud, resultados, para_ia, datos_cliente)  # corre después de responder
    else:
        despues_de_solicitud(resultados, para_ia, datos_cliente)
    return {"codigo": grupo, "cliente_id": cid, "telefono_final": s.telefono[-4:], "cotizaciones": resultados}


@app.get("/api/seguimiento/{codigo}")
def seguimiento(codigo: str, request: Request, tel4: str = Query(..., pattern=r"^\d{4}$")):
    revisar_consulta(request, "sol:" + codigo.upper())
    with conectar() as con:
        rows = con.execute(
            """SELECT c.cotizacion_id, c.estado, c.cantidad, c.precio_unitario, c.total, c.vigencia_hasta, c.respondida_en,
                      c.respuesta_enviada, c.tipo_respuesta, c.vehiculo, p.producto, p.sku, cl.telefono
               FROM cotizaciones c JOIN productos p ON p.sku = c.sku JOIN clientes cl ON cl.cliente_id = c.cliente_id
               WHERE c.grupo = ?""", (codigo.upper(),)).fetchall()
    if not rows or not (rows[0]["telefono"] or "").endswith(tel4):
        fallo_consulta(request, "sol:" + codigo.upper())
        raise HTTPException(404, "No encontramos una solicitud con esos datos")
    return [{k: r[k] for k in r.keys() if k != "telefono"} for r in rows]


@app.post("/api/baja")
def baja(request: Request, codigo: str = Body(...), tel4: str = Body(..., pattern=r"^\d{4}$")):
    revisar_consulta(request, "sol:" + codigo.upper())
    with conectar() as con:
        r = con.execute("""SELECT cl.cliente_id, cl.telefono FROM cotizaciones c JOIN clientes cl ON cl.cliente_id = c.cliente_id
                           WHERE c.grupo = ? LIMIT 1""", (codigo.upper(),)).fetchone()
        if not r or not (r["telefono"] or "").endswith(tel4):
            fallo_consulta(request, "sol:" + codigo.upper())
            raise HTTPException(404, "No encontramos una solicitud con esos datos")
        con.execute("UPDATE clientes SET autoriza_seguimiento = 0 WHERE cliente_id = ?", (r["cliente_id"],))
        auditar(con, f"cliente:{r['cliente_id']}", "baja_seguimiento", "cliente", r["cliente_id"])
    return {"ok": True, "mensaje": "Listo. No te enviaremos más recordatorios."}


# ---------- sesión ----------
@app.post("/api/login")
def login(datos: Login, request: Request, response: Response):
    token, info = iniciar_sesion(datos.usuario.strip(), datos.clave, ip_cliente(request))
    if not token:
        raise HTTPException(401, info)
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=HORAS_SESION * 3600,
                        secure=os.environ.get("COOKIE_SECURE", "0") == "1")
    return info


@app.post("/api/logout")
def logout(response: Response, cs_sesion: Optional[str] = Cookie(None)):
    cerrar_sesion(cs_sesion)
    response.delete_cookie(COOKIE)
    return {"ok": True}


@app.get("/api/yo")
def yo(u=Depends(usuario_actual)):
    return u


# ---------- bandeja del asesor ----------
SQL_COT = """SELECT c.*, p.producto, p.stock, p.tiempo_reposicion_dias, cl.nombre AS cliente, cl.segmento, cl.telefono,
             cl.correo, cl.autoriza_datos, cl.autoriza_seguimiento, cl.condicion_pago
             FROM cotizaciones c JOIN productos p ON p.sku = c.sku LEFT JOIN clientes cl ON cl.cliente_id = c.cliente_id"""


@app.get("/api/bandeja")
def bandeja(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        pend = [dict(r) for r in con.execute(SQL_COT + " WHERE c.estado = 'Pendiente asesor' ORDER BY c.fecha").fetchall()]
        abiertas = [dict(r) for r in con.execute(SQL_COT + " WHERE c.estado = 'Enviada' AND c.origen_registro = 'mvp' ORDER BY c.respondida_en DESC").fetchall()]
        cerradas = [dict(r) for r in con.execute(SQL_COT + " WHERE c.estado IN ('Ganada','Perdida') AND c.origen_registro = 'mvp' ORDER BY c.cerrada_en DESC LIMIT 30").fetchall()]
        adj = {}
        for r in con.execute("SELECT id, grupo FROM adjuntos").fetchall():
            adj.setdefault(r["grupo"], []).append(r["id"])
    pend.sort(key=lambda r: (ORDEN_URG.get(r["urgencia"], 1), r["fecha"]))
    for r in pend + abiertas + cerradas:
        r["adjuntos"] = adj.get(r.get("grupo"), [])
        r["telefono"] = ("*** *** " + r["telefono"][-4:]) if r.get("telefono") else None
        r["minutos_espera"] = int((datetime.now() - datetime.fromisoformat(r["fecha"])).total_seconds() // 60) if len(r["fecha"]) > 10 else None
    return {"pendientes": pend, "abiertas": abiertas, "cerradas": cerradas}


def _datos_correo_cot(con, c, precio=None):
    """Lo que el correo necesita para mostrar foto, total y el botón de pagar (enlace firmado: no pide el celular)."""
    from .tienda import firma_cotizacion
    precio = precio or {k: c[k] for k in ("precio_unitario", "total", "vigencia_hasta")}
    return {"sku": c["sku"], "producto": c["producto"], "cantidad": c["cantidad"], "precio_unitario": precio["precio_unitario"],
            "total": precio["total"], "vigencia_hasta": precio["vigencia_hasta"], "codigo": c["grupo"],
            "pagar": f"/pagar?cotizacion={c['grupo']}&k={firma_cotizacion(con, c['grupo'])}" if c["grupo"] else ""}


@app.post("/api/cotizaciones/{qid}/responder")
def responder(qid: str, datos: Respuesta, u=Depends(requiere("asesor", "gerencia"))):
    if re.search(r"\$\s?\d", datos.mensaje):
        raise HTTPException(422, "No escribas precios en el mensaje: el sistema agrega el precio oficial automáticamente")
    with conectar() as con:
        c = con.execute(SQL_COT + " WHERE c.cotizacion_id = ?", (qid,)).fetchone()
        if not c:
            raise HTTPException(404, "Cotización no encontrada")
        if c["estado"] != "Pendiente asesor":
            raise HTTPException(409, "Esta cotización ya fue respondida")
        p = con.execute("SELECT * FROM productos WHERE sku = ?", (c["sku"],)).fetchone()
        precio = cotizar(con, p, c["cantidad"], c["segmento"] or "Particular")
        texto = (f"{datos.mensaje.strip()}\n\nPrecio de referencia: {pesos(precio['precio_unitario'])} por unidad"
                 f" · Total {pesos(precio['total'])} · Vigente hasta {precio['vigencia_hasta'][:16]}")
        respondida = ahora()
        tipo = "asesor_con_ia" if ((c["ia_fuente"] or "").startswith("gemini-v") and not (c["ia_fuente"] or "").endswith("descartado") and c["borrador_ia"] and datos.mensaje.strip() == c["borrador_ia"].strip()) else "asesor"
        con.execute("""UPDATE cotizaciones SET estado = 'Enviada', respuesta_enviada = ?, respondida_en = ?, horas_respuesta = ?,
                       tipo_respuesta = ?, asesor = ?, precio_unitario = ?, descuento_pct = ?, total = ?, regla_aplicada = ?,
                       vigencia_hasta = ? WHERE cotizacion_id = ?""",
                    (texto, respondida, horas_entre(c["fecha"], respondida), tipo, u["usuario"], precio["precio_unitario"],
                     precio["descuento_pct"], precio["total"], precio["regla"], precio["vigencia_hasta"], qid))
        auditar(con, u["usuario"], "responder_cotizacion", "cotizacion", qid, "Pendiente asesor", "Enviada")
        datos_correo = _datos_correo_cot(con, c, precio)
    avisar_make("respuesta_asesor", qid, "cliente", {"correo": c["correo"], "nombre": c["cliente"], "mensaje": datos.mensaje.strip(), **datos_correo})
    return {"ok": True, "mensaje": texto}


@app.post("/api/cotizaciones/{qid}/cerrar")
def cerrar(qid: str, datos: Cierre, u=Depends(requiere("asesor", "gerencia"))):
    if datos.resultado == "Perdida" and not datos.motivo:
        raise HTTPException(422, "El motivo de pérdida es obligatorio")
    with conectar() as con:
        c = con.execute("SELECT * FROM cotizaciones WHERE cotizacion_id = ?", (qid,)).fetchone()
        if not c:
            raise HTTPException(404, "Cotización no encontrada")
        if c["estado"] in ("Ganada", "Perdida"):
            raise HTTPException(409, "La cotización ya está cerrada")
        if datos.resultado == "Ganada":
            if c["estado"] != "Enviada":
                raise HTTPException(409, "Primero responde la cotización con precio")
            p = con.execute("SELECT * FROM productos WHERE sku = ?", (c["sku"],)).fetchone()
            if p["stock"] < c["cantidad"]:
                raise HTTPException(409, f"No hay existencias suficientes ({p['stock']}). Registra primero la llegada del producto.")
            con.execute("UPDATE productos SET stock = stock - ? WHERE sku = ?", (c["cantidad"], c["sku"]))
            vid = siguiente_id(con, "ventas", "venta_id", "V", 45)
            vid = "V" + vid[1:].zfill(3)
            con.execute("INSERT INTO ventas VALUES (?,?,?,?,?,?,?)",
                        (vid, qid, ahora()[:10], c["cliente_id"], c["sku"], c["cantidad"], c["total"] or p["precio_cop"] * c["cantidad"]))
            auditar(con, u["usuario"], "descuento_existencias", "producto", c["sku"], p["stock"], p["stock"] - c["cantidad"])
        con.execute("""UPDATE cotizaciones SET estado = ?, motivo_perdida = ?, cerrada_en = ?, recuperada = ?,
                       asesor = COALESCE(asesor, ?) WHERE cotizacion_id = ?""",
                    (datos.resultado, datos.motivo if datos.resultado == "Perdida" else None, ahora(),
                     int(datos.resultado == "Ganada" and (c["recordatorios_enviados"] or 0) > 0), u["usuario"], qid))
        auditar(con, u["usuario"], "cerrar_cotizacion", "cotizacion", qid, c["estado"], f"{datos.resultado} {datos.motivo or ''}".strip())
    return {"ok": True}


# ---------- seguimiento automático (recordatorios A/B) ----------
TEXTOS_AB = {
    "A": "Hola {nombre}, tu cotización {qid} de {producto} sigue vigente hasta {vig}. ¿Te la separamos? Responde SÍ y la alistamos.",
    "B": "{nombre}, tu precio de {producto} (cotización {qid}) se mantiene hasta {vig}. Las existencias cambian cada día: ¿la confirmamos hoy?",
}


def enviar_recordatorio(con, c, usuario="sistema"):
    maximo = regla(con, "recordatorios_maximos", int, 2)
    if not c["autoriza_seguimiento"] or (c["recordatorios_enviados"] or 0) >= maximo or c["estado"] != "Enviada":
        return False
    if (c["vigencia_hasta"] or "") < ahora():  # vencida: no se le dice al cliente que "sigue vigente"
        return False
    version = c["version_recordatorio"] or random.choice("AB")
    texto = TEXTOS_AB[version].format(nombre=saludo(c["cliente"]).removeprefix("Hola").strip() or "cliente", qid=c["cotizacion_id"], producto=c["producto"].lower(),
                                      vig=(c["vigencia_hasta"] or "")[:16])
    con.execute("""UPDATE cotizaciones SET recordatorios_enviados = recordatorios_enviados + 1, ultimo_recordatorio = ?,
                   version_recordatorio = ? WHERE cotizacion_id = ?""", (ahora(), version, c["cotizacion_id"]))
    auditar(con, usuario, "recordatorio", "cotizacion", c["cotizacion_id"], None, f"versión {version}")
    return {"version": version, "texto": texto, "correo": c["correo"], "nombre": c["cliente"], **_datos_correo_cot(con, c),
            "baja": "Puedes darte de baja con el enlace «No quiero más recordatorios» de tu cotización o respondiendo BAJA"}


def ciclo_seguimiento():
    minutos = float(os.environ.get("SEGUIMIENTO_MINUTOS", "1440"))
    envios = []
    with conectar() as con:
        rows = con.execute(SQL_COT + " WHERE c.estado = 'Enviada' AND c.origen_registro = 'mvp'").fetchall()
        for c in rows:
            ref = c["ultimo_recordatorio"] or c["respondida_en"]
            if ref and (datetime.now() - datetime.fromisoformat(ref)).total_seconds() / 60 >= minutos:
                r = enviar_recordatorio(con, c)
                if r:
                    envios.append((c["cotizacion_id"], r))
    for qid, r in envios:
        avisar_make("recordatorio_seguimiento", qid, "cliente", r)
    from .tienda import ciclo_compras
    ciclo_compras()
    revisar_alertas()


def revisar_alertas():
    """Alertas a Make para gerencia (una vez al día por caso): punto de reorden (INV-01) y ROAS bajo el umbral."""
    with conectar() as con:
        bajos = con.execute("SELECT sku, producto, stock, stock_minimo FROM productos WHERE activo = 1 AND stock <= stock_minimo").fetchall()
        umbral = regla(con, "roas_minimo", float, 4.0)
        campanas = [c for c in calcular_kpis(con)["indicadores"][7]["actual"] if c["roas"] is not None and c["roas"] < umbral]
    casos = [("alerta_reorden", p["sku"], {"sku": p["sku"], "producto": p["producto"], "existencias": p["stock"], "minimo": p["stock_minimo"]})
             for p in bajos]
    casos += [("alerta_roas", c["campana_id"], {"campana": c["campana_id"], "nombre": c["nombre"], "roas": c["roas"],
                                                "umbral": umbral, "inversion_cop": c["inversion_cop"]}) for c in campanas]
    if _ARRANQUE["primera"]:
        # al iniciar (cada reinicio de Render recrea la base) llega UN resumen, no un correo por alerta
        _ARRANQUE["primera"] = False
        nuevos = [c for c in casos if alerta_pendiente(c[0], c[1])]
        if nuevos:
            avisar_make("resumen_alertas", "RESUMEN", "gerencia", {"alertas": [{"evento": e, **d} for e, _, d in nuevos]})
            for e, k, d in nuevos:
                registrar(e, k, "gerencia", "en resumen", json.dumps(d, ensure_ascii=False))
        return
    for evento, clave, datos in casos:
        alerta_unica(evento, clave, "gerencia", datos)


_ARRANQUE = {"primera": True}


async def bucle_seguimiento():
    while True:
        try:
            await asyncio.get_event_loop().run_in_executor(None, ciclo_seguimiento)
        except Exception as e:  # noqa: BLE001 - el bucle nunca debe morir
            print("seguimiento:", e)
        await asyncio.sleep(30)


@app.post("/api/cotizaciones/{qid}/recordatorio")
def recordatorio_manual(qid: str, u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        c = con.execute(SQL_COT + " WHERE c.cotizacion_id = ?", (qid,)).fetchone()
        if not c:
            raise HTTPException(404, "Cotización no encontrada")
        r = enviar_recordatorio(con, c, u["usuario"])
    if not r:
        raise HTTPException(409, "No se puede enviar: sin autorización de seguimiento, cerrada o ya se enviaron los 2 recordatorios")
    avisar_make("recordatorio_seguimiento", qid, "cliente", r)
    return r


# ---------- gestión (gerencia) ----------
@app.get("/api/productos")
def productos_internos(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM productos ORDER BY sku").fetchall()]
        margen = regla(con, "margen_minimo", float, 0.2)
    for r in rows:
        r["reorden"] = bajo_reorden(r)
        r["precio_minimo"] = precio_minimo(r["costo_promedio_cop"], margen)
        if u["rol"] != "gerencia":
            r.pop("costo_promedio_cop", None)
            r.pop("precio_minimo", None)
    return rows


@app.patch("/api/productos/{sku}")
def cambiar_producto(sku: str, datos: CambioProducto, u=Depends(requiere("gerencia"))):
    with conectar() as con:
        p = con.execute("SELECT * FROM productos WHERE sku = ?", (sku,)).fetchone()
        if not p:
            raise HTTPException(404, "Producto no encontrado")
        if datos.precio_cop is not None:
            piso = precio_minimo(p["costo_promedio_cop"], regla(con, "margen_minimo", float, 0.2))
            if datos.precio_cop < piso:
                raise HTTPException(422, f"El precio no puede ser menor a {pesos(piso)} (margen mínimo)")
            con.execute("UPDATE productos SET precio_cop = ? WHERE sku = ?", (datos.precio_cop, sku))
            auditar(con, u["usuario"], "cambio_precio", "producto", sku, p["precio_cop"], datos.precio_cop)
        if datos.stock is not None:
            con.execute("UPDATE productos SET stock = ? WHERE sku = ?", (datos.stock, sku))
            auditar(con, u["usuario"], "conteo_existencias", "producto", sku, p["stock"], datos.stock)
    return {"ok": True}


@app.get("/api/reglas")
def ver_reglas(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        return [dict(r) for r in con.execute("SELECT * FROM reglas WHERE clave != 'app_secret' ORDER BY clave").fetchall()]


@app.patch("/api/reglas/{clave}")
def cambiar_regla(clave: str, datos: CambioRegla, u=Depends(requiere("gerencia"))):
    with conectar() as con:
        r = con.execute("SELECT * FROM reglas WHERE clave = ? AND clave != 'app_secret'", (clave,)).fetchone()
        if not r:
            raise HTTPException(404, "Regla no encontrada")
        if clave in ("margen_minimo", "oferta_descuento", "descuento_taller"):
            try:
                v = float(datos.valor)
            except ValueError:
                raise HTTPException(422, "Debe ser un número, por ejemplo 0.05")
            if not 0 <= v < 0.9:
                raise HTTPException(422, "Valor fuera de rango (0 a 0.9)")
            if clave == "margen_minimo" and v < 0.05:
                raise HTTPException(422, "El margen mínimo no puede bajar del 5 %")
        if clave in ("vigencia_horas", "recordatorios_maximos"):
            if not datos.valor.strip().isdigit() or not 1 <= int(datos.valor) <= (720 if clave == "vigencia_horas" else 5):
                raise HTTPException(422, "Debe ser un número entero" + (" de 1 a 720 horas" if clave == "vigencia_horas" else " de 1 a 5"))
        if clave in ("oferta_desde", "oferta_hasta"):
            try:
                date.fromisoformat(datos.valor.strip())
            except ValueError:
                raise HTTPException(422, "Usa el formato de fecha AAAA-MM-DD, por ejemplo 2026-12-31")
        con.execute("UPDATE reglas SET valor = ? WHERE clave = ?", (datos.valor, clave))
        auditar(con, u["usuario"], "cambio_regla", "regla", clave, r["valor"], datos.valor)
    return {"ok": True}


@app.get("/api/auditoria")
def ver_auditoria(u=Depends(requiere("gerencia"))):
    with conectar() as con:
        return [dict(r) for r in con.execute("SELECT * FROM auditoria ORDER BY id DESC LIMIT 200").fetchall()]


@app.get("/api/notificaciones")
def ver_notificaciones(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        return [dict(r) for r in con.execute("SELECT * FROM notificaciones ORDER BY id DESC LIMIT 100").fetchall()]


@app.get("/api/rfm")
def rfm(u=Depends(requiere("gerencia"))):
    """Cartera RFM: recencia, frecuencia y monto por cliente. Solo gerencia."""
    with conectar() as con:
        rows = con.execute("""SELECT v.cliente_id, cl.nombre, cl.segmento, cl.condicion_pago, MAX(v.fecha) ultima,
                              COUNT(*) frecuencia, SUM(v.valor_cop) monto FROM ventas v LEFT JOIN clientes cl ON cl.cliente_id = v.cliente_id
                              GROUP BY v.cliente_id ORDER BY monto DESC""").fetchall()
    if not rows:
        return []
    hoy = date.today()
    data = [dict(r, recencia_dias=(hoy - date.fromisoformat(r["ultima"][:10])).days) for r in rows]

    def puntaje(valores, v, inverso=False):
        orden = sorted(valores)
        pos = orden.index(v) / max(1, len(orden) - 1)
        p = 1 + round(pos * 2)
        return 4 - p if inverso else p
    rec = [d["recencia_dias"] for d in data]
    fre = [d["frecuencia"] for d in data]
    mon = [d["monto"] for d in data]
    for d in data:
        d["R"], d["F"], d["M"] = puntaje(rec, d["recencia_dias"], True), puntaje(fre, d["frecuencia"]), puntaje(mon, d["monto"])
        s = d["R"] + d["F"] + d["M"]
        d["grupo"] = "Clave: cuidar" if s >= 8 else ("Recurrente: crecer" if s >= 6 else ("En riesgo: reactivar" if d["R"] == 1 else "Ocasional"))
    return data


# ---------- indicadores (tablero y Power BI) ----------
def mediana(v):
    return round(statistics.median(v), 2) if v else None


def calcular_kpis(con):
    hist = con.execute("SELECT * FROM cotizaciones WHERE origen_registro = 'historico'").fetchall()
    mvp = con.execute("SELECT c.*, cl.segmento FROM cotizaciones c LEFT JOIN clientes cl ON cl.cliente_id = c.cliente_id WHERE origen_registro = 'mvp'").fetchall()
    resp_mvp = [r["horas_respuesta"] for r in mvp if r["horas_respuesta"] is not None]

    def cierre(rows):
        g = sum(1 for r in rows if r["estado"] == "Ganada")
        p = sum(1 for r in rows if r["estado"] == "Perdida")
        return round(100 * g / (g + p), 1) if g + p else None
    inter = con.execute("SELECT origen_contacto FROM interacciones").fetchall()
    con_origen_hist = round(100 * sum(1 for i in inter if i["origen_contacto"] and i["origen_contacto"] != "No registrado") / len(inter), 1) if inter else None
    con_canal_mvp = round(100 * sum(1 for r in mvp if r["canal"]) / len(mvp), 1) if mvp else None
    con_campana_mvp = round(100 * sum(1 for r in mvp if r["campana_id"]) / len(mvp), 1) if mvp else None
    con_rec = [r for r in mvp if (r["recordatorios_enviados"] or 0) > 0]
    grupos = {}
    for r in mvp:
        grupos.setdefault(r["grupo"], []).append(r)
    cruzadas = sum(1 for g in grupos.values() if len(g) > 1)

    def por_segmento(rows, clientes_hist=None):
        out = {}
        for seg in ("Taller", "Particular"):
            sub = [r for r in rows if (r["segmento"] if "segmento" in r.keys() else clientes_hist.get(r["cliente_id"])) == seg]
            out[seg] = cierre(sub)
        return out
    seg_hist = {r["cliente_id"]: r["segmento"] for r in con.execute("SELECT cliente_id, segmento FROM clientes").fetchall()}
    meta = lambda clave, d=None: regla(con, clave, float, d)  # noqa: E731 - metas que fija el frente de negocio en la tabla reglas
    seg_base = por_segmento(hist, seg_hist)
    camp = []
    for k in con.execute("SELECT * FROM campanas").fetchall():
        extra = con.execute("""SELECT COALESCE(SUM(v.valor_cop),0) FROM ventas v JOIN cotizaciones c ON c.cotizacion_id = v.cotizacion_id
                               WHERE c.campana_id = ? AND c.origen_registro = 'mvp'""", (k["campana_id"],)).fetchone()[0]
        ventas = (k["valor_ventas_con_origen_cop"] or 0) + extra
        camp.append({"campana_id": k["campana_id"], "nombre": k["nombre"], "canal": k["canal"], "inversion_cop": k["inversion_cop"],
                     "ventas_cop": ventas, "ventas_mvp_cop": extra,
                     "roas": round(ventas / k["inversion_cop"], 2) if k["inversion_cop"] else None,
                     "roas_base": round((k["valor_ventas_con_origen_cop"] or 0) / k["inversion_cop"], 2) if k["inversion_cop"] else None})
    ab = {}
    for v in ("A", "B"):
        sub = [r for r in con_rec if r["version_recordatorio"] == v]
        ab[v] = {"enviados": len(sub), "ganadas": sum(1 for r in sub if r["estado"] == "Ganada"),
                 "conversion": round(100 * sum(1 for r in sub if r["estado"] == "Ganada") / len(sub), 1) if sub else None}
    return {
        "actualizado": ahora(),
        "cotizaciones_mvp": len(mvp),
        "indicadores": [
            {"id": "tiempo_respuesta", "nombre": "Tiempo de respuesta (mediana, horas)", "linea_base": mediana([r["horas_respuesta"] for r in hist if r["horas_respuesta"] is not None]),
             "actual": mediana(resp_mvp), "meta": 1.0, "sentido": "menor"},
            {"id": "respuestas_automaticas", "nombre": "Respuestas automáticas (%)", "linea_base": 0.0,
             "actual": round(100 * sum(1 for r in mvp if r["tipo_respuesta"] == "automatica") / len(mvp), 1) if mvp else None, "meta": 60.0, "sentido": "mayor"},
            {"id": "tasa_cierre", "nombre": "Tasa de cierre (%)", "linea_base": cierre(hist), "actual": cierre(mvp), "meta": meta("meta_cierre", 60.0), "sentido": "mayor"},
            {"id": "cotizaciones_con_canal", "nombre": "Cotizaciones con canal y origen (%)", "linea_base": 76.0,
             "actual": con_canal_mvp, "meta": 100.0, "sentido": "mayor",
             "detalle": {"con_codigo_campana_mvp": con_campana_mvp, "contactos_con_origen_hist": con_origen_hist,
                         "nota_base": "COT-01: 73 de 96 cotizaciones con origen (23 sin registrar); en contactos (INT-01) es el 83 %"}},
            {"id": "recuperadas_recordatorio", "nombre": "Recuperadas tras recordatorio", "linea_base": 0,
             "actual": sum(1 for r in con_rec if r["estado"] == "Ganada"), "meta": meta("meta_recuperadas"), "sentido": "mayor",
             "detalle": {"con_recordatorio": len(con_rec), "nota_base": "sin registro en el expediente"}},
            {"id": "venta_cruzada", "nombre": "Solicitudes con venta cruzada (%)", "linea_base": 0,
             "actual": round(100 * cruzadas / len(grupos), 1) if grupos else None, "meta": meta("meta_venta_cruzada"), "sentido": "mayor",
             "detalle": {"nota_base": "sin registro en el expediente"}},
            {"id": "conversion_segmento", "nombre": "Conversión por segmento (%)", "linea_base": seg_base,
             "actual": por_segmento(mvp), "meta": {"Taller": meta("meta_conversion_taller", seg_base.get("Taller")),
                                                   "Particular": meta("meta_conversion_particular", seg_base.get("Particular"))}, "sentido": "mayor"},
            {"id": "roas_campana", "nombre": "ROAS por campaña", "linea_base": {c["campana_id"]: c["roas_base"] for c in camp},
             "actual": camp, "meta": meta("roas_minimo", 4.0), "sentido": "mayor"},
            {"id": "ab_recordatorio", "nombre": "Conversión por versión A/B del recordatorio", "linea_base": None, "actual": ab,
             "meta": "Gana la que convierte mejor", "sentido": "mayor"},
        ],
        "perdidas_por_motivo": [dict(r) for r in con.execute(
            "SELECT motivo_perdida motivo, COUNT(*) n, origen_registro origen FROM cotizaciones WHERE estado = 'Perdida' GROUP BY motivo_perdida, origen_registro").fetchall()],
        "inventario": {"hoja": con.execute("SELECT SUM(stock_registrado_hoja) FROM productos").fetchone()[0],
                       "fisico_actual": con.execute("SELECT SUM(stock) FROM productos").fetchone()[0],
                       "bajo_reorden": [r[0] for r in con.execute("SELECT sku FROM productos WHERE stock <= stock_minimo").fetchall()]},
    }


@app.get("/api/tablero")
def tablero(u=Depends(requiere("asesor", "gerencia"))):
    with conectar() as con:
        return calcular_kpis(con)


def token_reporte(token: str = Query(...)):
    esperado = os.environ.get("REPORTE_TOKEN")
    if not esperado:
        raise HTTPException(503, "Reporte deshabilitado: define REPORTE_TOKEN en el archivo .env")
    if not secrets.compare_digest(token, esperado):
        raise HTTPException(401, "Token de reporte inválido")


def conexion_lectura():
    con = sqlite3.connect(f"file:{db.DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


@app.get("/api/reporte/kpis", dependencies=[Depends(token_reporte)])
def reporte_kpis():
    """Endpoint de solo lectura para Power BI (conector Web)."""
    con = conexion_lectura()
    try:
        k = calcular_kpis(con)
    finally:
        con.close()
    filas = []

    def fila(iid, nombre, base, actual, meta, sentido):
        filas.append({"id": iid, "indicador": nombre, "linea_base": base, "actual": actual,
                      "meta": meta if isinstance(meta, (int, float)) else None, "sentido": sentido, "actualizado": k["actualizado"]})
    for i in k["indicadores"]:
        if i["id"] == "conversion_segmento":
            for seg in ("Taller", "Particular"):
                fila(f"conversion_{seg.lower()}", f"Conversión {seg} (%)", i["linea_base"].get(seg), i["actual"].get(seg), i["meta"].get(seg), "mayor")
        elif i["id"] == "roas_campana":
            for c in i["actual"]:
                fila(f"roas_{c['campana_id']}", f"ROAS {c['campana_id']} · {c['nombre']}", c["roas_base"], c["roas"], i["meta"], "mayor")
        elif i["id"] == "ab_recordatorio":
            for v, d in i["actual"].items():
                fila(f"ab_{v}", f"Conversión recordatorio versión {v} (%)", None, d["conversion"], None, "mayor")
        else:
            fila(i["id"], i["nombre"], i["linea_base"], i["actual"], i["meta"], i["sentido"])
    return filas


@app.get("/api/reporte/{tabla}", dependencies=[Depends(token_reporte)])
def reporte_tabla(tabla: Literal["cotizaciones", "ventas", "campanas", "productos", "interacciones", "pqr"]):
    con = conexion_lectura()
    try:
        cols = {"productos": "sku, producto, categoria, precio_cop, marca, stock, stock_registrado_hoja, stock_minimo",
                "cotizaciones": """cotizacion_id, fecha, cliente_id, sku, cantidad, canal, campana_id, horas_respuesta, estado,
                                   motivo_perdida, origen_registro, tipo_respuesta, total, version_recordatorio, recordatorios_enviados, recuperada, grupo"""}
        rows = con.execute(f"SELECT {cols.get(tabla, '*')} FROM {tabla}").fetchall()
    finally:
        con.close()
    return [dict(r) for r in rows]


# ---------- arranque ----------
@app.on_event("startup")
async def arranque():
    asyncio.get_event_loop().create_task(bucle_seguimiento())


# ---------- tienda, panel y páginas con dirección limpia ----------
from fastapi.responses import FileResponse  # noqa: E402
from . import gestion, tienda  # noqa: E402

app.include_router(tienda.router)
app.include_router(gestion.router)
WEB = os.path.join(BASE, "web")
PAGINAS = {"tienda": "tienda.html", "cotizar": "cotizar.html", "pagar": "pagar.html", "seguimiento": "seguimiento.html",
           "nosotros": "nosotros.html", "politicas": "politicas.html", "ayuda": "ayuda.html", "panel": "panel.html",
           "empleo": "empleo.html", "blog": "blog.html"}


OG_IMAGEN = "https://images.unsplash.com/photo-1613214150384-14921ff659b2?auto=format&fit=crop&w=1200&h=630&q=70"


def _esc(t):
    return str(t or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def html_seo(request: Request, archivo, status=200, titulo=None, descripcion=None, imagen=None, extra=""):
    """Sirve una página agregando en el servidor lo que leen Google, WhatsApp y Facebook: canonical, Open Graph y favicon."""
    h = open(os.path.join(WEB, archivo), encoding="utf-8").read()
    base = (os.environ.get("BASE_URL") or str(request.base_url)).rstrip("/")
    if titulo:
        h = re.sub(r"<title>.*?</title>", f"<title>{_esc(titulo)}</title>", h, count=1, flags=re.S)
    if descripcion:
        h = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{_esc(descripcion)}">', h, count=1)
    t = re.search(r"<title>(.*?)</title>", h, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)">', h)
    tags = [f'<link rel="canonical" href="{base}{request.url.path}">', '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
            '<meta name="theme-color" content="#0D1A22">', '<meta property="og:site_name" content="Carsystem">', '<meta property="og:locale" content="es_CO">',
            f'<meta property="og:url" content="{base}{request.url.path}">', f'<meta property="og:image" content="{_esc(imagen or OG_IMAGEN)}">',
            '<meta name="twitter:card" content="summary_large_image">']
    if t and "og:title" not in h:
        tags.append(f'<meta property="og:title" content="{t.group(1).strip()}">')
    if d and "og:description" not in h:
        tags.append(f'<meta property="og:description" content="{d.group(1)}">')
    if "og:type" not in h:
        tags.append('<meta property="og:type" content="website">')
    h = h.replace("</head>", "\n".join(tags) + extra + "\n</head>", 1)
    return HTMLResponse(h, status_code=status)


def _producto_publico(sku):
    with conectar() as con:
        return con.execute("SELECT * FROM productos WHERE sku = ? AND activo = 1", (sku.upper(),)).fetchone()


@app.get("/", include_in_schema=False)
def pagina_inicio(request: Request):
    return html_seo(request, "index.html")


@app.get("/producto/{sku}", include_in_schema=False)
def pagina_producto(sku: str, request: Request):
    import json as _j
    p = _producto_publico(sku)
    if not p:
        return html_seo(request, "404.html", status=404)
    fotos = _j.loads(p["fotos"] or "[]")
    base = (os.environ.get("BASE_URL") or str(request.base_url)).rstrip("/")
    desc = f"{p['producto']} {p['marca']} ({p['sku']}), referencia {p['referencia_fabricante']}. {p['compatibilidad']}. Garantía de {p['garantia_meses']} meses. Entrega el mismo día en Medellín."
    ld = {"@context": "https://schema.org", "@type": "Product", "name": p["producto"], "sku": p["sku"], "mpn": p["referencia_fabricante"],
          "brand": {"@type": "Brand", "name": p["marca"]}, "image": fotos, "description": p["descripcion"] or desc, "category": p["categoria"],
          "offers": {"@type": "Offer", "priceCurrency": "COP", "price": p["precio_cop"], "url": f"{base}/producto/{p['sku']}",
                     "availability": "https://schema.org/InStock" if p["stock"] > 0 else "https://schema.org/BackOrder",
                     "seller": {"@type": "Organization", "name": "Carsystem"}}}
    extra = '\n<meta property="og:type" content="product">\n<script type="application/ld+json" id="ld-srv">' + _j.dumps(ld, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
    r = html_seo(request, "producto.html", titulo=f"{p['producto']} {p['marca']} ({p['sku']}) · Carsystem Medellín", descripcion=desc[:160],
                 imagen=(fotos[0] if fotos else None), extra=extra)
    r.body = r.body.replace(b'<div class="skel" style="height:520px;margin-top:20px"></div>',
                            f'<h1 class="sr">{_esc(p["producto"])} {_esc(p["marca"])}</h1><div class="skel" style="height:520px;margin-top:20px"></div>'.encode(), 1)
    r.headers["content-length"] = str(len(r.body))
    return r


@app.get("/ficha/{sku}", include_in_schema=False)
def pagina_ficha(sku: str, request: Request):
    if not _producto_publico(sku):
        return html_seo(request, "404.html", status=404)
    return FileResponse(os.path.join(WEB, "ficha.html"))


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(os.path.join(WEB, "favicon.svg"), media_type="image/svg+xml")


@app.get("/robots.txt", include_in_schema=False)
def robots(request: Request):
    base = (os.environ.get("BASE_URL") or str(request.base_url)).rstrip("/")
    return PlainTextResponse("User-agent: *\nAllow: /\nDisallow: /panel\nDisallow: /pagar\nDisallow: /seguimiento\nDisallow: /api/\n"
                             f"Disallow: /muestras/\nDisallow: /_v1/\nDisallow: /ficha/\n\nSitemap: {base}/sitemap.xml\n")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap(request: Request):
    base = (os.environ.get("BASE_URL") or str(request.base_url)).rstrip("/")
    with conectar() as con:
        skus = [r[0] for r in con.execute("SELECT sku FROM productos WHERE activo = 1 ORDER BY sku").fetchall()]
    urls = ["/", "/tienda", "/cotizar", "/nosotros", "/ayuda", "/politicas", "/empleo", "/blog"] + [f"/producto/{s}" for s in skus]
    cuerpo = "".join(f"<url><loc>{base}{u}</loc></url>" for u in urls)
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + cuerpo + "</urlset>",
                    media_type="application/xml")


@app.get("/pagar/resultado", include_in_schema=False)
def pagina_resultado():
    return FileResponse(os.path.join(WEB, "pagar.html"))


@app.get("/{pagina}", include_in_schema=False)
def pagina(pagina: str, request: Request):
    if pagina in PAGINAS:
        return html_seo(request, PAGINAS[pagina])
    ruta = os.path.join(WEB, pagina)
    if os.path.isfile(ruta) and os.path.realpath(ruta).startswith(os.path.realpath(WEB)):
        return FileResponse(ruta)
    return html_seo(request, "404.html", status=404)


os.makedirs(gestion.FOTOS_DIR, exist_ok=True)
app.mount("/fotos", StaticFiles(directory=gestion.FOTOS_DIR), name="fotos")
app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
