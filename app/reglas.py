"""Reglas comerciales. Viven en la API: el navegador nunca calcula precios."""
from datetime import date, datetime, timedelta

from .db import regla

URGENTES = ("hoy", "urgente", "ya ", "varado", "inmediato", "lo antes posible", "carro parado", "esta tarde", "mañana temprano")


def precio_minimo(costo, margen_minimo):
    """Precio más bajo permitido para respetar el margen mínimo sobre el precio de venta."""
    if not costo:
        return 0
    return int(-(-costo // (1 - margen_minimo)))  # techo


def cotizar(con, producto, cantidad, segmento, hoy=None):
    """Calcula precio, descuento y vigencia. Nunca baja del margen mínimo."""
    hoy = hoy or date.today()
    margen = regla(con, "margen_minimo", float, 0.20)
    lista = int(producto["precio_cop"])
    opciones = [(0.0, "Precio de lista")]
    if segmento == "Taller":
        opciones.append((regla(con, "descuento_taller", float, 0.0), "Descuento para talleres"))
    desde = regla(con, "oferta_desde", str, "")
    hasta = regla(con, "oferta_hasta", str, "")
    segs = [s.strip() for s in regla(con, "oferta_segmentos", str, "").split("|") if s.strip()]
    if desde and hasta and desde <= hoy.isoformat() <= hasta and (not segs or segmento in segs):
        opciones.append((regla(con, "oferta_descuento", float, 0.0), regla(con, "oferta_nombre", str, "Oferta")))
    descuento, nombre = max(opciones, key=lambda o: o[0])
    unitario = int(lista * (1 - descuento) / 100 + 0.5) * 100  # redondeo comercial a centenas
    piso = precio_minimo(producto["costo_promedio_cop"], margen)
    if unitario < piso:
        # La regla se recorta para no vender por debajo del margen mínimo
        unitario = max(piso, min(lista, unitario))
        descuento = round(1 - unitario / lista, 4)
        nombre += " (ajustado al margen mínimo)"
    if unitario > lista:
        unitario, descuento, nombre = lista, 0.0, "Precio de lista"
    vig_h = regla(con, "vigencia_horas", int, 48)
    vigencia = (datetime.now() + timedelta(hours=vig_h)).replace(microsecond=0)
    return {
        "precio_lista": lista,
        "precio_unitario": unitario,
        "descuento_pct": round(descuento, 4),
        "total": unitario * cantidad,
        "regla": nombre,
        "vigencia_hasta": vigencia.isoformat(sep=" "),
        "margen": round((unitario - (producto["costo_promedio_cop"] or 0)) / unitario, 4),
    }


def urgencia_por_reglas(segmento, mensaje, condicion_pago=None):
    """Respaldo si Gemini no está disponible: clasificación simple y explicable."""
    m = f" {(mensaje or '').lower()} "
    if any(p in m for p in URGENTES):
        return "alta", "El cliente indica que lo necesita pronto"
    if segmento == "Taller":
        return "alta" if (condicion_pago or "").startswith("Crédito") else "media", "Cliente taller: suele tener un vehículo esperando"
    return "media", "Particular sin indicación de urgencia"


def borrador_por_reglas(nombre, producto, cantidad):
    dias = producto["tiempo_reposicion_dias"] or "unos"
    return (f"Hola {nombre.split()[0]}, gracias por escribir a Carsystem. "
            f"En este momento no tenemos {producto['producto'].lower()} ({producto['sku']}) en bodega para {cantidad} unidad(es). "
            f"Podemos conseguirlo con nuestro proveedor en aproximadamente {dias} días hábiles. "
            "¿Quieres que lo separemos para ti y te avisemos apenas llegue?")


def bajo_reorden(producto):
    return producto["stock"] <= (producto["stock_minimo"] or 0)
