// ===== Canal (nicho) elegido en el Estudio =====
// Se recuerda en este navegador y viaja en cada petición a /api (cabecera X-Nicho): el Estudio responde con las ideas,
// los formatos, las piezas y la carpeta del Mac de ESE canal. Sin elegir nada, el canal por defecto (GTA).
const NICHO = (() => { try { return localStorage.getItem('pc-nicho') || ''; } catch (e) { return ''; } })();
(function () {
  const original = window.fetch.bind(window);
  window.fetch = (url, opts = {}) => {
    if (NICHO && typeof url === 'string' && url.startsWith('/api/')) {
      opts = {...opts, headers: {...(opts.headers || {}), 'X-Nicho': NICHO}};
    }
    return original(url, opts);
  };
})();
async function pintarSelectorNicho() {
  if (!window.PC_ESTUDIO || document.getElementById('selector-nicho')) return;
  let d;
  try { d = await (await fetch('/api/nichos')).json(); } catch (e) { return; }
  const sel = document.createElement('select');
  sel.id = 'selector-nicho'; sel.className = 'selector-nicho'; sel.setAttribute('aria-label', 'Canal');
  for (const n of d.nichos) {
    const o = document.createElement('option');
    o.value = n.id; o.textContent = `${n.icono} ${n.nombre}` + (n.activo ? '' : ' · pronto');
    o.disabled = !n.activo && n.id !== d.actual; o.selected = n.id === d.actual;
    sel.append(o);
  }
  sel.addEventListener('change', () => {
    try { localStorage.setItem('pc-nicho', sel.value); } catch (e) { /* sin almacenamiento: solo esta vez */ }
    location.reload();
  });
  const cab = document.querySelector('.main header .spacer');
  if (cab) cab.before(sel);
  const actual = d.nichos.find(n => n.id === d.actual);
  window.PC_CANALES = Object.fromEntries(d.nichos.map(n => [n.id, n]));
  if (actual) {   // cada canal con su color: cabecera, selector, menú activo y tarjetas
    document.documentElement.style.setProperty('--canal', actual.color);
    document.body.dataset.canal = actual.id;
    sel.style.borderColor = actual.color;
    const marca = document.querySelector('.marca-nombre'); if (marca) marca.style.color = actual.color;
  }
  const marca = document.querySelector('.marca-nombre');
  if (actual && marca && d.actual !== 'gta') {
    marca.textContent = actual.nombre;
    const sub = document.querySelector('.marca-sub'); if (sub) sub.textContent = 'Estudio';
    const chan = document.getElementById('chan'); if (chan) chan.textContent = `${actual.nombre} · Estudio`;
    const cuenta = document.getElementById('countdown'); if (cuenta) cuenta.hidden = true;   // la cuenta atrás es de GTA
    document.title = document.title.replace('Punto de Control', actual.nombre);
  }
}
window.addEventListener('estudio-listo', pintarSelectorNicho);
