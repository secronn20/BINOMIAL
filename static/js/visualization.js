let last = null, seq = 0;
const read = buildForm($('#form'), {onChange: load});
const mode = () => $('[name=mode]:checked').value;
async function load() {
  const state = read(), mine = ++seq;
  try {
    const r = await api('/api/visualize/' + state.distribution, state);
    if (mine !== seq) return;
    last = r; $('#error').innerHTML = '';
    distChart($('#chart'), r.chart, mode());
    $('#info').textContent = `Mean ${num(r.mean, 4)}, varians ${num(r.variance, 4)}. ${r.chart.note}`;
  } catch (e) { if (mine === seq) fail($('#error'), e); }
}
document.querySelectorAll('[name=mode]').forEach(x => x.onchange = () => last && distChart($('#chart'), last.chart, mode()));
$('#png').onclick = () => downloadChart($('#chart'), 'grafik-' + read().distribution);
load();
