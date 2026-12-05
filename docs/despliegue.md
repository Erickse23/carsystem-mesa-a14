# Despliegue

## Dónde quedó
- **Local (siempre disponible):** un solo comando, `iniciar.bat` o `./iniciar.sh` (ver README).
- **Nube:** Render, plan gratis → `https://carsystem-conecta.onrender.com` (HTTPS).

## Por qué Render
- Corre FastAPI tal cual, con HTTPS incluido y sin tarjeta para el plan gratis.
- El hosting compartido (PHP) no puede mantener una API de Python encendida, y Supabase iría contra la regla "la API es la única puerta a la base".

**Limitaciones del plan gratis (conocidas y aceptadas):**
- Se duerme tras 15 min sin uso: el primer ingreso tarda unos 30–60 s.
- El disco no es persistente: al reiniciarse, la base se vuelve a crear desde los CSV y se pierden las cotizaciones de prueba. La versión local no tiene este límite.
- Por eso `CLAVE_ASESOR`, `CLAVE_GERENCIA` y `APP_SECRET` **siempre** se definen en Render: así, tras cada reinicio, los usuarios de prueba vuelven a crearse con las mismas claves (las del formulario docente) y los enlaces de pago siguen siendo válidos.
- Con `OCULTAR_MUESTRAS=1` (ya en `render.yaml`) las páginas de trabajo `/muestras` y `/_v1` responden 404 en la versión publicada.

## Cómo se publicó (paso a paso)
1. Repositorio en GitHub: `carsystem-mesa-a14`.
2. En Render: **New → Web Service** → conectar el repositorio.
   - Build command: `pip install -r requirements.txt`
   - Start command: `python app/servidor.py`
   - Plan: Free
3. En **Environment** del servicio (valores secretos, nunca en el repositorio):
   - `HOST=0.0.0.0`, `COOKIE_SECURE=1`, `SEGUIMIENTO_MINUTOS=2`
   - `CLAVE_ASESOR`, `CLAVE_GERENCIA` (mínimo 10 caracteres)
   - `GEMINI_API_KEY`, `MAKE_WEBHOOK_URL`, `REPORTE_TOKEN`, `APP_SECRET`
   - `BASE_URL`, `CORREO_ASESOR`, `CORREO_GERENCIA`, `GEMINI_MODEL`, `TZ` (la lista completa está en `render.yaml`)
   - (Alternativa: **New → Blueprint** y Render lee `render.yaml`.)
4. Render asigna la URL `https://carsystem-conecta.onrender.com`.

## Conectar Wompi (modo pruebas)
1. Crear cuenta en Wompi y entrar a **Desarrolladores** con el ambiente de **pruebas** (sandbox).
2. Copiar la **llave pública** (`pub_test_…`), el **secreto de integridad** y el **secreto de eventos**.
3. Pegarlos en Render (`WOMPI_PUBLIC_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`) y poner `BASE_URL` con la URL pública.
4. En Wompi → URL de eventos: `https://carsystem-conecta.onrender.com/api/wompi/eventos`.
5. Probar con los datos de prueba que Wompi publica en su documentación (tarjeta aprobada y rechazada, PSE y Nequi de prueba).

## Cómo se entra
- Sitio público: `https://carsystem-conecta.onrender.com/`
- Panel: `https://carsystem-conecta.onrender.com/panel`. Los usuarios de prueba van **en el formulario docente**, nunca en el repositorio.
- API: `https://carsystem-conecta.onrender.com/api/docs`

## Controles activados en la nube
HTTPS, cookie segura, claves en variables de entorno de Render, cabeceras de seguridad, límite diario de IA (`IA_MAX_LLAMADAS_DIA`) y verificación en dos pasos en GitHub, Render, Google y Make (`docs/evidencias/2fa-*.png`). Ver `seguridad.md`.

## Después de la calificación
Suspender el servicio en Render y revocar las claves de Gemini y Make.
