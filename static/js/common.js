const $ = (s, el = document) => el.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num = (v, d = 6) => v === null || v === undefined ? '-' : (v !== 0 && Math.abs(v) < 1e-4) ? v.toExponential(4) : String(+v.toFixed(d));
lucide.createIcons();
$('#menu').onclick = e => { e.stopPropagation(); document.body.classList.toggle('open'); };
document.addEventListener('click', e => { if (!e.target.closest('.side')) document.body.classList.remove('open'); });

async function api(url, body, method) {
  const opt = body ? {method: method || 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {method: method || 'GET'};
  const res = await fetch(url, opt);
  const data = await res.json().catch(() => ({error: 'Balasan server tidak terbaca.'}));
  if (!res.ok) throw new Error(data.error || 'Permintaan gagal.');
  return data;
}
const loading = el => el.innerHTML = '<span class="spin" role="status" aria-label="Memuat"></span>';
const fail = (el, e) => el.innerHTML = `<div class="alert alert-danger mb-0">${esc(e.message)}</div>`;
const tex = latex => `<div class="math">${katex.renderToString(latex, {displayMode: false, throwOnError: false})}</div>`;

function stepsHTML(steps) {
  return '<ol class="steps">' + steps.map(s => `<li><h3>${esc(s.title)}</h3>${(s.latex || []).map(tex).join('')}${s.text ? `<p class="mb-0 ${s.title === 'Proses' ? 'muted' : ''}">${esc(s.text)}</p>` : ''}</li>`).join('') + '</ol>';
}

/* ---- form dinamis distribusi + jenis peluang ---- */
const TYPES = {
  discrete: {eq: 'P(X = x)', lt: 'P(X < x)', le: 'P(X ≤ x)', gt: 'P(X > x)', ge: 'P(X ≥ x)', between: 'P(a ≤ X ≤ b)'},
  continuous: {le: 'P(X ≤ x)', ge: 'P(X ≥ x)', between: 'P(a ≤ X ≤ b)'}
};
const QUERY_DEFAULTS = {binomial: [2, 1, 4], hypergeometric: [3, 1, 4], geometric: [3, 2, 6], poisson: [2, 2, 6],
  normal: [80, 60, 80], uniform: [4, 2, 7], gamma: [6, 2, 8], beta: [0.3, 0.2, 0.5]};

function buildForm(root, {initial, withQuery = true, onChange} = {}) {
  root.innerHTML = `<label class="form-label">Distribusi</label><select class="form-select mb-3" data-dist>${['discrete', 'continuous'].map(c =>
    `<optgroup label="${c === 'discrete' ? 'Diskrit' : 'Kontinu'}">${Object.values(DIST).filter(d => d.category === c).map(d => `<option value="${d.id}">${d.name}</option>`).join('')}</optgroup>`).join('')}</select>
    <div data-params></div><div data-query></div>`;
  const select = $('[data-dist]', root);
  const url = new URLSearchParams(location.search);
  let preset = initial;
  if (!preset && url.get('s')) { try { preset = JSON.parse(url.get('s')); } catch {} }
  select.value = preset?.distribution || (DIST[url.get('dist')] ? url.get('dist') : 'binomial');
  const field = (name, label, value, step = 'any') =>
    `<div class="col"><label class="form-label small">${esc(label)}</label><input class="form-control" type="number" inputmode="decimal" name="${name}" value="${value}" step="${step}"></div>`;

  function renderQuery(type, q) {
    const d = DIST[select.value], def = QUERY_DEFAULTS[d.id];
    $('[data-values]', root).innerHTML = type === 'between'
      ? field('lower', 'Batas bawah (a)', q?.lower ?? def[1]) + field('upper', 'Batas atas (b)', q?.upper ?? def[2])
      : field('x', 'Nilai x', q?.x ?? def[0]);
  }
  function render(p, q) {
    const d = DIST[select.value];
    $('[data-params]', root).innerHTML = d.params.map(s =>
      `<div class="row mb-2">${field(s.key, s.label, p?.[s.key] ?? s.default, s.integer ? 1 : 'any')}</div>`).join('');
    if (!withQuery) return;
    $('[data-query]', root).innerHTML = `<label class="form-label mt-2">Peluang yang dihitung</label><select class="form-select mb-2" data-type>${Object.entries(TYPES[d.category]).map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select><div class="row" data-values></div>`;
    const t = $('[data-type]', root);
    if (q?.type) t.value = q.type;
    renderQuery(t.value, q);
    t.onchange = () => renderQuery(t.value);
  }
  const read = () => {
    const d = DIST[select.value];
    const val = n => $(`[name="${n}"]`, root)?.value;
    const out = {distribution: d.id, parameters: Object.fromEntries(d.params.map(s => [s.key, val(s.key)]))};
    if (withQuery) {
      const type = $('[data-type]', root).value;
      out.query = type === 'between' ? {type, lower: val('lower'), upper: val('upper')} : {type, x: val('x')};
    }
    return out;
  };
  let timer;
  const changed = () => { clearTimeout(timer); timer = setTimeout(() => onChange?.(read()), 300); };
  select.onchange = () => { render(); changed(); };
  root.addEventListener('input', changed);
  root.addEventListener('change', e => { if (e.target.matches('[data-type]')) changed(); });
  render(preset?.parameters, preset?.query);
  return read;
}
const stateURL = (page, s) => `${page}?s=${encodeURIComponent(JSON.stringify(s))}`;

/* ---- grafik ---- */
const extrasPlugin = {
  id: 'extras',
  afterDatasetsDraw(chart, _, opt) {
    const {ctx, chartArea: a, scales} = chart;
    ctx.save(); ctx.font = '11px Plex, sans-serif'; ctx.textAlign = 'center';
    (opt.markers || []).forEach((m, i) => {
      const x = scales.x.getPixelForValue(m.x);
      if (x < a.left || x > a.right) return;
      ctx.strokeStyle = ctx.fillStyle = m.label === 'mean' ? '#14213D' : '#2563EB';
      ctx.setLineDash(m.label === 'mean' ? [5, 4] : []);
      ctx.beginPath(); ctx.moveTo(x, a.top + 14); ctx.lineTo(x, a.bottom); ctx.stroke();
      ctx.fillText(m.label, Math.min(Math.max(x, a.left + 30), a.right - 30), a.top + 10 + (i % 2) * 12);
    });
    if (opt.barLabels) {
      const meta = chart.getDatasetMeta(0), data = chart.data.datasets[0].data;
      const picked = opt.selected.filter(Boolean).length;
      ctx.fillStyle = '#1E293B';
      meta.data.forEach((bar, i) => {
        if (data.length <= 12 || (opt.selected[i] && picked <= 6)) ctx.fillText((+data[i]).toFixed(3), bar.x, bar.y - 4);
      });
    }
    ctx.restore();
  }
};
Chart.register(extrasPlugin);
Chart.defaults.font.family = 'Plex, sans-serif';
const charts = {};
function draw(canvas, config) {
  charts[canvas.id]?.destroy();
  return charts[canvas.id] = new Chart(canvas, config);
}
const axis = (text, more = {}) => ({title: {display: true, text}, ...more});

function distChart(canvas, c, mode = 'density') {
  const cdf = mode === 'cdf';
  const base = {responsive: true, maintainAspectRatio: false, animation: {duration: 250}};
  if (c.kind === 'discrete') return draw(canvas, {type: 'bar', data: {labels: c.x, datasets: [{label: cdf ? 'F(x)' : 'P(X = x)',
    data: cdf ? c.cdf : c.y, backgroundColor: c.selected.map(s => s ? '#06B6D4' : '#A9BCEB')}]},
    options: {...base, layout: {padding: {top: 14}}, scales: {x: axis('x'), y: axis(cdf ? 'P(X ≤ x)' : 'Peluang', {beginAtZero: true})},
      plugins: {extras: {barLabels: !cdf, selected: c.selected},
        legend: {labels: {generateLabels: () => [{text: 'Dipilih', fillStyle: '#06B6D4'}, {text: 'Lainnya', fillStyle: '#A9BCEB'}]}, onClick: null}}}});
  const pts = ys => c.x.map((x, i) => ({x, y: ys[i]}));
  const sets = [{label: cdf ? 'CDF F(x)' : 'PDF f(x)', data: pts(cdf ? c.cdf : c.y), borderColor: '#2563EB', pointRadius: 0, borderWidth: 2}];
  if (!cdf && c.selected.some(Boolean)) sets.push({label: 'Area peluang', data: pts(c.y.map((v, i) => c.selected[i] ? v : null)),
    backgroundColor: 'rgba(6,182,212,.35)', borderWidth: 0, pointRadius: 0, fill: 'origin'});
  return draw(canvas, {type: 'line', data: {datasets: sets}, options: {...base, interaction: {mode: 'nearest', axis: 'x', intersect: false},
    scales: {x: {type: 'linear', min: c.x[0], max: c.x.at(-1), ...axis('x')}, y: axis(cdf ? 'F(x)' : 'Kepadatan', {beginAtZero: true})},
    plugins: {extras: {markers: c.markers}}}});
}
function downloadChart(canvas, name) {
  const out = document.createElement('canvas'); out.width = canvas.width; out.height = canvas.height;
  const g = out.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, out.width, out.height); g.drawImage(canvas, 0, 0);
  const a = document.createElement('a'); a.href = out.toDataURL('image/png'); a.download = name + '.png'; a.click();
}

async function aiSummary(id, target) {
  loading(target);
  try { const r = await api('/api/ai/summary', {calculation_id: id}); target.innerHTML = `<div class="pre">${esc(r.summary)}</div>`; }
  catch (e) { fail(target, e); }
}
