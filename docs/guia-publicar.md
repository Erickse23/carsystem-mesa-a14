# Guía para publicar Carsystem Conecta (paso a paso)

Tiempo aproximado: 30–40 minutos. Necesitas: correo, este computador y la carpeta `carsystem-conecta`.

## Paso 0 · El asistente prepara el repositorio
Pídele: **"crea el repositorio git"**. Él crea el primer commit **sin claves** y verifica que no se suban `.env`, la base de datos ni los adjuntos.

## Paso 1 · Cuenta de GitHub (si no tienes)
1. Entra a **github.com** → **Sign up** y crea la cuenta.
2. Activa la verificación en dos pasos: foto de perfil → **Settings** → **Password and authentication** → **Two-factor authentication**. El PDF lo pide.

## Paso 2 · Subir el proyecto con GitHub Desktop (sin comandos)
1. Descarga **GitHub Desktop** en **desktop.github.com**, instálalo e inicia sesión con tu cuenta.
2. Menú **File → Add Local Repository…** → elige la carpeta `carsystem-conecta` → **Add repository**.
3. Arriba, botón **Publish repository**:
   - **Name:** `carsystem-mesa-XXX` (XXX = número de tu mesa).
   - Desmarca **Keep this code private** para que el jurado pueda verlo, o déjalo privado y luego invita al docente desde la página del repositorio → **Settings → Collaborators**.
   - **Publish repository**.
4. Comprueba en **github.com/TU-USUARIO/carsystem-mesa-XXX** que se ven las carpetas `app`, `web`, `docs`, `data` y que **no aparece** ningún archivo `.env` ni `.db`.

> **Importante para la nota:** cada integrante debe hacer sus propios commits (el jurado compara la tabla de aportes con los commits). Agrega a tus compañeros en **Settings → Collaborators** y que cada uno suba su parte desde GitHub Desktop: **Commit to main** y luego **Push origin**.

## Paso 3 · Crear las claves secretas (en tu computador, no en el chat)
Necesitas 4 claves nuevas, distintas a las de prueba local:
- `CLAVE_ASESOR` y `CLAVE_GERENCIA`: contraseñas del panel, mínimo 10 caracteres, con letras y números.
- `APP_SECRET` y `REPORTE_TOKEN`: textos largos al azar.

Puedes pedirle al asistente: **"genera las claves de Render en un archivo privado"** (las deja en un archivo que no se sube a GitHub), o crearlas con tu administrador de contraseñas. Guárdalas: las del panel van al formulario docente.

## Paso 4 · Publicar en Render
1. Entra a **render.com** → **Get Started** → **Sign up with GitHub** (autoriza el acceso al repositorio `carsystem-mesa-XXX`).
2. Activa la verificación en dos pasos en Render: **Account Settings → Security**.
3. Botón **New +** → **Blueprint**.
4. Elige el repositorio `carsystem-mesa-XXX` → **Connect**. Render lee el archivo `render.yaml` y muestra el servicio `carsystem-conecta` (plan **Free**).
5. Te pide llenar los valores secretos:

   | Variable | Qué poner |
   |---|---|
   | `CLAVE_ASESOR` | la clave del asesor (Paso 3) |
   | `CLAVE_GERENCIA` | la clave de gerencia (Paso 3) |
   | `APP_SECRET` | el texto largo al azar (Paso 3) |
   | `REPORTE_TOKEN` | el otro texto largo (Paso 3) |
   | `BASE_URL` | déjalo vacío por ahora |
   | `GEMINI_API_KEY`, `MAKE_WEBHOOK_URL`, `WOMPI_*` | vacíos por ahora (el sistema funciona sin ellos: IA por reglas, avisos simulados y pago simulado) |

6. **Apply**. Espera 3–6 minutos hasta que diga **Live** (en verde).
7. Copia la dirección que aparece arriba, por ejemplo `https://carsystem-conecta.onrender.com`.
8. Ve a **Environment**, edita `BASE_URL` con esa dirección (sin `/` al final) → **Save Changes**. Render vuelve a desplegar solo, en 2–3 minutos.

## Paso 5 · Probar (lo hace el asistente)
Pásale la dirección pública al asistente. Él prueba compra, cotización con y sin existencias, el panel con asesor y gerencia, la cartera RFM solo para gerencia y el seguimiento a los 2 minutos.

## Paso 6 · Completar los entregables
- `integrantes.txt`: el asistente lo llena con la mesa, los integrantes y las direcciones (MVP, `/api/docs` y repositorio). Necesita los nombres de todos.
- `docs/despliegue.md`: el asistente pone la dirección pública.
- **Formulario docente:** usuario `asesor` + `CLAVE_ASESOR` y usuario `gerencia` + `CLAVE_GERENCIA`. **Nunca** en el repositorio.

## Paso 7 · Después del 12 de diciembre
En Render: el servicio → **Settings → Suspend Web Service**. Cambia o borra las claves (Gemini, Make y Wompi si las usaste).

## Bueno saber
- El plan gratis se duerme tras 15 minutos sin uso: la primera visita tarda unos 30–60 segundos. Es normal.
- Al reiniciarse, la base vuelve a crearse desde los CSV y se pierden las pruebas. Los usuarios se recrean con las mismas claves porque están en Render.
