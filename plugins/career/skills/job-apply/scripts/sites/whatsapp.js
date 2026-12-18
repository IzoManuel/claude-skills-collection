window.__waJobRe = /\b(vacanc|hiring|we.?re hiring|job|jobs|position|opening|recruit|apply|application|deadline|career|internship|graduate trainee|developer|engineer|devops|software|programmer|ict|it officer|it support|data analyst|full.?stack|backend|frontend|remote role)/i;

window.__waIso = pre => {
  const m = (pre || '').match(/\[(\d{1,2}):(\d{2})(?:\s*([AaPp][Mm]))?,\s*(\d{1,2})\/(\d{1,2})\/(\d{4})\]/);
  if (!m) return '';
  const order = (window.__waDateOrder || 'dmy');
  const [a, b] = [m[4], m[5]].map(Number);
  const [d, mo] = order === 'mdy' ? [b, a] : [a, b];
  return `${m[6]}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
};

window.__waRows = () => {
  const vis = e => e && e.offsetParent !== null;
  const ch = document.querySelector('[aria-label="Channel list"]');
  const grid = vis(ch) ? ch : document.querySelector('[aria-label="Chat list"][role=grid]');
  if (!grid) return [];
  const rows = [...grid.querySelectorAll('[role=row],[role=listitem],[role=button]')];
  const seen = new Set();
  const out = [];
  for (const r of rows) {
    const t = r.querySelector('span[title]');
    const name = t ? t.getAttribute('title') : (r.innerText.split('\n')[0] || '').trim();
    if (!name || seen.has(name)) continue;
    seen.add(name);
    const unread = (r.innerText.match(/(\d+) unread message/) || (r.getAttribute('aria-label') || '').match(/(\d+) unread/) || [])[1] || '';
    const lines = r.innerText.split('\n').map(s => s.trim()).filter(Boolean);
    const when = lines.find(s => /^(\d{1,2}:\d{2}|Yesterday|Today|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|\d{1,2}\/\d{1,2}\/\d{4})$/.test(s)) || '';
    out.push([out.length, name, when, unread].join('|'));
  }
  return out;
};

window.__waList = () => {
  window.__wa = window.__waRows().join('\n');
  return window.__wa.slice(0, 950);
};

window.__waDirectory = () => {
  const rows = [...document.querySelectorAll('span,div')].filter(e => e.children.length === 0 && /^[\d.,]+[KM]? followers$/.test((e.innerText || '').trim()));
  const out = rows.map((f, i) => {
    let el = f;
    for (let k = 0; k < 8 && el; k++) { el = el.parentElement; if (el && el.getAttribute('role') === 'button') break; }
    const L = (el ? el.innerText : '').split('\n').map(s => s.trim()).filter(s => s && !/^\d+$/.test(s));
    if ((!L.includes('Follow') && !L.includes('Following')) || L.length > 4) return null;
    return [i, L[0], f.innerText.trim().replace(' followers', ''), L.includes('Following') ? 'FOLLOWING' : ''].join('|');
  }).filter(Boolean);
  window.__wa = out.join('\n');
  return window.__wa.slice(0, 950);
};

window.__waOpen = name => {
  const leaf = [...document.querySelectorAll('span[title]')].find(e => e.getAttribute('title') === name)
    || [...document.querySelectorAll('span,div')].find(e => e.children.length === 0 && (e.innerText || '').trim() === name);
  if (!leaf) return 'NOT FOUND: ' + name;
  leaf.scrollIntoView({ block: 'center' });
  for (const t of ['mousedown', 'mouseup', 'click']) leaf.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
  return 'OPENED: ' + name;
};

window.__waPane = () => {
  const any = document.querySelector('#main [data-pre-plain-text]') || document.querySelector('#main [role=row]');
  let el = any;
  while (el && el !== document.body) {
    const s = getComputedStyle(el);
    if (/(auto|scroll)/.test(s.overflowY) && el.scrollHeight > el.clientHeight) return el;
    el = el.parentElement;
  }
  return null;
};

window.__waScroll = async dir => {
  const p = window.__waPane();
  if (!p) return 'NO PANE';
  if (dir === 'bottom') {
    const b = document.querySelector('#main [aria-label="Scroll to bottom"]');
    if (b) b.click();
    p.scrollTop = p.scrollHeight;
  } else {
    p.scrollTop = Math.max(0, p.scrollTop - p.clientHeight * 0.9);
  }
  await new Promise(r => setTimeout(r, 1800));
  return 'OK ' + dir;
};

window.__waCollect = () => {
  window.__waMsgs = window.__waMsgs || new Map();
  const chat = (document.querySelector('#main header span[title], #main header span[dir=auto]') || {}).innerText || '';
  for (const n of document.querySelectorAll('#main [data-pre-plain-text]')) {
    const pre = n.getAttribute('data-pre-plain-text');
    if (!/^\[/.test(pre || '') || (n.parentElement && n.parentElement.closest('[data-pre-plain-text]'))) continue;
    const body = (n.querySelector('.selectable-text') || n).innerText.replace(/\s+/g, ' ').trim();
    const links = [...n.querySelectorAll('a[href]')].map(a => a.href).filter(h => !/web\.whatsapp\.com|wa\.me\/settings/.test(h));
    const key = pre + body.slice(0, 60);
    if (!body || window.__waMsgs.has(key)) continue;
    window.__waMsgs.set(key, { chat, date: window.__waIso(pre), body, links: [...new Set(links)] });
  }
  return window.__waMsgs.size;
};

window.__waReset = () => { window.__waMsgs = new Map(); return 'reset'; };

window.__waOldest = () => {
  const ds = [...(window.__waMsgs || new Map()).values()].map(m => m.date).filter(Boolean).sort();
  return ds[0] || '';
};

window.__waJobs = since => {
  const rows = [...(window.__waMsgs || new Map()).values()]
    .filter(m => (!since || !m.date || m.date >= since) && window.__waJobRe.test(m.body))
    .sort((a, b) => (a.date < b.date ? 1 : -1));
  window.__wa = rows.map((m, i) => [i, m.date, m.chat, m.body.slice(0, 260), m.links.slice(0, 2).join(' ')].join('|')).join('\n');
  return rows.length + ' job-like posts | ' + window.__wa.length + ' chars\n' + window.__wa.slice(0, 900);
};

window.__waAll = window.__waAll || [];

window.__waUp = async (since, n = 8) => {
  let i = 0;
  for (; i < n; i++) { await window.__waScroll('up'); window.__waCollect(); if (window.__waOldest() && window.__waOldest() < since) break; }
  return window.__waMsgs.size + ' posts, oldest ' + window.__waOldest() + ', scrolls ' + i;
};

window.__waFinish = since => {
  const msgs = [...window.__waMsgs.values()].filter(m => !m.date || m.date >= since);
  const jobs = msgs.filter(m => window.__waJobRe.test(m.body));
  const seen = new Set(window.__waAll.map(m => m.body.slice(0, 120)));
  jobs.forEach(m => { const k = m.body.slice(0, 120); if (!seen.has(k)) { seen.add(k); window.__waAll.push(m); } });
  return msgs.length + ' posts since ' + since + ', ' + jobs.length + ' job-like; kept ' + window.__waAll.length;
};

window.__waSweep = async (name, since, n = 8) => {
  const r = window.__waOpen(name);
  if (r.startsWith('NOT')) return r;
  await new Promise(x => setTimeout(x, 4000));
  window.__waReset(); await window.__waScroll('bottom'); window.__waCollect();
  const up = await window.__waUp(since, n);
  return name + ': ' + up + ' | ' + window.__waFinish(since);
};

window.__waShow = (from = 0, n = 8) => window.__waAll.slice(from, from + n)
  .map((m, i) => [from + i, m.date, m.chat.slice(0, 18), m.body.slice(0, 150), m.links.slice(0, 1).join(' ')].join('|')).join('\n');

window.__waMore = n => window.__wa.slice(900 + (n - 1) * 950, 900 + n * 950);

'whatsapp helpers ready';
