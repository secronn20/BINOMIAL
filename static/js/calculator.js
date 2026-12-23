let savedId = null, seq = 0;
const read = buildForm($('#form'), {onChange: () => run(false)});

async function run(save) {
  const state = read(), mine = ++seq;
  savedId = null;
  try {
    const r = await api('/api/calculate/' + state.distribution, {...state, save});
    if (mine !== seq) return;
    savedId = r.id || null;
    $('#more').hidden = false;
    $('#result').innerHTML = `${tex(r.target)}<div class="big">${num(r.probability)}</div><div class="h5">${num(r.percent, 4)}%</div>
      <p>${esc(r.interpretation)}</p><p class="muted">Mean ${num(r.mean, 4)}, varians ${num(r.variance, 4)}, simpangan baku ${num(r.std, 4)}</p>
      <a class="btn btn-sm btn-outline-primary" href="${stateURL('/simulation', state)}">Simulasikan</a>
      ${savedId ? `<a class="btn btn-sm btn-success" href="/api/history/${savedId}/pdf">Ekspor PDF</a> <span class="text-success small">Tersimpan di riwayat</span>` : ''}`;
    distChart($('#chart'), r.chart);
    $('#note').textContent = r.chart.note;
    $('#formula').innerHTML = [r.formulas.general, r.formulas.substituted].map(tex).join('');
    $('#steps').innerHTML = stepsHTML(r.steps);
    $('#summary').textContent = 'Simpan perhitungan, lalu buat rangkuman.';
  } catch (e) {
    if (mine !== seq) return;
    fail($('#result'), e); $('#more').hidden = true;
  }
}
$('#save').onclick = () => run(true);
$('#png').onclick = () => downloadChart($('#chart'), 'grafik-' + read().distribution);
$('#ai').onclick = async () => {
  if (!savedId) await run(true);
  if (savedId) aiSummary(savedId, $('#summary'));
};
run(false);
