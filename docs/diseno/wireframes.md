# Carsystem Conecta · Wireframes en texto (v2)

Reglas para todas las pantallas:
- **Encabezado fijo:** logo, buscador, "Cotizar", carrito con contador.
- **Botón de WhatsApp** visible en toda la tienda y en el pago.
- **Celular primero:** la acción principal queda en la zona del pulgar.

## Mapa
**Público:**
- Inicio
- Tienda
- Producto (con vista rápida desde la tienda en computador)
- Carrito (panel lateral)
- Pagar: 1 Datos · 2 Pago · 3 Listo
- Cotizar
- Seguimiento
- Nosotros y contacto
- Políticas
- Ayuda

**Panel:**
- Hoy
- Pedidos
- Cotizaciones
- Productos
- Clientes
- Indicadores
- Configuración (solo administrador)

---

## 1. Inicio
- **Objetivo:** que en una pantalla se entienda qué es Carsystem y se llegue al repuesto correcto.
- **Acción principal:** "Ver repuestos" en el buscador por vehículo.
- **Elementos, de arriba abajo:**
  - Franja Noche: titular "El repuesto exacto para tu carro, con precio en segundos", buscador por vehículo (marca → línea → año) y la línea de confianza en mono: `PRECIO EN SEGUNDOS · RUTAS 10:00 Y 15:00 · GARANTÍA HASTA 12 MESES`.
  - 6 categorías con foto y número de referencias.
  - Destacados: los 4 más vendidos del expediente.
  - Franja "¿No sabes la referencia? Mándanos la placa o una foto" con el botón "Pedir cotización".
  - Cómo funciona en 3 pasos.
  - Nosotros, con dirección y horario.
  - Pie de página.
- **Celular:** el buscador por vehículo ocupa la primera pantalla; las categorías van en carrusel horizontal y los destacados en 2 columnas.
- **Estados:**
  - Cargando: tarjetas grises con la forma final.
  - Error de conexión: "No pudimos cargar los repuestos. Revisa tu internet e intenta de nuevo." con el botón [Reintentar].

## 2. Tienda
- **Objetivo:** encontrar y comparar.
- **Acción principal:** "Agregar al carrito" o "Pedir cotización" en cada tarjeta.
- **Escritorio:**
  - Migas: Inicio › Tienda.
  - Columna izquierda de filtros: Vehículo, Categoría, Marca del repuesto, Precio (mín–máx), "Solo en bodega".
  - Arriba de la lista: resultados ("8 repuestos"), filtros activos como etiquetas con ×, "Ordenar por" (Más vendidos, Menor precio, Mayor precio, Disponibilidad) y "Limpiar filtros".
  - Cuadrícula de 3 columnas.
- **Celular:** barra fija con [Filtros (2)] [Ordenar]. Los filtros se abren en un panel desde abajo con el botón "Ver 8 repuestos".
- **Tarjeta de producto:**
  - foto, marca (mono), nombre y referencia (mono);
  - "Para: Mazda 3 2014–2019…";
  - precio, con la etiqueta de existencias: "En bodega", "Últimas 3" o "Bajo pedido";
  - botón principal;
  - en computador, al pasar el mouse: "Vista rápida".
- **Vista rápida (solo computador):** ventana con foto, nombre, precio, existencias, cantidad, "Comprar ahora", "Agregar al carrito" y "Ver ficha completa".
- **Estados:**
  - Sin resultados: "No hay repuestos con esos filtros." [Limpiar filtros] · "¿Lo necesitas igual? [Pedir cotización]".
  - Las opciones de filtro sin resultados se ven desactivadas.

## 3. Producto
- **Objetivo:** decidir y comprar en 1 clic.
- **Acción principal:** "Comprar ahora" (si está agotado: "Pedir cotización").
- **Escritorio, dos columnas:**
  - **Izquierda:** galería (foto grande y miniaturas; el video aparece solo si existe).
  - **Derecha:**
    - migas;
    - marca y referencia del fabricante (mono);
    - nombre (H1) y precio;
    - existencias con la hora de ruta: "● 9 en bodega · sale hoy en la ruta de las 3:00 p. m.";
    - selector de cantidad;
    - [Comprar ahora] [Agregar al carrito], y debajo el enlace "Prefiero que me coticen", que abre el formulario corto en la misma página;
    - caja de entrega: Domicilio $8.000 (EJEMPLO) · Recoger en tienda: gratis;
    - garantía en meses.
- **Debajo:** pestañas Descripción · Ficha técnica · Compatibilidad · Preguntas, y [Descargar ficha técnica (PDF)].
- **Después:** "También le sirve a tu vehículo" y "Otros de la categoría".
- **Celular:** barra fija abajo con el precio y [Comprar ahora]; el carrito queda como ícono en el encabezado.
- **Estados:**
  - Agotado: etiqueta "Bajo pedido · te respondemos en menos de 1 h" y el principal cambia a "Pedir cotización".
  - Más cantidad de la que hay: "Solo hay 9 en bodega. Para más, pide cotización."

## 4. Carrito (panel lateral)
- Productos con foto, cantidad (− +), quitar con "Deshacer" durante 5 s y subtotal.
- Debajo: [Pagar] y el enlace "Prefiero que me coticen estos repuestos".
- El carrito se guarda en el navegador.
- **Vacío:** "Tu carrito está vacío." [Ir a la tienda]

## 5. Pagar (3 pantallas)
Migas de proceso: **1 Datos · 2 Pago · 3 Listo**.
- **1 · Datos y entrega**
  - Tarjetas para elegir: **Domicilio** o **Recoger en tienda**.
  - Campos: nombre, celular (teclado numérico), correo (teclado de correo), dirección si es domicilio, tipo (taller o particular).
  - [Acepto la política de datos] (obligatorio) y [Recordarme si no termino] (opcional).
  - Botón [Continuar al pago].
  - Errores en vivo: "El celular debe tener 10 dígitos y empezar por 3."
- **2 · Pago**
  - Resumen con foto de cada producto, subtotal, envío y total (IVA incluido).
  - "Recibes tu pedido: hoy en la ruta de las 3:00 p. m."
  - Botón [Pagar $X con Wompi], con PSE, Nequi y tarjeta.
  - Nota: "Modo pruebas: no se hacen cobros reales".
- **3 · Listo**
  - "¡Pedido confirmado!" con el número del pedido.
  - [Ver estado de mi pedido] y [Recibir por WhatsApp]; "Te enviamos el detalle a tu correo".
  - Si Wompi rechaza: "Tu banco no aprobó el pago. No se te cobró nada." [Intentar de nuevo] [Pagar en la tienda].

## 6. Cotizar
- **Una pantalla** con 5 campos: repuesto (ya puesto si viene de un producto, o texto libre), vehículo, nombre, celular y autorización. Foto opcional (placa o pieza).
- Resultado inmediato:
  - **Con existencias:** precio, vigencia y [Pagar esta cotización].
  - **Sin existencias:** "Un asesor te responde en menos de 1 h (L–V 8–6, sáb 8–1)."

## 7. Seguimiento
- Se entra desde el link (sin iniciar sesión) o con el código y los últimos 4 dígitos del celular.
- Línea de estado: **Pagado › Alistado › En camino › Entregado** (o Recibida › Respondida, si es una cotización).
- [No quiero más recordatorios].

---

## Panel
- **Hoy:**
  - 4 números grandes con una línea de contexto: pedidos nuevos, cotizaciones por responder (con la más vieja: "hace 42 min"), ventas de hoy y de la semana, productos bajo mínimo.
  - Debajo, las listas de pendientes con su acción a 1 clic.
- **Pedidos:**
  - Lista filtrable por estado; la acción siguiente va en la misma fila: [Alistado] → [Despachar] → [Entregado].
  - [Avisar por WhatsApp] abre WhatsApp con el mensaje ya escrito.
  - [Imprimir guía].
- **Cotizaciones:** urgencia, borrador de la IA editable, [Enviar], [Convertir en pedido] y [Perdida + motivo].
- **Productos:**
  - Formulario de una pantalla con fotos por arrastre.
  - Precio y costo solo los edita el administrador, que recibe un aviso si baja del margen mínimo.
  - Para borrar hay que confirmar: "¿Archivar este producto? Ya no se verá en la tienda."
- **Clientes:** historial de cotizaciones, pedidos y autorización de datos.
- **Indicadores:** los 9 de la guía, con línea base y meta.
- **Configuración (administrador):** valor del domicilio, horarios de corte, Wompi (modo pruebas o real), oferta, usuarios, auditoría y cartera RFM.
