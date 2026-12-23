/* Sampel acak dibuat backend (NumPy); halaman ini membukanya bertahap. */
let data = null, shown = 0, timer = null, acc, hist, conv, token = 0;
const read = buildForm($('#form'), {onChange: reset});
const preset = $('#preset'), custom = $('#custom');
preset.onchange = () => { custom.hidden = preset.value !== ''; reset(); };
custom.oninput = $('#seed').oninput = () => reset();

function stop() { clearInterval(timer); timer = null; $('#pause').disabled = true; }
function reset() {
  token++; stop(); data = null; shown = 0;
  $('#start').textContent = 'Start'; $('#bar').style.width = '0';
  $('#stats').innerHTML = $('#trial').innerHTML = '';
  $('#status').textContent = 'Tekan Start untuk menjalankan, atau Step untuk satu percobaan.';
  Object.values(charts).forEach(c => c.destroy()); hist = conv = null;
}
async function prepare() {
  const state = read(), mine = ++token;
  loading($('#status'));
  const r = await api('/api/simulation/' + state.distribution, {...state, count: preset.value || custom.value, seed: $('#seed').value});
  if (mine !== token) return false;
  data = r; shown = 0;
  acc = {sum: 0, sq: 0, hit: 0, conv: [], freq: null};
  const c = r.chart;
  if (r.category === 'discrete') {
    acc.freq = new Array(c.x.length).fill(0);
    hist = draw($('#hist'), {data: {labels: c.x, datasets: [
      {type: 'bar', label: 'Empiris', data: [...acc.freq], backgroundColor: '#06B6D4', order: 2},
      {type: 'line', label: 'Teoretis', data: c.y, borderColor: '#14213D', backgroundColor: '#14213D', showLine: false, pointRadius: 4, pointStyle: 'rectRot'}]},
      options: {responsive: true, maintainAspectRatio: false, animation: false, scales: {x: axis('x'), y: axis('Frekuensi relatif', {beginAtZero: true})}}});
  } else {
    // histogram kepadatan: 30 kelas pada rentang sumbu grafik teoretis
    const lo = r.distribution === 'uniform' ? r.parameters.a : c.x[0];
    const hi = r.distribution === 'uniform' ? r.parameters.b : c.x.at(-1);
    const n = 30, w = (hi - lo) / n;
    acc.lo = lo; acc.w = w; acc.freq = new Array(n).fill(0);
    hist = draw($('#hist'), {type: 'line', data: {datasets: [
      {label: 'Kurva teoretis', data: c.x.map((x, i) => ({x, y: c.y[i]})), borderColor: '#14213D', pointRadius: 0, borderWidth: 2},
      {label: 'Histogram simulasi', data: [], borderColor: '#06B6D4', backgroundColor: 'rgba(6,182,212,.35)', fill: 'origin', stepped: true, pointRadius: 0, borderWidth: 1}]},
      options: {responsive: true, maintainAspectRatio: false, animation: false, scales: {x: {type: 'linear', min: c.x[0], max: c.x.at(-1), ...axis('x')}, y: axis('Kepadatan', {beginAtZero: true})}}});
  }
  conv = draw($('#conv'), {type: 'line', data: {datasets: [
    {label: 'Simulasi', data: [], borderColor: '#06B6D4', pointRadius: 0, borderWidth: 2},
    {label: 'Teoretis', data: [{x: 1, y: r.theoretical}, {x: r.count, y: r.theoretical}], borderColor: '#14213D', borderDash: [6, 4], pointRadius: 0}]},
    options: {responsive: true, maintainAspectRatio: false, animation: false, scales: {x: {type: 'linear', min: 1, max: Math.max(2, r.count), ...axis('Percobaan ke-')}, y: axis('Peluang', {min: 0, suggestedMax: Math.min(1, r.theoretical * 1.6 + 0.05)})}}});
  return true;
}
function advance(k) {
  const end = Math.min(data.count, shown + k), every = Math.max(1, Math.floor(data.count / 400));
  for (; shown < end; shown++) {
    const v = data.samples[shown];
    acc.sum += v; acc.sq += v * v; acc.hit += data.hits[shown];
    if (data.category === 'discrete') { const i = v - data.chart.x[0]; if (i >= 0 && i < acc.freq.length) acc.freq[i]++; }
    else {
      let i = Math.floor((v - acc.lo) / acc.w);
      if (i === acc.freq.length && v <= acc.lo + acc.w * i + 1e-9) i--;
      if (i >= 0 && i < acc.freq.length) acc.freq[i]++;
    }
    if (shown < 100 || (shown + 1) % every === 0 || shown + 1 === data.count) acc.conv.push({x: shown + 1, y: acc.hit / (shown + 1)});
  }
  update();
}
function update() {
  const n = shown, mean = acc.sum / n, variance = Math.max(0, acc.sq / n - mean * mean), emp = acc.hit / n;
  if (data.category === 'discrete') hist.data.datasets[0].data = acc.freq.map(f => f / n);
  else {
    const pts = acc.freq.map((f, i) => ({x: acc.lo + i * acc.w, y: f / (n * acc.w)}));
    pts.push({x: acc.lo + acc.freq.length * acc.w, y: pts.at(-1).y});
    hist.data.datasets[1].data = pts;
  }
  conv.data.datasets[0].data = acc.conv;
  hist.update(); conv.update();
  $('#bar').style.width = (100 * n / data.count) + '%';
  $('#status').textContent = `${n.toLocaleString('id-ID')} dari ${data.count.toLocaleString('id-ID')} percobaan (seed ${data.seed})`;
  const rows = [['Percobaan', n], ['Rata-rata simulasi', num(mean, 4), num(data.theory_mean, 4)], ['Varians empiris', num(variance, 4), num(data.theory_variance, 4)],
    ['Simpangan baku empiris', num(Math.sqrt(variance), 4), num(Math.sqrt(data.theory_variance), 4)]];
  $('#stats').innerHTML = `${tex(data.target)}<div class="row text-center my-2">
    <div class="col-4"><div class="h4 mb-0">${data.theoretical.toFixed(4)}</div><span class="muted">Teoretis</span></div>
    <div class="col-4"><div class="h4 mb-0">${emp.toFixed(4)}</div><span class="muted">Simulasi</span></div>
    <div class="col-4"><div class="h4 mb-0">${Math.abs(emp - data.theoretical).toFixed(4)}</div><span class="muted">Selisih</span></div></div>
    <table class="table table-sm mb-0"><tr><th></th><th>Simulasi</th><th>Teori</th></tr>${rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2] ?? ''}</td></tr>`).join('')}</table>`;
  illustrate();
  if (n >= data.count) { stop(); $('#start').textContent = 'Jalankan ulang'; }
}
/* Ilustrasi percobaan terakhir. Urutan hasil diacak bersyarat pada nilai sampel x. */
function illustrate() {
  const v = data.samples[shown - 1], p = data.parameters, el = $('#trial');
  const balls = a => a.map(ok => `<span class="ball ${ok ? 'ok' : ''}">${ok ? '✓' : '×'}</span>`).join('');
  const order = (total, wins) => { const a = Array.from({length: total}, (_, i) => i < wins); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const recent = data.samples.slice(Math.max(0, shown - 20), shown).map(x => num(x, 3)).join(', ');
  let visual = '';
  if (data.distribution === 'binomial' && p.n <= 60) visual = balls(order(p.n, v));
  if (data.distribution === 'hypergeometric' && p.n <= 60) visual = `<div class="muted">Sampel diambil tanpa pengembalian; populasi tersisa ${p.N - p.n}</div>` + balls(order(p.n, v));
  if (data.distribution === 'geometric') visual = v <= 60 ? balls(Array.from({length: v}, (_, i) => i === v - 1)) : `<div>${v - 1} kegagalan sebelum berhasil</div>`;
  el.innerHTML = `<strong>Percobaan ${shown}: X = ${num(v, 4)}</strong><div>${visual}</div><div class="muted">20 hasil terakhir: ${recent}</div>`;
}
function play() {
  const batch = Math.max(1, Math.ceil(data.count / 150));
  $('#pause').disabled = false; $('#pause').textContent = 'Pause';
  timer = setInterval(() => advance(batch), 60);
}
async function ensure() {
  if (data && shown < data.count) return true;
  return prepare();
}
$('#start').onclick = async () => {
  if (timer) return;
  try { if (data && shown >= data.count) data = null; if (await ensure()) play(); } catch (e) { fail($('#status'), e); }
};
$('#pause').onclick = () => {
  if (timer) { clearInterval(timer); timer = null; $('#pause').textContent = 'Resume'; } else play();
};
$('#step').onclick = async () => {
  if (timer) { clearInterval(timer); timer = null; $('#pause').textContent = 'Resume'; }
  try { if (await ensure()) { advance(1); $('#pause').disabled = shown >= data.count; $('#pause').textContent = 'Resume'; } } catch (e) { fail($('#status'), e); }
};
$('#reset').onclick = reset;
