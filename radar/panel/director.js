// ===== Director de contenido: plan del día en «Inicio › Hoy» (solo con el Estudio) =====
// Qué crear hoy entre todos los canales y por qué, con la puntuación desglosada. Rico aprueba; nada se publica solo.
async function pintarPlanDia() {
  const caja = document.getElementById('plan-dia');
  if (!caja || !window.PC_ESTUDIO) return;
  let d;
  try { d = await api('/api/plan-dia'); } catch (e) {
    caja.replaceChildren(el('div', {class: 'card'}, el('h2', {text: 'Plan del día'}), el('div', {class: 'bad', text: 'No se pudo calcular el plan: ' + e.message})));
    return;
  }
  const barra = (k, v) => el('div', {class: 'desglose-fila'},
    el('span', {class: 'am', text: d.nombres[k] || k}),
    el('span', {class: 'desglose-barra'}, el('span', {class: v < 0 ? 'neg' : 'pos', style: `width:${Math.min(100, Math.abs(v) * 4)}%`})),
    el('span', {class: 'am', text: (v > 0 ? '+' : '') + v}));
  const canal = id => d.canales.find(c => c.id === id) || {nombre: id, color: '#A1A1AA', icono: '•'};
  const chip = (c, txt) => el('span', {class: 'chip-canal', style: `background:${c.color}`, text: `${c.icono} ${txt || c.nombre}`});
  const tarjeta = (i, k) => {
    const fu = i.fuente || {};
    return el('div', {class: 'fab-idea plan-idea', style: `--c:${canal(i.nicho).color}`},
      el('div', {class: 'badges'},
        chip(canal(i.nicho), `${k + 1}. ${canal(i.nicho).nombre}`),
        el('span', {class: 'b ' + (i.puntuacion >= 75 ? 's-good' : 's-warn'), text: `${i.puntuacion} / 100`}),
        el('span', {class: 'b ' + (i.riesgo === 'alto' ? 's-bad' : 's-info'), text: `riesgo ${i.riesgo}`}),
        i.en_estudio ? el('span', {class: 'b s-good', text: `Ya en el Estudio · pieza ${i.en_estudio}`}) : null),
      el('div', {class: 'vt', text: i.titulo}),
      i.angulo ? el('div', {class: 'am', text: 'Ángulo: ' + i.angulo}) : null,
      (i.ganchos || []).length ? el('div', {class: 'am', text: 'Ganchos: «' + i.ganchos.join('» · «') + '»'}) : null,
      el('div', {class: 'am', text: `${i.variante_nombre || i.variante} · ${i.duracion} s · ${(i.plataformas || []).join(', ') || 'solo su canal de YouTube'} · esfuerzo ${i.esfuerzo}`}),
      el('div', {class: 'am', text: 'Por qué ahora: ' + i.por_que}),
      fu.url && safeUrl(fu.url) ? el('a', {class: 'am', href: safeUrl(fu.url), target: '_blank', rel: 'noopener', text: `Fuente: ${fu.titulo || fu.url} (${i.fecha}) ↗`}) : null,
      el('details', {}, el('summary', {text: 'Desglose de la puntuación y controles'}),
        ...Object.entries(i.desglose).map(([k2, v]) => barra(k2, v)),
        el('div', {class: 'am', text: 'Controles: ' + (i.controles || []).join(' · ')})),
      el('div', {class: 'row'},
        i.en_estudio ? boton('Ver en producción', async () => { location.hash = '#/crear/produccion'; }, true)
          : boton('Crear este short', async () => {
              const r = await api('/api/plan-dia/crear', {idea_id: i.id});
              if (r.aviso_variedad) alert(r.aviso_variedad);
              alert(`Pieza ${r.id} creada en ${(d.canales.find(c => c.id === i.nicho) || {}).nombre}. Elige ese canal arriba para verla en Crear › En producción.`);
              await pintarPlanDia(); }, true),
        boton('Descartar…', async () => { const m = prompt('¿Por qué la descartas? (entrena al Director)');
          if (m) { await api('/api/descartar-idea', {idea_id: i.id, motivo: m}); await pintarPlanDia(); } })));
  };
  caja.replaceChildren(el('div', {class: 'card'},
    el('h2', {text: `Plan del día · ${d.fecha}`}),
    el('p', {class: 'am', text: 'El Director de contenido elige entre todos los canales activos. Tú apruebas; nada se publica sin ti.'}),
    ...d.alertas.map(a => el('div', {class: 'aviso-calidad', text: '⚠ ' + a})),
    el('div', {class: 'canales-grid'}, ...d.canales.map(c => el('div', {class: 'canal-tarjeta', style: `--c:${c.color}`},
      el('div', {class: 'ico', text: c.icono}), el('div', {class: 'nom', text: c.nombre}),
      el('div', {class: 'am', text: c.modo}), el('div', {class: 'am', text: `riesgo ${c.riesgo}`}),
      el('div', {class: 'am', text: c.dias_sin_pieza == null ? 'sin piezas aún' : `${c.dias_sin_pieza} días sin pieza`})))),
    ...(d.ideas.length ? d.ideas.map(tarjeta) : [el('div', {class: 'empty', text: 'Hoy no hay ideas con fuente y fecha. Añade actualidad a la agenda de un canal.'})]),
    el('details', {}, el('summary', {text: `Plan de la semana`}),
      ...d.semana.map(x => el('div', {class: 'am', text: `${x.fecha}: ${x.canales.join(' · ') || '—'}`}))),
    el('details', {}, el('summary', {text: `Ideas descartadas y por qué (${d.descartadas.length})`}),
      ...d.descartadas.map(x => el('div', {class: 'am', text: `${x.puntuacion} · ${x.titulo} — ${x.motivo}`})))));
}
window.addEventListener('estudio-listo', pintarPlanDia);
