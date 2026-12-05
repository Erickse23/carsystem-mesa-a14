/* Carsystem · funciones compartidas del sitio público.
   Los datos salen de la API; el navegador nunca calcula el precio final ni guarda datos de pago. */
const CS = {
  whatsapp: '573057842964',   // WhatsApp del equipo durante la evaluación (Carsystem es un caso de estudio), con indicativo, sin +
  telefono: '+57 305 784 2964',
  correo: 'eninos23@gmail.com',   // correo del equipo durante la evaluación (Carsystem es un caso de estudio)
  redes: { instagram: '', youtube: '', facebook: '', tiktok: '' },  // [DATO REAL] pega aquí los enlaces. Mientras estén vacíos, el ícono se ve y dice "muy pronto"
  direccion: 'Guayabal, Medellín',
  horario: 'Lunes a viernes 8:00 a. m. – 6:00 p. m. · Sábado 8:00 a. m. – 1:00 p. m.'
};
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const money = n => '$' + Number(n || 0).toLocaleString('es-CO');
const LOGOS_VEH = { Chevrolet: 'chevrolet', Renault: 'renault', Mazda: 'mazda' };
const logoVeh = m => `https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/${LOGOS_VEH[m] || m.toLowerCase()}.svg`;
const waLink = (txt = 'Hola Carsystem, necesito ayuda con un repuesto') => `https://wa.me/${CS.whatsapp}?text=${encodeURIComponent(txt)}`;
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }
};
async function api(url, opts = {}) {
  const r = await fetch(url, { headers: opts.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }, ...opts });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = data.detail;
    const msg = Array.isArray(d) ? d.map(x => (x.msg || '').replace('Value error, ', '')).join(' · ') : d;
    throw new Error(msg || 'No pudimos completar la acción. Revisa tu conexión e intenta de nuevo.');
  }
  return data;
}
let toastT;
function toast(msg, link) {
  let t = $('#toast');
  if (!t) { t = document.createElement('div'); t.id = 'toast'; t.className = 'toast'; t.setAttribute('role', 'status'); t.setAttribute('aria-live', 'polite'); document.body.appendChild(t); }
  t.innerHTML = `<span>${esc(msg)}</span>${link ? `<a href="${link[1]}">${esc(link[0])}</a>` : ''}`;
  t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 3500);
}

/* ---------- logo (manual: disco a 12°, S, 7 perforaciones, estrella) ---------- */
const LOGO = (() => {
  const C = { noche: '#0D1A22', cian: '#5CDCEA', pet: '#0E7480', az: '#F0A830', azo: '#A8730F', bl: '#FFFFFF' };
  const K = Math.tan(12 * Math.PI / 180);
  const RING = 'M94.15 26.53 A50 50 0 1 0 94.15 73.47 L76.49 64.08 A30 30 0 1 1 76.49 35.92 Z';
  const SK = 'translate(50,50) skewX(-12) translate(-50,-50)';
  const HOLES = [40, 86.67, 133.33, 180, 226.67, 273.33, 320].map(a => { a *= Math.PI / 180; const x = 50 + 40 * Math.cos(a), y = 50 - 40 * Math.sin(a); return [x - (y - 50) * K, y]; });
  const star = (cx, cy, R, col) => { const p = []; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? R * .42 : R; p.push((cx + rr * Math.cos(a)).toFixed(2) + ',' + (cy + rr * Math.sin(a)).toFixed(2)); } return `<polygon points="${p.join(' ')}" fill="${col}"/>`; };
  const sym = (o, holes = true) => `<g transform="${SK}"><path d="${RING}" fill="${o.c}"/><text x="50" y="52" text-anchor="middle" dominant-baseline="central" font-family="Archivo,sans-serif" font-weight="800" font-size="40" fill="${o.s}">S</text>${star(88, 50, holes ? 9 : 11, o.ac)}</g>${holes ? HOLES.map(p => `<circle cx="${p[0].toFixed(2)}" cy="${p[1].toFixed(2)}" r="3.5" fill="${o.bg}"/>`).join('') : ''}`;
  const T = { dark: { c: C.cian, s: C.bl, bg: C.noche, ac: C.az, car: C.bl, sys: C.cian, ds: C.bl, dot: C.az }, light: { c: C.pet, s: C.noche, bg: C.bl, ac: C.azo, car: C.noche, sys: C.pet, ds: C.noche, dot: C.azo } };
  return {
    abierto: (k = 'dark') => { const t = T[k]; return `<svg viewBox="0 0 400 120" role="img" aria-label="Carsystem, repuestos desde 2009"><g transform="translate(0,8) scale(0.84)">${sym(t)}</g><text x="100" y="64" font-family="Archivo,sans-serif" font-weight="800" font-size="56" letter-spacing="-1.9"><tspan fill="${t.car}">Car</tspan><tspan fill="${t.sys}">system</tspan></text><text x="102" y="96" font-family="'IBM Plex Mono',monospace" font-weight="500" font-size="12" letter-spacing="5.6" fill="${t.ds}">REPUESTOS<tspan fill="${t.dot}">·</tspan>DESDE 2009</text></svg>`; },
    simbolo: (k = 'dark', holes = true) => `<svg viewBox="-4 -4 108 108" role="img" aria-label="Carsystem">${sym(T[k], holes)}</svg>`
  };
})();
(function favicon() {
  const svg = LOGO.simbolo('dark', false).replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"');
  const l = document.createElement('link'); l.rel = 'icon'; l.href = 'data:image/svg+xml,' + encodeURIComponent(svg); document.head.appendChild(l);
})();

/* ---------- íconos ---------- */
document.body.insertAdjacentHTML('afterbegin', `<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<symbol id="i-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></symbol>
<symbol id="i-cart" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6"/><circle cx="10" cy="20" r="1.4"/><circle cx="17" cy="20" r="1.4"/></symbol>
<symbol id="i-doc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/></symbol>
<symbol id="i-menu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M4 12h16M4 17h16"/></symbol>
<symbol id="i-lock" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></symbol>
<symbol id="i-truck" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 6h11v10H2zM13 9h4l3 3v4h-7"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/></symbol>
<symbol id="i-store" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 9 5 4h14l2 5M3 9v11h18V9M3 9h18M9 20v-6h6v6"/></symbol>
<symbol id="i-shield" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/></symbol>
<symbol id="i-bolt" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="m5 12 5 5 9-10"/></symbol>
<symbol id="i-down" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 4v12m0 0-5-5m5 5 5-5M5 20h14"/></symbol>
<symbol id="i-camera" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></symbol>
<symbol id="i-wa" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2c-1.6 0-3.1-.4-4.4-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.4.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></symbol>
<symbol id="i-car" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 13l2-5a2 2 0 0 1 2-1.3h10A2 2 0 0 1 19 8l2 5v5h-3M6 18H3v-5h18"/><circle cx="7.5" cy="17.5" r="1.8"/><circle cx="16.5" cy="17.5" r="1.8"/></symbol>
<symbol id="c-frenos" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><circle cx="12" cy="6" r=".6" fill="currentColor"/><circle cx="17" cy="14" r=".6" fill="currentColor"/><circle cx="7" cy="14" r=".6" fill="currentColor"/></symbol>
<symbol id="c-motor" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 9h3l2-2h5v2h3l2 2v5h-2v2h-6l-2-2H6l-2-2z"/><path d="M2 11v4M10 5h4"/></symbol>
<symbol id="c-susp" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 2v3M12 19v3M8 5h8M8 19h8M9 7l6 2-6 2 6 2-6 2 6 2"/></symbol>
<symbol id="c-elec" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M7 7V4h3v3M14 7V4h3v3M7 13h3M15.5 11.5v3M14 13h3"/></symbol>
<symbol id="c-refri" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3v12M9 6h3M9 9h3"/><circle cx="12" cy="17.5" r="3.5"/><path d="M17 6c1.5 1.5 1.5 3 0 4.5M19.5 4c3 3 3 6.5 0 9.5"/></symbol>
<symbol id="c-filtros" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><ellipse cx="12" cy="6" rx="8" ry="2.5"/><path d="M4 6v12c0 1.4 3.6 2.5 8 2.5s8-1.1 8-2.5V6M8 9v9M12 9.5v9M16 9v9"/></symbol>
<symbol id="i-star" viewBox="0 0 24 24" fill="currentColor"><path d="m12 2.8 2.8 5.8 6.3.9-4.6 4.4 1.1 6.3L12 17.2l-5.6 3 1.1-6.3L2.9 9.5l6.3-.9z"/></symbol>
<symbol id="i-user" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="8" r="4"/><path d="M4 21c1-4.5 4.3-6.5 8-6.5s7 2 8 6.5"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 18.5h3"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></symbol>
<symbol id="i-card" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19M6.5 15h4"/></symbol>
<symbol id="i-trash" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 7h16M9 7V4h6v3M6.5 7l1 13h9l1-13M10 11v5M14 11v5"/></symbol>
<symbol id="i-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
<symbol id="i-tool" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14.5 6.5a4 4 0 0 0 5 5l-8.5 8.5a2.1 2.1 0 0 1-3-3L16.5 8.5a4 4 0 0 1-2-2zM15 3.5a4 4 0 0 1 5.5 5.5L18 6.5z"/></symbol>
<symbol id="i-note" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/></symbol>
<symbol id="i-eye" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></symbol>
<symbol id="p-clock-c" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="i-brief" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 12h18"/></symbol>
<symbol id="i-play" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="2.5" y="5" width="19" height="14" rx="3"/><path d="m10 9 5 3-5 3z" fill="currentColor"/></symbol>
<symbol id="i-legal" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 12h6M9 16h4"/></symbol>
<symbol id="i-box" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 7 12 3l9 4-9 4zM3 7v10l9 4 9-4V7M12 11v10"/></symbol>
<symbol id="i-mail" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></symbol>
<symbol id="i-ig" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></symbol>
<symbol id="i-fb" viewBox="0 0 24 24" fill="currentColor"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H8v4h2v8h4v-8h3l1-4h-4V8z"/></symbol>
<symbol id="i-tt" viewBox="0 0 24 24" fill="currentColor"><path d="M16 3c.3 2.2 1.7 3.7 4 4v3a7 7 0 0 1-4-1.3V15a6 6 0 1 1-6-6v3a3 3 0 1 0 3 3V3z"/></symbol>
<symbol id="i-yt" viewBox="0 0 24 24" fill="currentColor"><path d="M22 8a3 3 0 0 0-2-2.2C18.3 5.3 12 5.3 12 5.3s-6.3 0-8 .5A3 3 0 0 0 2 8a31 31 0 0 0 0 8 3 3 0 0 0 2 2.2c1.7.5 8 .5 8 .5s6.3 0 8-.5a3 3 0 0 0 2-2.2 31 31 0 0 0 0-8zM10 15V9l5 3z"/></symbol>
</svg>`);

/* ---------- código de campaña (?c=WA-CMP01) ---------- */
const CAMPANA = (() => {
  const c = new URLSearchParams(location.search).get('c');
  if (c && /^[A-Z]{2}-[A-Z]{2,6}\d{2}$/i.test(c)) { try { sessionStorage.setItem('cs-c', c.toUpperCase()); } catch {} return c.toUpperCase(); }
  try { return sessionStorage.getItem('cs-c'); } catch { return null; }
})();

/* ---------- catálogo en memoria ---------- */
let _cat = null, _veh = null;
const catalogo = () => _cat || (_cat = api('/api/catalogo').then(d => d.productos));
const vehiculos = () => _veh || (_veh = api('/api/vehiculos'));
const CAT_INFO = {
  Frenos: { d: 'Pastillas y discos para frenar seguro.', tip: '¿Chillido al frenar? Revisa las pastillas.', img: 'photo-1588017530244-c57df911f73b' },
  Motor: { d: 'Filtros de aceite y kits de distribución.', tip: 'El kit de distribución se cambia según el kilometraje del fabricante.', img: 'photo-1584741621183-bb35de119593' },
  'Suspensión': { d: 'Amortiguadores y rótulas.', tip: 'Rebote excesivo: revisa los amortiguadores.', img: 'photo-1669136048337-5daa3adef7b2' },
  'Eléctrico': { d: 'Baterías y alternadores.', tip: 'La batería se confirma con un asesor según polaridad y borne.', img: 'photo-1663642775693-6628f65358be' },
  'Refrigeración': { d: 'Radiadores y termostatos.', tip: 'Temperatura alta: revisa termostato y radiador.', img: 'photo-1707483413465-18ac0bca406b' },
  Filtros: { d: 'Filtros de aire y de combustible.', tip: 'Un filtro de aire sucio sube el consumo.', img: 'photo-1632928274371-878938e4d825' }
};
const ordenCats = cs => [...new Set(cs)].sort((a, b) => { const k = Object.keys(CAT_INFO); return (k.indexOf(a) + 99 * (k.indexOf(a) < 0)) - (k.indexOf(b) + 99 * (k.indexOf(b) < 0)); });
const unsplash = (id, w = 600) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=70`;
const fotoP = (p, w) => p.foto ? (p.foto.includes('images.unsplash.com') ? p.foto.replace(/w=\d+/, 'w=' + (w || 600)) : p.foto) : unsplash('photo-1486262715619-67b85e0b08d3', w);
const precioVigente = p => p.precio_oferta || p.precio_cop;
function stockInfo(p) {
  if (!p.existencias) return ['s-out', 'Bajo pedido'];
  if (p.existencias <= 5) return ['s-low', `Últimas ${p.existencias}`];
  return ['s-ok', `${p.existencias} en bodega`];
}
/* ---------- búsqueda tolerante: sin tildes, varias palabras, plural/singular, marca, línea y año del carro ---------- */
const norm = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const textoBusqueda = p => p._t || (p._t = norm([p.producto, p.sku, p.categoria, p.marca, p.compatibilidad_texto, p.referencia_fabricante, p.especificacion,
  (p.compatibilidad || []).map(c => `${c.marca} ${c.linea}`).join(' ')].join(' ')));
function coincide(p, q) {
  const ws = norm(q).split(/[^a-z0-9-]+/).filter(Boolean); if (!ws.length) return true;
  const t = textoBusqueda(p);
  return ws.every(w => t.includes(w) || (w.length > 3 && t.includes(w.replace(/(es|s)$/, '')))
    || (/^(19|20)\d{2}$/.test(w) && (p.compatibilidad || []).some(c => c.anio_desde && c.anio_desde <= +w && +w <= c.anio_hasta)));
}
const vehTxt = c => c.linea.startsWith(c.marca) ? c.linea : `${c.marca} ${c.linea}`;
function fitsTxt(p) {
  if (!p.compatibilidad || !p.compatibilidad.length) return esc(p.compatibilidad_texto || '');
  return p.compatibilidad.slice(0, 3).map(c => `${esc(vehTxt(c))}${c.anio_desde ? ` ${c.anio_desde}–${c.anio_hasta}` : ''}`).join(', ') + (p.compatibilidad.length > 3 ? '…' : '');
}
/* tarjeta de tienda: sin existencias ni botón fijo; acciones al pasar el cursor */
function tarjetaH(p) {
  const agot = !p.existencias;
  const acc = agot ? `<a class="ha ha-pri" href="/cotizar?sku=${p.sku}"><svg><use href="#i-doc"/></svg><span>Cotizar</span></a>`
    : `<button class="ha ha-pri" data-add="${p.sku}" data-cant="1" aria-label="Agregar ${esc(p.producto)} al carrito"><svg><use href="#i-cart"/></svg><span>Agregar</span></button>`;
  return `<article class="card card-h">
    <div class="phw"><a class="ph" href="/producto/${p.sku}" aria-label="${esc(p.producto)}"><img src="${fotoP(p, 600)}" alt="${esc(p.producto)}" loading="lazy">
      <span class="etqs">${p.precio_oferta ? '<span class="ofe"><svg aria-hidden="true"><use href="#i-star"/></svg>Oferta</span>' : ''}${p.nuevo ? '<span class="promo">NUEVO</span>' : ''}${agot ? '<span class="bajo">Bajo pedido</span>' : ''}</span></a>
      <div class="hov">${acc}<button class="ha ha-sec" data-qv="${p.sku}" aria-label="Vista rápida de ${esc(p.producto)}"><svg><use href="#i-eye"/></svg><span>Vista rápida</span></button></div></div>
    <div class="bd"><span class="br">${esc(p.marca)}</span><h3><a href="/producto/${p.sku}">${esc(p.producto)}</a></h3>
      <div class="pz">${p.precio_oferta ? `<s>${money(p.precio_cop)}</s>` : ''}<span class="price">${money(precioVigente(p))}</span></div></div></article>`;
}
function tarjeta(p, { qv = true } = {}) {
  const [cls, txt] = stockInfo(p);
  const agot = !p.existencias;
  return `<article class="card">
    <div class="phw"><a class="ph" href="/producto/${p.sku}" aria-label="${esc(p.producto)}"><img src="${fotoP(p, 500)}" alt="${esc(p.producto)}" loading="lazy"><span class="etqs">${p.precio_oferta ? '<span class="ofe"><svg aria-hidden="true"><use href="#i-star"/></svg>Oferta</span>' : ''}${p.nuevo ? '<span class="promo">NUEVO</span>' : ''}</span></a>
    ${qv ? `<button class="qv" data-qv="${p.sku}">Vista rápida</button>` : ''}</div>
    <div class="bd"><span class="br">${esc(p.marca)} · ${p.sku}</span><h3><a href="/producto/${p.sku}">${esc(p.producto)}</a></h3>
      <span class="fit">Para: ${fitsTxt(p)}</span>
      <div class="row"><div>${p.precio_oferta ? `<s>${money(p.precio_cop)}</s>` : ''}<span class="price">${money(precioVigente(p))}</span></div><span class="stock ${cls}">${txt}</span></div>
      ${agot ? `<a class="btn btn-sec" href="/cotizar?sku=${p.sku}">Pedir cotización</a>` : `<button class="btn btn-pri" data-add="${p.sku}" data-cant="1"><svg aria-hidden="true"><use href="#i-cart"/></svg>Agregar al carrito</button>`}
    </div></article>`;
}

/* ---------- carrito (se guarda en el navegador) ---------- */
const Carrito = {
  items() { return store.get('cs-carrito', []).filter(i => i && /^[A-Z]{2}-\d{3}$/.test(i.sku)); },
  guardar(l) { store.set('cs-carrito', l.slice(0, 10)); pintarBadge(); },
  agregar(sku, n = 1) {
    const l = this.items(); const it = l.find(i => i.sku === sku);
    if (it) it.cantidad = Math.min(50, it.cantidad + n); else l.push({ sku, cantidad: n });
    this.guardar(l);
  },
  cambiar(sku, n) { const l = this.items(); const it = l.find(i => i.sku === sku); if (it) { it.cantidad = Math.max(1, Math.min(50, n)); this.guardar(l); } },
  quitar(sku) { this.guardar(this.items().filter(i => i.sku !== sku)); },
  vaciar() { this.guardar([]); },
  cuenta() { return this.items().reduce((a, i) => a + i.cantidad, 0); }
};
function pintarBadge() { $$('[data-badge]').forEach(b => { const n = Carrito.cuenta(); b.textContent = n; b.dataset.n = n; }); }
let deshacer = null;
async function abrirCarrito() {
  if (!$('#cart')) {
    document.body.insertAdjacentHTML('beforeend', `<div class="scrim-c" id="scrimC"></div>
      <aside class="cart" id="cart" aria-label="Tu carrito" aria-hidden="true"><div class="cart-h"><b>Tu carrito</b><button id="cartX" aria-label="Cerrar carrito">×</button></div>
      <div class="cart-b" id="cartB"></div><div class="cart-f" id="cartF"></div></aside>`);
    $('#cartX').onclick = $('#scrimC').onclick = cerrarCarrito;
    $('#cartB').addEventListener('click', e => {
      const q = e.target.closest('[data-q]'), r = e.target.closest('[data-rm]');
      if (q) { const it = Carrito.items().find(i => i.sku === q.dataset.q); Carrito.cambiar(q.dataset.q, it.cantidad + +q.dataset.d); pintarCarrito(); }
      if (r) { deshacer = Carrito.items().find(i => i.sku === r.dataset.rm); Carrito.quitar(r.dataset.rm); pintarCarrito(); setTimeout(() => { deshacer = null; pintarCarrito(); }, 5000); }
      if (e.target.closest('#undo') && deshacer) { Carrito.agregar(deshacer.sku, deshacer.cantidad); deshacer = null; pintarCarrito(); }
    });
  }
  $('#cart').classList.add('on'); $('#scrimC').classList.add('on'); $('#cart').setAttribute('aria-hidden', 'false');
  await pintarCarrito();
}
function cerrarCarrito() { $('#cart')?.classList.remove('on'); $('#scrimC')?.classList.remove('on'); $('#cart')?.setAttribute('aria-hidden', 'true'); }
async function pintarCarrito() {
  const cat = await catalogo().catch(() => []);
  const items = Carrito.items().map(i => ({ ...i, p: cat.find(p => p.sku === i.sku) })).filter(i => i.p);
  const undo = deshacer ? `<div class="undo"><span>Quitaste ${esc(cat.find(p => p.sku === deshacer.sku)?.producto || 'un producto')}</span><button id="undo">Deshacer</button></div>` : '';
  if (!items.length) {
    $('#cartB').innerHTML = `<div style="padding:28px 0;text-align:center"><b style="font-size:20px">Tu carrito está vacío</b><p class="lead" style="margin:6px 0 16px">Busca tu repuesto por vehículo o por categoría.</p><a class="btn btn-pri" href="/tienda">Ir a la tienda</a></div>${undo}`;
    $('#cartF').innerHTML = ''; return;
  }
  let sub = 0;
  $('#cartB').innerHTML = items.map(({ sku, cantidad, p }) => {
    const pu = precioVigente(p); sub += pu * cantidad; const corto = p.existencias < cantidad;
    return `<div class="ci"><img src="${fotoP(p, 160)}" alt=""><div><b>${esc(p.producto)}</b><small>${sku} · ${money(pu)} c/u</small>
      ${corto ? `<small style="color:var(--error);font-family:var(--f);display:block">Solo hay ${p.existencias}. <a class="link" href="/cotizar?sku=${sku}">Cotiza el resto</a></small>` : ''}
      <div><span class="qty"><button data-q="${sku}" data-d="-1" aria-label="Quitar uno">−</button><span>${cantidad}</span><button data-q="${sku}" data-d="1" aria-label="Agregar uno">+</button></span>
      <button class="rm" data-rm="${sku}" aria-label="Quitar ${esc(p.producto)}"><svg><use href="#i-trash"/></svg></button></div></div><span class="price">${money(pu * cantidad)}</span></div>`;
  }).join('') + undo;
  const nItems = items.reduce((a, i) => a + i.cantidad, 0);
  $('#cartF').innerHTML = `<div class="tot"><span>Subtotal <small>(${nItems} ${nItems === 1 ? 'producto' : 'productos'})</small></span><span class="price">${money(sub)}</span></div>
    <ul class="c-trust"><li><svg><use href="#i-truck"/></svg>Recoge gratis o pide domicilio</li><li><svg><use href="#i-shield"/></svg>Garantía con el proveedor</li><li><svg><use href="#i-lock"/></svg>Pago seguro Wompi</li></ul>
    <a class="btn btn-amar btn-full" href="/pagar"><svg><use href="#i-lock"/></svg>Ir a pagar<svg class="fl"><use href="#i-arrow"/></svg></a>
    <a class="link" style="text-align:center;font-size:14px" href="/cotizar?desde=carrito">Prefiero que me coticen estos repuestos</a>`;
}
document.addEventListener('click', async e => {
  const a = e.target.closest('[data-add]');
  if (a) {
    const n = +(a.dataset.cant || $('#cantidad')?.value || 1);
    const p = (await catalogo().catch(() => [])).find(x => x.sku === a.dataset.add);
    const ya = Carrito.items().find(i => i.sku === a.dataset.add)?.cantidad || 0;
    if (p && ya + n > p.existencias) { toast(`Solo hay ${p.existencias} en bodega. Para más, pide cotización.`, ['Cotizar', `/cotizar?sku=${p.sku}`]); return; }
    Carrito.agregar(a.dataset.add, n); cerrarModal(); toast('Agregado al carrito ✓', ['Ver carrito y pagar', 'javascript:abrirCarrito()']);
  }
  if (e.target.closest('[data-cart]')) { e.preventDefault(); abrirCarrito(); }
  const q = e.target.closest('[data-qv]');
  if (q) vistaRapida(q.dataset.qv);
});

/* ---------- vista rápida (escritorio) ---------- */
function cerrarModal() { $('#qvm')?.classList.remove('on'); }
async function vistaRapida(sku) {
  const p = (await catalogo()).find(x => x.sku === sku); if (!p) return;
  if (!$('#qvm')) {
    document.body.insertAdjacentHTML('beforeend', `<div class="modal" id="qvm" role="dialog" aria-modal="true" aria-label="Vista rápida"><div class="box"><button class="x" aria-label="Cerrar">×</button><div id="qvb"></div></div></div>`);
    $('#qvm').onclick = e => { if (e.target.id === 'qvm' || e.target.closest('.x')) cerrarModal(); };
  }
  const [cls, txt] = stockInfo(p);
  $('#qvb').innerHTML = `<div class="qvw"><img src="${fotoP(p, 800)}" alt="${esc(p.producto)}"><div>
    <span class="eyebrow">${esc(p.marca)} · ${p.sku}</span><h3>${esc(p.producto)}</h3>
    <div style="display:flex;gap:10px;align-items:baseline;flex-wrap:wrap">${p.precio_oferta ? `<s class="mono" style="color:var(--acero)">${money(p.precio_cop)}</s>` : ''}<span class="price" style="font-size:30px">${money(precioVigente(p))}</span></div>
    <p style="margin:10px 0"><span class="stock ${cls}">${txt}</span></p>
    <p style="color:var(--acero);font-size:15px;margin-bottom:16px">Para: ${fitsTxt(p)} · Garantía ${p.garantia_meses} meses</p>
    ${p.existencias ? `<div style="display:grid;gap:10px"><a class="btn btn-pri" href="/pagar?sku=${p.sku}&cant=1">Comprar ahora</a><button class="btn btn-sec" data-add="${p.sku}" data-cant="1">Agregar al carrito</button></div>` : `<a class="btn btn-pri btn-full" href="/cotizar?sku=${p.sku}">Pedir cotización</a>`}
    <p style="margin-top:14px"><a class="link" href="/producto/${p.sku}">Ver ficha completa</a></p></div></div>`;
  $('#qvm').classList.add('on'); $('#qvm .x').focus();
}
document.addEventListener('keydown', e => { if (e.key === 'Escape') { cerrarModal(); cerrarCarrito(); if ($('#drawer')?.classList.contains('on')) { $('#drawer').classList.remove('on'); $('#drawer').setAttribute('aria-hidden', 'true'); $('#hb')?.setAttribute('aria-expanded', 'false'); $('#hb')?.focus(); } $$('.vp.on').forEach(v => v.classList.remove('on')); } });

/* ---------- encabezado a todo lo ancho ---------- */
const ICO_CAT = { Frenos: 'c-frenos', Motor: 'c-motor', 'Suspensión': 'c-susp', 'Eléctrico': 'c-elec', 'Refrigeración': 'c-refri', Filtros: 'c-filtros' };
const RED_ICO = { instagram: 'i-ig', facebook: 'i-fb', tiktok: 'i-tt', youtube: 'i-yt' };
const LOCAL = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
const NOMBRE_RED = { instagram: 'Instagram', youtube: 'YouTube', facebook: 'Facebook', tiktok: 'TikTok' };
const redes = () => Object.entries(CS.redes || {}).map(([k, u]) => u
    ? `<a href="${esc(u)}" target="_blank" rel="noopener" aria-label="${NOMBRE_RED[k]}" title="${NOMBRE_RED[k]}"><svg><use href="#${RED_ICO[k]}"/></svg></a>`
    // sin enlace todavía: el ícono se ve igual y avisa que pronto (el enlace real va en CS.redes)
    : `<a href="#" onclick="event.preventDefault();toast('Muy pronto en ${NOMBRE_RED[k]}. Mientras tanto, escríbenos por WhatsApp')" aria-label="${NOMBRE_RED[k]} (próximamente)" title="${NOMBRE_RED[k]} · próximamente"><svg><use href="#${RED_ICO[k]}"/></svg></a>`).join('')
  + `<span class="rsep" aria-hidden="true"></span><a href="${waLink()}" target="_blank" rel="noopener" aria-label="WhatsApp" title="WhatsApp"><svg><use href="#i-wa"/></svg></a>`
  + `<a href="mailto:${esc(CS.correo)}" aria-label="Correo ${esc(CS.correo)}" title="${esc(CS.correo)}"><svg><use href="#i-mail"/></svg></a>`;
function encabezado({ activo = '' } = {}) {
  const host = $('[data-header]'); if (!host) return;
  const nav = [['Tienda', '/tienda', 'tienda'], ['Cotizar', '/cotizar', 'cotizar'], ['Mi pedido', '/seguimiento', 'seguimiento'], ['Nosotros', '/nosotros', 'nosotros'], ['Ayuda', '/ayuda', 'ayuda']];
  host.outerHTML = `<div class="hd-top"><div class="wrap"><div class="redes">${redes()}</div><span class="msg">Envíos el mismo día · Rutas 10:00 y 15:00</span>
      <a class="tel" href="${waLink()}" target="_blank" rel="noopener">${esc(CS.telefono)}<span><svg><use href="#i-wa"/></svg></span></a></div></div>
  <header class="hd-main" id="mh"><div class="wrap">
      <a href="/" class="lg" aria-label="Carsystem, inicio">${LOGO.abierto('dark').replace(/<text x="102"[\s\S]*?<\/text>/, '').replace('viewBox="0 0 400 120"', 'viewBox="0 4 400 92"').replace('y="64"', 'y="70"')}</a>
      <nav aria-label="Principal"><ul class="hd-nav">${nav.map(([t, u, k]) => `<li><a href="${u}" ${activo === k ? 'aria-current="page"' : ''}>${t}</a></li>`).join('')}</ul></nav>
      <div class="hd-act">
        <button class="ib" id="bBus" aria-label="Buscar" aria-expanded="false" aria-controls="hdSearch"><svg><use href="#i-search"/></svg></button>
        <span class="hd-sep" aria-hidden="true"></span>
        <a href="#" class="ib" data-cart aria-label="Ver carrito"><svg><use href="#i-cart"/></svg><span class="badge" data-badge data-n="0">0</span></a>
        <a href="/cotizar" class="cta-h">Cotizar <span aria-hidden="true">→</span></a>
        <button class="ib" id="hb" aria-label="Abrir menú"><svg><use href="#i-menu"/></svg></button>
      </div></div>
    <div class="hd-search" id="hdSearch"><div class="wrap"><form class="hsearch" role="search" action="/tienda" autocomplete="off"><label class="fs"><svg aria-hidden="true"><use href="#i-search"/></svg><span class="sr">Buscar</span>
        <input name="q" id="hq" type="search" placeholder="¿Qué repuesto buscas? Ej: pastillas Mazda 3, FR-101, batería…" aria-autocomplete="list" aria-controls="sugg" tabindex="-1"></label>
        <button type="button" class="hs-x" id="bBusX" aria-label="Cerrar búsqueda">×</button><div class="sugg" id="sugg" role="listbox"></div></form></div></div>
  </header>
  <div class="hd-sub"><div class="wrap">
      <button class="vbtn" id="vbtn" aria-expanded="false" aria-controls="vp"><svg width="18" height="18"><use href="#i-car"/></svg>Compra por vehículo <span class="pl">+</span></button>
      <nav class="makes" aria-label="Compra por fabricante" id="makes"></nav>
      <ul class="mn" id="mn"></ul>
      <div class="vp" id="vp"><b>Encuentra repuestos para tu vehículo</b><div class="g">
        <label class="sr" for="vMarca">Marca</label><select class="inp" id="vMarca"><option value="">1 · Marca</option></select>
        <label class="sr" for="vLinea">Línea</label><select class="inp" id="vLinea" disabled><option value="">2 · Línea</option></select>
        <label class="sr" for="vAnio">Año</label><select class="inp" id="vAnio" disabled><option value="">3 · Año</option></select>
        <button class="btn btn-cian" id="vGo">Ver repuestos</button></div></div>
  </div></div>
  <div class="drawer" id="drawer" aria-hidden="true"><div class="scrim" data-close></div><nav class="pnl" aria-label="Menú">
    <div class="dw-h"><a href="/" class="dw-lg" aria-label="Carsystem, inicio">${LOGO.abierto('dark').replace(/<text x="102"[\s\S]*?<\/text>/, '').replace('viewBox="0 0 400 120"', 'viewBox="0 4 400 92"').replace('y="64"', 'y="70"')}</a><button data-close class="dw-x" aria-label="Cerrar menú"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
    <div class="dw-b">
      <span class="dw-t">Accesos</span>
      <div class="dw-acc">
        <a href="/seguimiento" style="--i:0"><span class="ai"><svg><use href="#i-user"/></svg></span><b>Clientes</b><small>Consulta tu pedido</small></a>
        <a href="/panel" style="--i:1"><span class="ai"><svg><use href="#i-lock"/></svg></span><b>Empleados</b><small>Ingreso al panel</small></a>
      </div>
      <span class="dw-t">Carsystem</span>
      <ul class="dw-nav">${[['Trabaja con nosotros', '/empleo', 'i-brief'], ['Blog', '/blog', 'i-note']].map(([t, u, ic], n) => `<li style="--i:${n + 2}"><a href="${u}" ${location.pathname === u ? 'aria-current="page"' : ''}><svg><use href="#${ic}"/></svg>${t}<svg class="fl"><use href="#i-arrow"/></svg></a></li>`).join('')}</ul>
      <div class="dw-movil"><span class="dw-t">Menú</span>
        <ul class="dw-mini">${[['Tienda', '/tienda'], ['Cotizar', '/cotizar'], ['Nosotros', '/nosotros'], ['Ayuda', '/ayuda']].map(([t, u]) => `<li><a href="${u}">${t}</a></li>`).join('')}</ul></div>
      <span class="dw-t">Información legal</span>
      <ul class="dw-leg">${[['Política de datos personales', '/politicas#datos'], ['Garantías', '/politicas#garantias'], ['Envíos y entregas', '/politicas#entregas'], ['Todas las políticas', '/politicas']].map(([t, u]) => `<li><a href="${u}"><svg><use href="#i-legal"/></svg>${t}</a></li>`).join('')}</ul>
      <div class="dw-red">${redes()}</div>
    </div>
    <div class="dw-f">© ${new Date().getFullYear()} Carsystem · Medellín</div>
  </nav></div>`;
  pintarBadge();
  $('#vbtn').onclick = () => { const on = !$('#vp').classList.contains('on'); $('#vp').classList.toggle('on', on); $('#vbtn').setAttribute('aria-expanded', on); if (on) $('#vMarca').focus(); };
  const dw = on => { $('#drawer').classList.toggle('on', on); $('#drawer').setAttribute('aria-hidden', !on); $('#hb').setAttribute('aria-expanded', on); if (on) setTimeout(() => $('#drawer .dw-x').focus(), 80); else $('#hb').focus(); };
  $('#hb').onclick = () => dw(true);
  const busca = on => { $('#hdSearch').classList.toggle('on', on); $('#bBus').setAttribute('aria-expanded', on); $('#hq').tabIndex = on ? 0 : -1; if (on) setTimeout(() => $('#hq').focus(), 120); else $('#sugg').classList.remove('on'); };
  $('#bBus').onclick = () => busca(!$('#hdSearch').classList.contains('on'));
  $('#bBusX').onclick = () => busca(false);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') busca(false); if (e.key === '/' && !e.target.matches('input,textarea,select')) { e.preventDefault(); busca(true); } });
  const qq = new URLSearchParams(location.search).get('q'); if (qq) { $('#hq').value = qq; }
  $('#drawer').addEventListener('click', e => { if (e.target.closest('[data-close]')) dw(false); });
  buscador();
  /* el menú se esconde al bajar y aparece al subir; las columnas fijas (filtros, resumen) se acomodan debajo */
  const mh = $('#mh'); let yAnt = scrollY, tick = false, altoMh = mh.offsetHeight, altoPag = 1;
  const medirPag = () => { altoMh = mh.offsetHeight; altoPag = document.documentElement.scrollHeight - innerHeight; };
  medirPag(); addEventListener('resize', medirPag); new ResizeObserver(medirPag).observe(document.body);
  const ajustar = () => {
    const y = scrollY, abierto = $('#hdSearch')?.classList.contains('on') || $('#drawer')?.classList.contains('on') || $$('.vp.on').length;
    if (Math.abs(y - yAnt) > 6 || y < 10) {
      const ocultar = y > yAnt && y > altoMh + 160 && !abierto, antes = mh.classList.contains('oculto');
      mh.classList.toggle('oculto', ocultar);
      if (antes && !ocultar) { mh.classList.remove('vuelve'); void mh.offsetWidth; mh.classList.add('vuelve'); clearTimeout(mh._v); mh._v = setTimeout(() => mh.classList.remove('vuelve'), 950); }
      yAnt = y;
    }
    mh.classList.toggle('pegado', mh.getBoundingClientRect().top <= 0 && y > 20);
    mh.style.setProperty('--prog', (altoPag > 0 ? Math.min(1, y / altoPag) : 0).toFixed(4));
    const visible = !mh.classList.contains('oculto') && mh.getBoundingClientRect().top <= 0;
    const hdY = visible ? altoMh + 'px' : '0px'; if (hdY !== mh._hdY) { mh._hdY = hdY; document.documentElement.style.setProperty('--hd-y', hdY); }
    tick = false;
  };
  addEventListener('scroll', () => { if (!tick) { tick = true; requestAnimationFrame(ajustar); } }, { passive: true });
  mh.addEventListener('focusin', () => mh.classList.remove('oculto'));
  Promise.all([catalogo(), vehiculos()]).then(([cat, veh]) => menus(cat, veh, activo)).catch(() => {});
}
function menus(cat, veh, activo) {
  const qs = new URLSearchParams(location.search);
  $('#makes').innerHTML = Object.keys(veh).map(m => `<a class="make ${qs.get('marca') === m ? 'on' : ''}" href="/tienda?marca=${encodeURIComponent(m)}" title="Repuestos ${esc(m)}"><img src="${logoVeh(m)}" alt="" loading="lazy"><span>${esc(m)}</span></a>`).join('');
  const cats = ordenCats(cat.map(p => p.categoria));
  const mega = c => {
    const ps = cat.filter(p => p.categoria === c), f = ps.find(p => p.existencias) || ps[0], info = CAT_INFO[c] || {};
    const vs = [...new Set(ps.flatMap(p => p.compatibilidad.map(vehTxt)))].slice(0, 8);
    return `<div class="mega"><div class="mi"><h5>Categoría</h5><h4>${esc(c)}</h4><p>${esc(info.d || '')}</p><a href="/tienda?categoria=${encodeURIComponent(c)}" class="btn btn-pri">Ver ${esc(c.toLowerCase())}</a></div>
      <div class="ml"><h5>Productos</h5>${ps.map(p => `<a href="/producto/${p.sku}"><span>${esc(p.producto)} <small>· ${esc(p.marca)}</small></span><span class="price">${money(precioVigente(p))}</span></a>`).join('')}</div>
      <div><h5>Vehículos compatibles</h5><div class="tags">${vs.map(v => `<span>${esc(v)}</span>`).join('') || '<span>Confirmar con asesor</span>'}</div><p class="tip"><b>Consejo:</b> ${esc(info.tip || '')}<br><a class="link" href="${waLink(`Hola, tengo una duda sobre ${c.toLowerCase()}`)}" target="_blank" rel="noopener">¿Dudas? Pregúntale a un asesor →</a></p></div>
      ${f ? `<a href="/producto/${f.sku}" class="feat"><img src="${fotoP(f, 500)}" alt=""><div><small>DESTACADO</small><b>${esc(f.producto)}</b><span class="price">${money(precioVigente(f))}</span></div></a>` : ''}</div>`;
  };
  const marcas = [...new Set(cat.map(p => p.marca))];
  $('#mn').innerHTML = cats.map(c => `<li><a href="/tienda?categoria=${encodeURIComponent(c)}" ${activo === c ? 'aria-current="page"' : ''}><svg aria-hidden="true"><use href="#${ICO_CAT[c] || 'i-bolt'}"/></svg><span class="t">${esc(c)}</span></a>${mega(c)}</li>`).join('')
    + `<li><a href="/tienda"><svg aria-hidden="true"><use href="#i-shield"/></svg><span class="t">Marcas</span></a><div class="mega" style="grid-template-columns:1fr 2fr"><div class="mi"><h5>Marcas</h5><h4>Marcas que distribuimos</h4><p>Filtra la tienda por la marca que ya conoces.</p></div><div class="brands">${marcas.map(b => `<a href="/tienda?marca_rep=${encodeURIComponent(b)}">${esc(b)}</a>`).join('')}</div></div></li>`;
  const vM = $('#vMarca'), vL = $('#vLinea'), vA = $('#vAnio');
  vM.innerHTML = '<option value="">1 · Marca</option>' + Object.keys(veh).map(m => `<option>${esc(m)}</option>`).join('');
  vM.onchange = () => { const ls = veh[vM.value] || []; vL.disabled = !ls.length; vA.disabled = true; vL.innerHTML = '<option value="">2 · Línea</option>' + ls.map(l => `<option>${esc(l.linea)}</option>`).join(''); vA.innerHTML = '<option value="">3 · Año</option>'; };
  vL.onchange = () => { const l = (veh[vM.value] || []).find(x => x.linea === vL.value); vA.disabled = !(l && l.anios.length); vA.innerHTML = '<option value="">3 · Año</option>' + (l ? l.anios.map(a => `<option>${a}</option>`).join('') : ''); };
  $('#vGo').onclick = () => { if (!vM.value) { toast('Elige la marca de tu carro'); vM.focus(); return; } const q = new URLSearchParams({ marca: vM.value }); if (vL.value) q.set('linea', vL.value); if (vA.value) q.set('anio', vA.value); location.href = '/tienda?' + q; };
}
function buscador() {
  const inp = $('#hq'), box = $('#sugg'); let sel = -1;
  inp.addEventListener('input', async () => {
    const q = inp.value.toLowerCase().trim(); sel = -1;
    if (q.length < 2) { box.classList.remove('on'); return; }
    const r = (await catalogo()).filter(p => coincide(p, q)).slice(0, 5);
    box.innerHTML = r.length ? r.map(p => `<a href="/producto/${p.sku}" role="option"><img src="${fotoP(p, 120)}" alt=""><span><b>${esc(p.producto)}</b><small>${p.sku} · ${esc(p.marca)}</small></span><span class="price">${money(precioVigente(p))}</span></a>`).join('') + `<a class="all" href="/tienda?q=${encodeURIComponent(inp.value)}">Ver todos los resultados</a>`
      : `<a class="all" href="/cotizar">No lo encontramos. Pide una cotización →</a>`;
    box.classList.add('on');
  });
  inp.addEventListener('keydown', e => {
    const opts = $$('a', box); if (!opts.length) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + opts.length) % opts.length; opts.forEach((o, i) => o.classList.toggle('act', i === sel)); }
    if (e.key === 'Enter' && sel >= 0) { e.preventDefault(); location.href = opts[sel].href; }
  });
  document.addEventListener('click', e => { if (!e.target.closest('.hsearch')) box.classList.remove('on'); });
}

/* ---------- pie de página ---------- */
function pie() {
  const host = $('[data-footer]'); if (!host) return;
  host.outerHTML = `<footer class="foot"><div class="hz hz-abs" aria-hidden="true"></div><div class="wrap">
    <div class="foot-cta"><div><h2>El repuesto exacto para tu carro, <em>cotizado en menos de 5 minutos.</em></h2><p>Elige tu vehículo, compra en línea o pídenos una cotización. Te respondemos rápido y te lo llevamos el mismo día.</p></div>
      <div class="bt"><a class="btn btn-cian" href="${waLink()}" target="_blank" rel="noopener">Escríbenos por WhatsApp</a><a class="btn btn-out" href="/tienda">Ver la tienda</a></div></div>
    <div class="foot-g">
      <div><a href="/" class="lg" aria-label="Carsystem">${LOGO.abierto('dark')}</a><p class="desc">Repuestos para talleres y conductores en Medellín y Bello. Frenos, motor, suspensión, eléctrico, refrigeración y filtros.</p>
        <div class="soc">${redes()}</div>
        <div class="firma"><b>Atención de asesores</b><span>L–V 8:00–18:00 · SÁB 8:00–13:00</span></div></div>
      <div><h5>Comprar</h5><ul><li><a href="/tienda">Tienda</a></li><li><a href="/cotizar">Pedir cotización</a></li><li><a href="/seguimiento">Consulta tu pedido</a></li><li><a href="#" data-cart>Carrito</a></li><li><a href="/tienda?stock=1">Entrega inmediata</a></li></ul></div>
      <div><h5>Carsystem</h5><ul><li><a href="/nosotros">Nosotros</a></li><li><a href="/ayuda">Preguntas frecuentes</a></li><li><a href="/politicas#garantias">Garantías</a></li><li><a href="/politicas#datos">Tratamiento de datos</a></li><li><a href="/panel">Acceso equipo</a></li></ul></div>
      <div class="ct"><h5>Contacto</h5><b>${esc(CS.telefono)}</b><small>WhatsApp · lunes a sábado</small><b>${esc(CS.correo)}</b><small>Respondemos en horario hábil</small><b>${esc(CS.direccion)}</b><small><a class="link" href="/nosotros#visitanos">Cómo llegar</a></small></div>
    </div>
    <div class="foot-b"><span>© ${new Date().getFullYear()} Carsystem · Proyecto académico del Bootcamp Estud-IA / Esumer: Carsystem es un caso de estudio y los pagos son de prueba</span><span>Pago seguro con Wompi · modo de prueba · Carsystem no guarda datos de tarjetas · Las marcas de vehículos se usan solo para indicar compatibilidad.</span></div>
  </div></footer>`;
}

/* ---------- botón de WhatsApp ---------- */
function botonWA() {
  if ($('.wa-f') || document.body.dataset.nowa !== undefined) return;
  document.body.insertAdjacentHTML('beforeend', `<a class="wa-f" href="${waLink()}" target="_blank" rel="noopener" aria-label="Escríbenos por WhatsApp"><svg><use href="#i-wa"/></svg></a>`);
}
function partirPalabras(el) {
  let i = 0;
  const walk = n => [...n.childNodes].forEach(ch => {
    if (ch.nodeType === 3) {
      const frag = document.createDocumentFragment();
      ch.textContent.split(/(\s+)/).forEach(t => {
        if (!t) return;
        if (/^\s+$/.test(t)) frag.appendChild(document.createTextNode(t));
        else { const m = document.createElement('span'), sp = document.createElement('span'); m.className = 'wm'; sp.className = 'w'; sp.style.setProperty('--i', i++); sp.textContent = t; m.appendChild(sp); frag.appendChild(m); }
      });
      n.insertBefore(frag, ch); n.removeChild(ch);
    } else if (ch.nodeType === 1 && !ch.classList.contains('w') && !ch.classList.contains('wm')) walk(ch);
  });
  walk(el);
}
// agrupa las palabras por renglón: cada renglón sube un poco después del anterior (--l) y dentro del renglón van en cascada (--i)
function lineas(el) {
  let top = null, l = -1, i = 0;
  el.querySelectorAll('.wm').forEach(m => {
    const t = m.getBoundingClientRect().top;
    if (top === null || Math.abs(t - top) > 6) { top = t; l++; i = 0; }
    const w = m.firstElementChild; w.style.setProperty('--l', l); w.style.setProperty('--i', i++);
  });
}
function contar(el) {
  const fin = +el.dataset.count, desde = +(el.dataset.from || 0), t0 = performance.now();
  const paso = t => { const k = Math.min(1, (t - t0) / 1400), v = Math.round(desde + (fin - desde) * (1 - Math.pow(1 - k, 3))); el.textContent = el.dataset.plain !== undefined ? String(v) : v.toLocaleString('es-CO'); if (k < 1) requestAnimationFrame(paso); };
  requestAnimationFrame(paso);
}
// grano de película: se dibuja una sola vez como imagen pequeña (el filtro SVG se recalculaba en cada repintado)
(function () {
  try {
    let url = sessionStorage.getItem('cs_grano2');
    if (!url) {
      const n = 160, c = document.createElement('canvas'); c.width = c.height = n;
      const ctx = c.getContext('2d'), img = ctx.createImageData(n, n), d = img.data;
      // grano fino tipo película: grises alrededor del gris medio, que con "overlay" texturizan sin aclarar el fondo
      for (let i = 0; i < d.length; i += 4) { const g = 128 + (Math.random() + Math.random() - 1) * 70; d[i] = d[i + 1] = d[i + 2] = g; d[i + 3] = 255; }
      ctx.putImageData(img, 0, 0); url = c.toDataURL('image/png');
      sessionStorage.setItem('cs_grano2', url);
    }
    document.documentElement.style.setProperty('--grano', `url(${url})`);
  } catch (e) { /* si falla, queda el grano SVG de respaldo */ }
})();
// fotos de producto: aparecen con un fundido cuando terminan de cargar (o si fallan, para no dejar el hueco)
const _fotoOk = e => { const t = e.target; if (t.tagName === 'IMG' && t.closest('.ph')) t.classList.add('ok'); };
document.addEventListener('load', _fotoOk, true); document.addEventListener('error', _fotoOk, true);
function fotosListas() { document.querySelectorAll('.ph img:not(.ok)').forEach(i => { if (i.complete) i.classList.add('ok'); }); }
new MutationObserver(fotosListas).observe(document.documentElement, { childList: true, subtree: true });
const _io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(en => {
  if (!en.isIntersecting) return;
  if (en.target.hasAttribute('data-split')) lineas(en.target);
  en.target.classList.add('in');
  // terminada la cortina, la foto vuelve a su zoom normal al pasar el cursor
  if (en.target.classList.contains('im-rv')) setTimeout(() => en.target.classList.remove('im-rv'), 1900);
  if (en.target.dataset.count && !matchMedia('(prefers-reduced-motion: reduce)').matches) contar(en.target);
  _io.unobserve(en.target);
}), { threshold: .12, rootMargin: '0px 0px -40px 0px' }) : null;
function revelar(root = document) {
  // etiquetas pequeñas (eyebrow): también suben desde la máscara en lugar de solo aparecer
  $$('.eyebrow.rv', root).forEach(el => { el.classList.remove('rv'); el.setAttribute('data-split', ''); });
  $$('[data-split]', root).forEach(el => { if (!el.querySelector('.w')) partirPalabras(el); });
  // fotos con cortina: categorías del inicio y bloques con foto de Nosotros
  $$('.cat .im, .qn, .foto-v', root).forEach((el, i) => { if (el.dataset.imrv) return; el.dataset.imrv = 1; el.classList.add('im-rv'); if (!el.style.getPropertyValue('--i')) el.style.setProperty('--i', i % 4); });
  $$('.stagger', root).forEach(g => [...g.children].forEach((ch, i) => { ch.classList.add('rv'); ch.style.setProperty('--i', i); }));
  $$('.rv:not(.in),[data-split]:not(.in),.im-rv:not(.in),[data-count]', root).forEach(el => _io ? _io.observe(el) : el.classList.add('in'));
}
function iniciar(op = {}) { encabezado(op); pie(); botonWA(); $$('.page-top h1, .foot-cta h2').forEach(h => h.setAttribute('data-split', '')); revelar(); pintarBadge(); }
