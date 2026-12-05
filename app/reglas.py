"""Reglas comerciales. Viven en la API: el navegador nunca calcula precios."""
import re
from datetime import date, datetime, timedelta

from .db import regla

SIN_PRISA = r"(?<!\w)(sin (afán|prisa|apuro|urgencia)|no (es|hay) (urgente|afán|prisa|apuro)|nada urgente|solo (estoy )?cotizando|para comparar|mes que viene|próximo mes)(?!\w)"
URGENTES = ("hoy", "urgente", "varado", "inmediato", "lo antes posible", "carro parado", "esta tarde", "mañana", "afán",
            # «ya» y «rápido» solo cuando piden prisa: «lo necesito ya», «ya mismo», «rápido por favor»;
            # no en «ya lo resolví» ni en «la batería se descarga muy rápido» (PQR-07 y PQR-09 de las pruebas)
            "ya mismo", "necesito ya", "necesita ya", "lo quiero ya", "para ya", "ya!", "rápido por favor", "necesito rápido",
            "lo necesito rápido", "lo más rápido")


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
    m = (mensaje or "").lower()
    # palabras completas: "ya!" o "mañana." cuentan, pero "yate" no; "sin afán" o "no es urgente" no cuentan
    for p in URGENTES:
        for x in re.finditer(rf"(?<!\w){re.escape(p)}(?!\w)", m):
            antes = m[:x.start()]
            if p == "mañana" and re.search(r"(?<!\w)(la|esta|en la|por la|de la)\s+$", antes):
                continue  # «la ruta de la mañana» es una hora del día, no «para mañana»
            if not re.search(r"(?<!\w)(sin|nada|no(\s+(es|hay|tan|muy))?)\s+$", antes):
                return "alta", "El cliente indica que lo necesita pronto"
    if re.search(SIN_PRISA, m):
        return "baja", "El cliente indica que no tiene prisa"
    if segmento == "Taller":
        return "alta" if (condicion_pago or "").startswith("Crédito") else "media", "Cliente taller: suele tener un vehículo esperando"
    return "media", "Particular sin indicación de urgencia"


_TRATO = {"el", "la", "los", "las", "don", "doña", "sr", "sr.", "sra", "sra.", "señor", "señora", "taller", "almacén", "el taller"}


def saludo(nombre):
    """Primer nombre para saludar; si empieza por artículo o 'Taller', se usa completo ('Hola Taller Zeta')."""
    partes = (nombre or "").split()
    if not partes:
        return "Hola"
    return f"Hola {nombre.strip() if partes[0].lower() in _TRATO else partes[0]}"


def borrador_por_reglas(nombre, producto, cantidad):
    dias = producto["tiempo_reposicion_dias"] or "unos"
    nom = producto["producto"].lower()
    hay = max(0, int(producto["stock"] or 0))
    if 0 < hay < cantidad:
        return (f"{saludo(nombre)}, gracias por escribir a Carsystem. De {nom} ({producto['sku']}) tenemos {hay} en bodega "
                f"y te las podemos separar ya; las otras {cantidad - hay} llegan con nuestro proveedor en aproximadamente {dias} días hábiles. "
                f"¿Te separo las {hay} disponibles mientras llegan las demás?")
    return (f"{saludo(nombre)}, gracias por escribir a Carsystem. "
            f"En este momento no tenemos {nom} ({producto['sku']}) en bodega. "
            f"Podemos conseguir las {cantidad} unidad(es) con nuestro proveedor en aproximadamente {dias} días hábiles. "
            "¿Quieres que te las separemos y te avisemos apenas lleguen?")


def bajo_reorden(producto):
    return producto["stock"] <= (producto["stock_minimo"] or 0)
