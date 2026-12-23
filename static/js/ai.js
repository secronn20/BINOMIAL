const log = [];
const EXAMPLES = ['Apa perbedaan distribusi diskrit dan kontinu?', 'Kapan distribusi Poisson digunakan?', 'Mengapa menggunakan distribusi Normal?',
  'Bagaimana cara membaca grafik?', 'Mengapa hasil simulasi berbeda dengan teori?'];
$('#examples').innerHTML = EXAMPLES.map(e => `<button class="btn btn-sm btn-outline-secondary">${e}</button>`).join('');
$('#examples').onclick = e => { if (e.target.matches('button')) $('#q').value = e.target.textContent; };
const bubble = (text, me) => { const d = document.createElement('div'); d.className = 'bubble' + (me ? ' me' : ''); d.textContent = text; $('#chat').append(d); return d; };
$('#ask').onclick = async () => {
  const question = $('#q').value.trim();
  if (question.length < 3) return $('#q').focus();
  bubble(question, true); const reply = bubble('Sedang menjawab…'); $('#ask').disabled = true;
  try {
    const r = await api('/api/ai/explanation', {question, history: log});
    reply.textContent = r.answer; log.push({role: 'user', content: question}, {role: 'assistant', content: r.answer}); $('#q').value = '';
  } catch (e) { reply.textContent = e.message; }
  $('#ask').disabled = false;
};
api('/api/history').then(rows => {
  $('#calc').innerHTML = rows.map(r => `<option value="${r.id}">#${r.id} ${esc(r.name)}, hasil ${num(r.result, 4)}</option>`).join('') || '<option value="">Belum ada perhitungan tersimpan</option>';
});
$('#sum').onclick = () => { const id = +$('#calc').value; if (id) aiSummary(id, $('#summary')); };
