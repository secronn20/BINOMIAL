const params = () => new URLSearchParams({q: $('#q').value, distribution: $('#f').value});
let timer, openId = null;
async function load() {
  $('#csv').href = '/api/history/export.csv?' + params();
  const rows = await api('/api/history?' + params());
  $('#rows').innerHTML = rows.map(r => `<tr><td>${new Date(r.created_at).toLocaleString('id-ID')}</td><td>${esc(r.name)}<div class="muted">${esc(Object.entries(r.parameters).map(([k, v]) => k + '=' + v).join(', '))}</div></td><td>${num(r.result)}</td>
    <td class="text-nowrap"><button class="btn btn-sm btn-outline-primary" data-open="${r.id}">Detail</button> <a class="btn btn-sm btn-outline-success" href="/api/history/${r.id}/pdf">PDF</a> <button class="btn btn-sm btn-outline-danger" data-del="${r.id}">Hapus</button></td></tr>`).join('')
    || '<tr><td colspan="4" class="muted">Tidak ada riwayat. <a href="/calculator">Buat perhitungan</a>.</td></tr>';
}
async function show(id) {
  const box = $('#detail'); openId = id; loading(box);
  try {
    const r = await api('/api/history/' + id);
    box.innerHTML = `<div class="panel"><h2>Detail #${r.id}: ${esc(r.name)}</h2><div class="chartbox"><canvas id="chart"></canvas></div>${stepsHTML(r.steps)}
      ${r.simulation ? `<p>Simulasi terakhir (${r.simulation.count} percobaan): ${r.simulation.empirical.toFixed(6)}, teoretis ${r.simulation.theoretical.toFixed(6)}.</p>` : ''}
      <h3>Rangkuman AI</h3><div id="summary" class="pre">${esc(r.summary || 'Belum dibuat.')}</div>
      <button class="btn btn-sm btn-outline-primary mt-2" id="ai">Generate AI Summary</button></div>`;
    distChart($('#chart'), r.chart); $('#ai').onclick = () => aiSummary(r.id, $('#summary'));
    box.scrollIntoView({behavior: 'smooth'});
  } catch (e) { fail(box, e); }
}
$('#rows').onclick = async e => {
  const {open, del} = e.target.dataset;
  if (open) show(+open);
  if (del && confirm('Hapus riwayat ini?')) {
    await api('/api/history/' + del, null, 'DELETE');
    if (openId === +del) $('#detail').innerHTML = '';
    load();
  }
};
$('#q').oninput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
$('#f').onchange = load;
load();
const initial = new URLSearchParams(location.search).get('open');
if (initial) show(+initial);
