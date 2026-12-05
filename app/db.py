"""Base de datos SQLite de Carsystem Conecta.

- Un solo archivo (carsystem.db). Solo la API lo abre.
- Todas las consultas son parametrizadas (control 3).
- En el primer arranque se crean las tablas y se cargan los CSV del expediente.
"""
import csv
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE, "carsystem.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS productos (
  sku TEXT PRIMARY KEY, producto TEXT NOT NULL, categoria TEXT NOT NULL,
  precio_cop INTEGER NOT NULL CHECK (precio_cop > 0), marca TEXT, referencia_fabricante TEXT,
  compatibilidad TEXT, especificacion TEXT, garantia_meses INTEGER, proveedor TEXT,
  ubicacion TEXT, stock INTEGER NOT NULL CHECK (stock >= 0), stock_registrado_hoja INTEGER,
  stock_minimo INTEGER, tiempo_reposicion_dias INTEGER, costo_promedio_cop INTEGER,
  unidades_vendidas_jul_sep INTEGER
);
CREATE TABLE IF NOT EXISTS compatibilidad (
  id INTEGER PRIMARY KEY AUTOINCREMENT, sku TEXT NOT NULL REFERENCES productos(sku),
  marca TEXT NOT NULL, linea TEXT NOT NULL, anio_desde INTEGER, anio_hasta INTEGER, nota TEXT
);
CREATE TABLE IF NOT EXISTS clientes (
  cliente_id TEXT PRIMARY KEY, nombre TEXT NOT NULL, segmento TEXT NOT NULL CHECK (segmento IN ('Taller','Particular')),
  canal_preferido TEXT, ciudad TEXT, zona TEXT, fecha_registro TEXT, contacto TEXT, telefono TEXT,
  correo TEXT, vehiculo_o_especialidad TEXT, condicion_pago TEXT,
  autoriza_datos TEXT NOT NULL DEFAULT 'No registrado', autoriza_datos_fecha TEXT,
  autoriza_seguimiento INTEGER NOT NULL DEFAULT 0, origen TEXT
);
CREATE TABLE IF NOT EXISTS cotizaciones (
  cotizacion_id TEXT PRIMARY KEY, fecha TEXT NOT NULL, cliente_id TEXT REFERENCES clientes(cliente_id),
  sku TEXT NOT NULL REFERENCES productos(sku), cantidad INTEGER NOT NULL CHECK (cantidad > 0),
  canal TEXT, campana_id TEXT, horas_respuesta REAL, estado TEXT NOT NULL, motivo_perdida TEXT,
  origen_registro TEXT NOT NULL DEFAULT 'historico', grupo TEXT,
  vehiculo TEXT, mensaje_cliente TEXT, precio_unitario INTEGER, descuento_pct REAL, total INTEGER,
  regla_aplicada TEXT, vigencia_hasta TEXT, respondida_en TEXT, tipo_respuesta TEXT,
  urgencia TEXT, urgencia_motivo TEXT, borrador_ia TEXT, ia_fuente TEXT, respuesta_enviada TEXT,
  asesor TEXT, version_recordatorio TEXT, recordatorios_enviados INTEGER NOT NULL DEFAULT 0,
  ultimo_recordatorio TEXT, recuperada INTEGER NOT NULL DEFAULT 0, cerrada_en TEXT
);
CREATE TABLE IF NOT EXISTS ventas (
  venta_id TEXT PRIMARY KEY, cotizacion_id TEXT, fecha TEXT, cliente_id TEXT, sku TEXT,
  cantidad INTEGER, valor_cop INTEGER
);
CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT UNIQUE NOT NULL, nombre TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('asesor','gerencia')), hash TEXT NOT NULL, salt TEXT NOT NULL,
  activo INTEGER NOT NULL DEFAULT 1, intentos_fallidos INTEGER NOT NULL DEFAULT 0, bloqueado_hasta TEXT
);
CREATE TABLE IF NOT EXISTS sesiones (
  token_hash TEXT PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios(id), expira TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS auditoria (
  id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, usuario TEXT NOT NULL,
  accion TEXT NOT NULL, entidad TEXT, entidad_id TEXT, antes TEXT, despues TEXT
);
CREATE TABLE IF NOT EXISTS notificaciones (
  id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, evento TEXT NOT NULL,
  cotizacion_id TEXT, destino TEXT, estado TEXT NOT NULL, detalle TEXT
);
CREATE TABLE IF NOT EXISTS reglas (clave TEXT PRIMARY KEY, valor TEXT NOT NULL, descripcion TEXT);
CREATE TABLE IF NOT EXISTS faq (id INTEGER PRIMARY KEY AUTOINCREMENT, pregunta TEXT NOT NULL, respuesta TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS campanas (
  campana_id TEXT PRIMARY KEY, nombre TEXT, canal TEXT, tipo TEXT, fecha_inicio TEXT, fecha_fin TEXT,
  objetivo_declarado TEXT, inversion_cop INTEGER, publicaciones INTEGER, alcance INTEGER,
  interacciones INTEGER, clics INTEGER, mensajes_recibidos_plataforma INTEGER,
  contactos_registrados INTEGER, cotizaciones_con_origen INTEGER, ventas_con_origen INTEGER,
  valor_ventas_con_origen_cop INTEGER, nota_medicion TEXT
);
CREATE TABLE IF NOT EXISTS interacciones (
  interaccion_id TEXT PRIMARY KEY, fecha TEXT, hora_entrada TEXT, canal TEXT, cliente_id TEXT,
  origen_contacto TEXT, campana_id TEXT, asesor_id TEXT, motivo TEXT, cotizacion_id TEXT,
  sku_consultado TEXT, minutos_primera_respuesta REAL, minutos_envio_precio REAL, resultado TEXT
);
CREATE TABLE IF NOT EXISTS pqr (
  pqr_id TEXT PRIMARY KEY, fecha TEXT, cliente_id TEXT, venta_id TEXT, cotizacion_id TEXT, sku TEXT,
  tipo TEXT, canal TEXT, descripcion TEXT, estado TEXT, dias_resolucion REAL, responsable TEXT
);
CREATE TABLE IF NOT EXISTS publicaciones (
  post_id TEXT PRIMARY KEY, fecha TEXT, red TEXT, formato TEXT, tema TEXT, texto TEXT, campana_id TEXT,
  pagada TEXT, alcance INTEGER, me_gusta INTEGER, comentarios INTEGER, compartidos INTEGER,
  guardados INTEGER, interacciones INTEGER, clics_enlace INTEGER, mensajes_directos INTEGER
);
CREATE INDEX IF NOT EXISTS ix_cot_estado ON cotizaciones(estado);
CREATE INDEX IF NOT EXISTS ix_compat ON compatibilidad(marca, linea);
"""


def ahora():
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


@contextmanager
def conectar():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def _leer(nombre):
    ruta = os.path.join(DATA, nombre)
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _num(v, tipo=int):
    if v is None or str(v).strip() == "":
        return None
    return tipo(float(v)) if tipo is int else tipo(v)


def _insertar(con, tabla, filas, columnas, convert=None):
    q = f"INSERT OR IGNORE INTO {tabla} ({','.join(columnas)}) VALUES ({','.join('?' * len(columnas))})"
    for f in filas:
        valores = [f.get(c, "") for c in columnas]
        if convert:
            valores = convert(dict(zip(columnas, valores)))
        con.execute(q, [None if v == "" else v for v in valores])


def inicializar():
    """Crea el esquema y, si la base está vacía, carga los CSV del expediente."""
    nueva = not os.path.exists(DB_PATH)
    with conectar() as con:
        con.executescript(SCHEMA)
        vacia = not con.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
        if vacia:
            _cargar_csv(con)
        migrar(con)
    return nueva


def _cargar_csv(con):
    if True:
        inv = {r["sku"]: r for r in _leer("inventario.csv")}
        for p in _leer("productos.csv"):
            i = inv.get(p["sku"], {})
            con.execute(
                """INSERT INTO productos VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (p["sku"], p["producto"], p["categoria"], _num(p["precio_cop"]), p["marca"],
                 p["referencia_fabricante"], p["compatibilidad"], p["especificacion"],
                 _num(p["garantia_meses"]), p["proveedor"], i.get("ubicacion"),
                 # Existencias = conteo físico (la hoja registrada no coincide: INV-01)
                 _num(i.get("stock_fisico")) or 0, _num(i.get("stock_registrado")),
                 _num(i.get("stock_minimo")), _num(i.get("tiempo_reposicion_dias")),
                 _num(i.get("costo_promedio_cop")), _num(i.get("unidades_vendidas_jul_sep"))))
        for c in _leer("compatibilidad.csv"):
            con.execute("INSERT INTO compatibilidad (sku, marca, linea, anio_desde, anio_hasta, nota) VALUES (?,?,?,?,?,?)",
                        (c["sku"], c["marca"], c["linea"], _num(c["anio_desde"]), _num(c["anio_hasta"]), c["nota"] or None))
        for c in _leer("clientes.csv"):
            con.execute(
                """INSERT INTO clientes (cliente_id, nombre, segmento, canal_preferido, ciudad, zona, fecha_registro,
                   contacto, telefono, vehiculo_o_especialidad, condicion_pago, autoriza_datos, origen)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (c["cliente_id"], c["nombre"], c["segmento"], c["canal_preferido"], c["ciudad"], c["zona"],
                 c["fecha_registro"], c["contacto"], c["telefono"], c["vehiculo_o_especialidad"],
                 c["condicion_pago"], c["autoriza_tratamiento_datos"] or "No registrado", "Expediente"))
        for q in _leer("cotizaciones.csv"):
            con.execute(
                """INSERT INTO cotizaciones (cotizacion_id, fecha, cliente_id, sku, cantidad, canal, horas_respuesta,
                   estado, motivo_perdida, origen_registro, tipo_respuesta) VALUES (?,?,?,?,?,?,?,?,?,'historico','manual')""",
                (q["cotizacion_id"], q["fecha"], q["cliente_id"] or None, q["sku"], _num(q["cantidad"]),
                 q["canal"] or None, _num(q["horas_respuesta"], float), q["estado"], q["motivo_perdida"] or None))
        _insertar(con, "ventas", _leer("ventas.csv"), ["venta_id", "cotizacion_id", "fecha", "cliente_id", "sku", "cantidad", "valor_cop"])
        _insertar(con, "campanas", _leer("campanas.csv"), [
            "campana_id", "nombre", "canal", "tipo", "fecha_inicio", "fecha_fin", "objetivo_declarado", "inversion_cop",
            "publicaciones", "alcance", "interacciones", "clics", "mensajes_recibidos_plataforma", "contactos_registrados",
            "cotizaciones_con_origen", "ventas_con_origen", "valor_ventas_con_origen_cop", "nota_medicion"])
        _insertar(con, "interacciones", _leer("interacciones.csv"), [
            "interaccion_id", "fecha", "hora_entrada", "canal", "cliente_id", "origen_contacto", "campana_id", "asesor_id",
            "motivo", "cotizacion_id", "sku_consultado", "minutos_primera_respuesta", "minutos_envio_precio", "resultado"])
        _insertar(con, "pqr", _leer("pqr.csv"), [
            "pqr_id", "fecha", "cliente_id", "venta_id", "cotizacion_id", "sku", "tipo", "canal", "descripcion", "estado",
            "dias_resolucion", "responsable"])
        _insertar(con, "publicaciones", _leer("publicaciones.csv"), [
            "post_id", "fecha", "red", "formato", "tema", "texto", "campana_id", "pagada", "alcance", "me_gusta",
            "comentarios", "compartidos", "guardados", "interacciones", "clics_enlace", "mensajes_directos"])
        for r in _leer("reglas.csv"):
            con.execute("INSERT OR REPLACE INTO reglas VALUES (?,?,?)", (r["clave"], r["valor"], r["descripcion"]))
        for r in _leer(os.path.join("..", "docs", "negocio", "faq.csv")):
            if r.get("pregunta") and r.get("respuesta"):
                con.execute("INSERT INTO faq (pregunta, respuesta) VALUES (?,?)", (r["pregunta"], r["respuesta"]))
        con.execute("INSERT INTO auditoria (fecha, usuario, accion, entidad, despues) VALUES (?,?,?,?,?)",
                    (ahora(), "sistema", "carga_inicial", "base", "CSV del expediente cargados"))


# ---------- v2: tienda (pedidos, fotos, entregas) ----------
SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS pedidos (
  pedido_id TEXT PRIMARY KEY, fecha TEXT NOT NULL, cliente_id TEXT REFERENCES clientes(cliente_id),
  nombre TEXT, telefono TEXT, correo TEXT, tipo_cliente TEXT,
  entrega TEXT NOT NULL CHECK (entrega IN ('domicilio','recoger')), direccion TEXT, notas TEXT,
  subtotal INTEGER NOT NULL, ahorro INTEGER NOT NULL DEFAULT 0, envio INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL,
  estado TEXT NOT NULL, metodo_pago TEXT, referencia TEXT, wompi_tx TEXT, pagado_en TEXT, token TEXT NOT NULL,
  origen TEXT NOT NULL DEFAULT 'carrito', cotizacion_grupo TEXT, canal TEXT, campana_id TEXT,
  autoriza_recordatorio INTEGER NOT NULL DEFAULT 0, recordatorios INTEGER NOT NULL DEFAULT 0, ultimo_recordatorio TEXT,
  recuperado INTEGER NOT NULL DEFAULT 0, problema TEXT, actualizado TEXT
);
CREATE TABLE IF NOT EXISTS pedido_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT, pedido_id TEXT NOT NULL REFERENCES pedidos(pedido_id),
  sku TEXT NOT NULL REFERENCES productos(sku), cantidad INTEGER NOT NULL CHECK (cantidad > 0),
  precio_lista INTEGER NOT NULL, precio_unitario INTEGER NOT NULL, total INTEGER NOT NULL, regla TEXT
);
CREATE TABLE IF NOT EXISTS adjuntos (
  id INTEGER PRIMARY KEY AUTOINCREMENT, grupo TEXT NOT NULL, archivo TEXT NOT NULL, tipo TEXT, fecha TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ped_estado ON pedidos(estado);
"""

# fotos de Unsplash (licencia libre), elegidas para que correspondan a cada repuesto
FOTOS = {
    "FR-101": ["photo-1760317890314-e964ffd7e6a6", "photo-1764869427601-eb699ac80a0c"],
    "FR-102": ["photo-1733309730239-1d2b723eb807", "photo-1696494561430-de087dd0bd69"],
    "MO-201": ["photo-1795575634416-24372ac6d40f", "photo-1795575634736-2e9e638102d7"],
    "MO-202": ["photo-1486262715619-67b85e0b08d3", "photo-1584741621183-bb35de119593"],
    "SU-301": ["photo-1760836395716-7dd00b71311a", "photo-1760317890283-540a468b86f6"],
    "SU-302": ["photo-1764869427626-f15802570098", "photo-1764869427688-3e97480f4b82"],
    "EL-401": ["photo-1592318348310-f31b61a931c8", "photo-1597766325363-f5576d851d6a"],
    "EL-402": ["photo-1654166827605-974dd2e9bb1e", "photo-1663642775693-6628f65358be"],
    "RE-501": ["photo-1760804462190-82832c8eb582", "photo-1676840642827-4941f48ccddd"],
    "RE-502": ["photo-1795575634160-1306791fc891", "photo-1716237920356-42aa302acdd0"],
    "FI-601": ["photo-1779174682243-2fb7a6617316", "photo-1522598140461-ec9911e01c53"],
    "FI-602": ["photo-1527383418406-f85a3b146499", "photo-1552656967-7a0991a13906"],
}
REGLAS_V2 = [
    ("domicilio_valor", "8000", "Valor del domicilio en Medellín y Bello"),
    ("domicilio_zona", "Medellín y Bello", "Zona de cobertura del domicilio"),
    ("recogida_direccion", "Guayabal, Medellín", "Dónde se recoge el pedido"),
    ("recogida_tiempo", "1 hora", "Tiempo para tener listo un pedido de recogida"),
    ("corte_manana", "10:00", "Hora de corte de la ruta de la mañana"),
    ("corte_tarde", "15:00", "Hora de corte de la ruta de la tarde"),
    ("recordatorio_carrito_minutos", "60", "Minutos sin pagar antes del primer recordatorio de compra (el segundo sale a las 24 h)"),
    ("meta_recuperadas", "5", "Meta de cotizaciones recuperadas tras recordatorio (E-Commerce: ~10 % de las 52 perdidas del trimestre base)"),
    ("meta_venta_cruzada", "15", "Meta de solicitudes con más de un repuesto, % (E-Commerce; línea base 0 %)"),
    ("meta_conversion_taller", "65", "Meta de conversión del segmento taller, % (E-Commerce: de 48,1 % a 65 %; con particular 55 % da el 60 % de cierre)"),
    ("meta_conversion_particular", "55", "Meta de conversión del segmento particular, % (E-Commerce: de 42,9 % a 55 %)"),
    ("roas_minimo", "4", "ROAS meta por campaña (plan de Marketing: 4x en conversión y remarketing); por debajo, la API avisa a gerencia por Make"),
    ("meta_cierre", "60", "Meta de tasa de cierre, % (plan de Marketing y COT-01: de 45,8 % a 60 %)"),
]


def migrar(con):
    """Agrega lo de la v2 sin borrar nada: tablas nuevas, columnas nuevas y valores por defecto."""
    import json
    con.executescript(SCHEMA_V2)
    cols = {r[1] for r in con.execute("PRAGMA table_info(productos)").fetchall()}
    for col, tipo in (("descripcion", "TEXT"), ("fotos", "TEXT"), ("video_url", "TEXT"), ("activo", "INTEGER NOT NULL DEFAULT 1"), ("nuevo", "INTEGER NOT NULL DEFAULT 0")):
        if col not in cols:
            con.execute(f"ALTER TABLE productos ADD COLUMN {col} {tipo}")
            if col == "nuevo":  # EJEMPLO para la demo: se cambia desde el panel
                con.execute("UPDATE productos SET nuevo = 1 WHERE sku IN (SELECT sku FROM productos ORDER BY sku DESC LIMIT 2)")
    for p in con.execute("SELECT * FROM productos WHERE descripcion IS NULL OR fotos IS NULL").fetchall():
        desc = p["descripcion"] or (
            f"{p['producto']} {p['marca']}, referencia del fabricante {p['referencia_fabricante']}. "
            f"{p['especificacion']}. Garantía de {p['garantia_meses']} meses gestionada por Carsystem con el proveedor.")
        fotos = p["fotos"] or json.dumps([f"https://images.unsplash.com/{i}?auto=format&fit=crop&w=1200&q=72" for i in FOTOS.get(p["sku"], [])])
        con.execute("UPDATE productos SET descripcion = ?, fotos = ? WHERE sku = ?", (desc, fotos, p["sku"]))
    for clave, valor, desc in REGLAS_V2:
        con.execute("INSERT OR IGNORE INTO reglas VALUES (?,?,?)", (clave, valor, desc))
        con.execute("UPDATE reglas SET descripcion = ? WHERE clave = ?", (desc, clave))
    # metas que fijó el equipo: reemplazan el valor de ejemplo anterior, solo si nadie lo cambió desde el panel
    for clave, viejo in (("meta_conversion_taller", "55"), ("meta_conversion_particular", "40"), ("roas_minimo", "3")):
        nuevo = next(v for c, v, _ in REGLAS_V2 if c == clave)
        con.execute("UPDATE reglas SET valor = ? WHERE clave = ? AND valor = ?", (nuevo, clave, viejo))
    if not con.execute("SELECT 1 FROM faq LIMIT 1").fetchone():  # base de conocimiento (frente de Contenidos)
        for r in _leer(os.path.join("..", "docs", "negocio", "faq.csv")):
            if r.get("pregunta") and r.get("respuesta"):
                con.execute("INSERT INTO faq (pregunta, respuesta) VALUES (?,?)", (r["pregunta"], r["respuesta"]))


def regla(con, clave, tipo=str, defecto=None):
    fila = con.execute("SELECT valor FROM reglas WHERE clave = ?", (clave,)).fetchone()
    if not fila:
        return defecto
    return tipo(fila["valor"])


def auditar(con, usuario, accion, entidad=None, entidad_id=None, antes=None, despues=None):
    """Control 6: usuario y hora de cada cambio."""
    con.execute("INSERT INTO auditoria (fecha, usuario, accion, entidad, entidad_id, antes, despues) VALUES (?,?,?,?,?,?,?)",
                (ahora(), usuario, accion, entidad, entidad_id,
                 None if antes is None else str(antes), None if despues is None else str(despues)))
