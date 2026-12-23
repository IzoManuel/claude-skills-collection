window.__jaCards = () => {
  const rows = [];
  const seen = new Set();
  const map = { 'Easy Apply': 'EA', 'Viewed': 'V', 'Applied': 'APPLIED', 'Promoted': 'P', 'Be an early applicant': 'early' };
  for (const b of document.querySelectorAll('button[aria-label^="Dismiss "]')) {
    if (!/ job$/.test(b.getAttribute('aria-label'))) continue;
    let el = b;
    for (let i = 0; i < 10 && el.parentElement; i++) {
      el = el.parentElement;
      if (/\bago\b|Easy Apply|Viewed|Applied|Actively reviewing/.test(el.innerText)) break;
    }
    const L = el.innerText.split('\n').map(s => s.trim().replace(/^Selected,\s*/, '')).filter(s => s && s !== '·');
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
  const m = t.lastIndexOf('Get job alerts for this search');
  const d = m >= 0 ? t.slice(m + 31) : t;
  const L = d.split('\n').map(s => s.trim()).filter(Boolean);
  const head = L.slice(0, 6).join(' | ');
  let i = d.search(/\n(Required (Experience|Qualifications|Skills)|Requirements|Qualifications|What you.ll (need|bring)|What we.re looking for|Who you are|About you|Minimum qualifications|Skills (and|&) Experience)/i);
  if (i < 0) i = d.indexOf('About the job');
  const apply = /Easy Apply to this job|>Easy Apply</.test(document.body.innerHTML) ? 'EASY_APPLY'
    : (document.querySelector('a[aria-label="Apply on company website"]') ? 'EXTERNAL' : '?');
  const body = d.slice(i, i + 2200).split(/\n(Set alert for similar jobs|Job search faster with Premium|About the company)/)[0];
  return head + '\nAPPLY: ' + apply + '\n' + body.replace(/\n/g, ' / ');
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

window.__jaRead = () => {
  const job = /\/jobs\/view\//.test(location.pathname);
  window.__ja = job ? window.__jaDetail() : window.__jaCards();
  const count = job ? 'job' : ((document.body.innerText.match(/\d[\d,]* results?/) || ['? results'])[0] + ', ' + (window.__ja ? window.__ja.split('\n').length : 0) + ' cards');
  return count + ' | ' + window.__ja.length + ' chars\n' + window.__ja.slice(0, 900);
};

window.__jaMore = n => window.__ja.slice(900 + (n - 1) * 950, 900 + n * 950);

window.__jaRead();
