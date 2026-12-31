const base = localStorage.getItem('visionBase') || 'http://127.0.0.1:8000';
const log = document.getElementById('log');
fetch(base + '/health').then(r => r.json())
  .then(d => document.getElementById('health').textContent = 'Brain: ' + JSON.stringify(d))
  .catch(() => document.getElementById('health').textContent = 'Brain offline: run python -m vision --serve');
document.getElementById('chat').onsubmit = async e => {
  e.preventDefault();
  const msg = document.getElementById('msg').value;
  log.innerHTML += `<div><b>You:</b> ${msg}</div>`;
  const r = await fetch(base + '/v1/chat/completions', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({model:'vision', messages:[{role:'user', content:msg}]})});
  const d = await r.json();
  log.innerHTML += `<div><b>Vision:</b> ${d.choices?.[0]?.message?.content || 'No reply'}</div>`;
};
