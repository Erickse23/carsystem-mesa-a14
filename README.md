# Carsystem Conecta · MVP

Tienda en línea y plataforma de cotización para Carsystem: **precio en segundos cuando hay existencias**, **asesor apoyado por IA** cuando no, pago con **Wompi (modo pruebas)**, domicilio o recogida, y panel de administración. Línea base del expediente: mediana de **4 horas** de respuesta y **45,8 %** de cierre.

> Bootcamp 2 Carsystem 360 · Nivel alto · Estud-IA (Alcaldía de Medellín · Sapiencia · Esumer). Caso con fines educativos.

## Versión publicada

- Página: https://carsystem-conecta.onrender.com · Panel: `/panel` · API: `/api/docs`
- Presentación de marketing: https://carsystem-a14.netlify.app
- Usuarios de prueba (asesor y gerencia): en el formulario docente, no en este repositorio.

**Antes de probar en Render (plan gratis):**
- Si la página lleva **15 minutos sin visitas**, Render la apaga. La siguiente visita la enciende y tarda unos 30 a 60 segundos.
- Al encenderse, la base vuelve a los **datos del expediente**: se borran las cotizaciones, pedidos y pagos de prueba hechos antes. Los productos y los usuarios de prueba siempre están, con las mismas claves.
- Para ver una prueba completa (cotización → recordatorio a los 2 minutos → pago → tablero), hágala de seguido, sin dejar la página quieta 15 minutos. La versión local no tiene este límite.

## Arranque con un solo comando

Requisito: **Python 3.9 o superior** ([python.org](https://www.python.org/downloads/)).

| Sistema | Comando |
|---|---|
| Windows | doble clic en `iniciar.bat` (o `iniciar.bat` en la consola) |
| Mac / Linux | `./iniciar.sh` |

El script instala las dependencias, crea `carsystem.db`, **carga los CSV del expediente** (`data/`: las 9 tablas del caso más 2 de configuración: compatibilidad y reglas) y levanta la API con la web en **http://localhost:8000**.

La primera vez, la consola muestra los **usuarios de prueba** (asesor y gerencia) con una contraseña generada al azar, **una sola vez**. Si prefieres fijarlas, escríbelas en `.env` (`CLAVE_ASESOR`, `CLAVE_GERENCIA`) **antes** del primer arranque.

## Cómo probar el flujo de cotización (las seis etapas que pide la guía)

1. **Catálogo** · `http://localhost:8000/tienda` → "Compra por vehículo" (marca → línea → año), logos de fabricantes o filtros (categoría, marca, precio, solo en bodega). Las 12 referencias con precio y existencias reales (conteo físico INV-01).
2. **Solicitud** · `http://localhost:8000/cotizar` (o "Prefiero que me coticen" en un producto): repuesto, vehículo, nombre, tipo de cliente, celular y autorización Ley 1581. Foto opcional.
   - Código de campaña: `http://localhost:8000/?c=WA-CMP03`
3. **Respuesta automática** · con existencias: precio, regla, vigencia y hora registrada en segundos; aviso a Make (correo). Botón para pagar la cotización.
4. **Bandeja del asesor** · pide más unidades de las que hay (ej. 9 alternadores EL-402). Entra a `http://localhost:8000/panel` → **Cotizaciones**: urgencia y borrador (Gemini si hay clave; reglas si no). El asesor revisa y envía; el sistema agrega el precio oficial. Puede mandar un **enlace de pago**.
5. **Cierre con motivo** · pago en línea o "Venta confirmada en tienda" descuentan existencias; "Perdida" exige motivo.
6. **Tablero** · panel → **Indicadores**: los 9 indicadores frente a línea base y meta. Power BI lee el mismo cálculo (`docs/powerbi.md`).

## Cómo probar la tienda

- **Comprar:** producto → "Comprar ahora" (o carrito → "Pagar") → **1 Datos** (domicilio o recoger) → **2 Pago** → **3 Listo**.
- **Pago:** sin llaves de Wompi aparece "Simular pago aprobado / rechazado". Con llaves de **prueba** (`pub_test_…`) se abre la página de Wompi (PSE, Nequi, tarjeta) en modo pruebas, sin cobros reales.
- **Seguimiento sin cuenta:** `/seguimiento` con el número de pedido y los últimos 4 dígitos del celular, o con el enlace de la confirmación.
- **Recordatorio de compra:** si la persona dejó sus datos, autorizó y no pagó, a los `RECORDATORIO_CARRITO_MINUTOS` sale el aviso a Make (máximo 2).
- **Panel:** **Inicio** (lo pendiente), **Pedidos** (alistar → despachar/listo para recoger → entregado, aviso por WhatsApp en un clic, imprimir guía), **Productos** (crear, editar, fotos por arrastre; solo gerencia), **Clientes**, **Indicadores** y **Configuración** (domicilio, horarios de corte, oferta, avisos, cartera RFM, auditoría).

Seguimiento de cotizaciones: con `SEGUIMIENTO_MINUTOS=2`, a los 2 minutos sale el recordatorio A o B (si el cliente lo autorizó). Máximo 2. Baja desde "Consulta tu pedido".

## Estructura

```
app/            API (FastAPI): main.py rutas y cotización · tienda.py pago Wompi y pedidos · gestion.py panel
                db.py base SQLite · reglas.py precios · seguridad.py login/roles · integraciones.py Gemini y Make
                respaldo.py · usuarios.py · servidor.py arranque
data/           CSV del expediente (se cargan solos) + compatibilidad.csv y reglas.csv · fotos/ (fotos que se suben desde el panel; no van al repositorio)
web/            index · tienda · producto · cotizar · pagar · seguimiento · nosotros · politicas · ayuda · ficha · panel
web/assets/     marca.css (sistema visual) y comun.js (encabezado, carrito, buscador, pie)
docs/           despliegue, seguridad, Power BI, negocio, nota de IA, diseño (wireframes)
tests/          pruebas de precio, IA y pagos
```

## Comandos útiles

```bash
.venv/bin/python -m unittest discover -s tests -v     # pruebas (Windows: .venv\Scripts\python ...)
.venv/bin/python app/respaldo.py crear                # respaldo de la base
.venv/bin/python app/respaldo.py restaurar <archivo>  # restauración (detén la API antes)
.venv/bin/python app/usuarios.py clave asesor          # cambiar contraseña
```

Documentación de la API: `http://localhost:8000/api/docs`.

## Uso de IA en el desarrollo

El código se construyó con apoyo de IA (Claude) y fue revisado y probado por el equipo. Detalle y ejemplos corregidos en `docs/nota-ia.md`.
