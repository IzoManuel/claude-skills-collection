window.__jaCards = () => {
  const rows = [];
  const seen = new Set();
  const map = { 'Easy Apply': 'EA', 'Viewed': 'V', 'Applied': 'APPLIED', 'Promoted': 'P', 'Be an early applicant': 'early' };
  for (const b of document.querySelectorAll('button[aria-label^="Dismiss "]')) {
    if (!/ job$/.test(b.getAttribute('aria-label'))) continue;
    let el = b;
    for (let i = 0; i < 10 && el; i++) {
      el = el.parentElement;
      if (/\bago\b|Easy Apply|Viewed|Applied/.test(el.innerText)) break;
    }
    const L = el.innerText.split('\n').map(s => s.trim()).filter(s => s && s !== '·');
    const verified = /\(Verified job\)$/.test(L[0]) || L[0] === L[1];
    const [title, company, loc] = verified ? [L[1], L[2], L[3]] : [L[0], L[1], L[2]];
    const key = title + '|' + company;
    if (seen.has(key)) continue;
    seen.add(key);
    const posted = (L.find(s => /ago$/.test(s) && !/^Posted/.test(s)) || '').replace(/^Reposted /, 'R:');
    const flags = Object.keys(map).filter(f => L.includes(f)).map(f => map[f]).join(',');
    rows.push([rows.length, title, company, loc, posted, flags].join('|'));
  }
  return rows.join('\n');
};

window.__jaDetail = () => {
  const t = (document.querySelector('main') || document.body).innerText.replace(/\n\s*\n+/g, '\n');
  const d = t.slice(t.lastIndexOf('Get job alerts for this search') + 31);
  const L = d.split('\n').map(s => s.trim()).filter(Boolean);
  const head = L.slice(0, 6).join(' | ');
  let i = d.search(/\n(Required (Experience|Qualifications|Skills)|Requirements|Qualifications|What you.ll (need|bring)|Who you are|About you|Minimum qualifications|Skills (and|&) Experience)/i);
  if (i < 0) i = d.indexOf('About the job');
  const apply = /Easy Apply to this job/.test(document.body.innerHTML) ? 'EASY_APPLY'
    : (document.querySelector('a[aria-label="Apply on company website"]') ? 'EXTERNAL' : '?');
  return head + '\nAPPLY: ' + apply + '\n' + d.slice(i, i + 1800).replace(/\n/g, ' / ');
};

window.__jaApplyTarget = () => {
  const a = [...document.querySelectorAll('a')].find(x => x.getAttribute('aria-label') === 'Apply on company website');
  if (!a) return null;
  try {
    const u = new URL(new URL(a.href).searchParams.get('url'));
    return u.hostname + u.pathname;
  } catch (e) {
    return null;
  }
};

'job-apply LinkedIn helpers loaded';
