#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CFG = common.load_config()
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def ledger_path():
    return common.ws_file(CFG, "ledger")


def tracker_path():
    return common.ws_file(CFG, "tracker")


def today():
    return common.today(CFG)


def load():
    p = ledger_path()
    if p.exists():
        return json.loads(p.read_text())
    return {"items": []}


def save(data):
    p = ledger_path()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def norm_url(url):
    if not url:
        return ""
    u = url.strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    u = u.split("#")[0].split("?")[0].rstrip("/")
    return u


def norm_text(s):
    s = (s or "").lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    stop = {"the", "ltd", "limited", "plc", "inc", "co", "llc", "gmbh", "sa"} | set((CFG["market"].get("country") or "").lower().split())
    return " ".join(w for w in s.split() if w not in stop)


def role_key(employer, title):
    if not employer or not title:
        return ""
    return norm_text(employer) + "|" + norm_text(title)


def parse_date(value, ref=None):
    if not value:
        return None
    ref = ref or today()
    s = str(value).strip()
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        pass
    m = re.search(r"([A-Za-z]{3,})\.?\s+(\d{1,2}),?\s+(\d{4})", s)
    if m and m.group(1)[:3].lower() in MONTHS:
        return dt.date(int(m.group(3)), MONTHS[m.group(1)[:3].lower()], int(m.group(2)))
    low = s.lower()
    if re.search(r"\b(just now|today|moments? ago)\b", low):
        return ref
    if "yesterday" in low:
        return ref - dt.timedelta(days=1)
    m = re.search(r"(\d+)(\+?)\s*(minute|min|hour|hr|day|week|wk|month|mo)s?\b.*ago", low)
    if m:
        n, unit = int(m.group(1)) + (1 if m.group(2) else 0), m.group(3)
        days = {"minute": 0, "min": 0, "hour": 0, "hr": 0, "day": n, "week": 7 * n, "wk": 7 * n,
                "month": 30 * n, "mo": 30 * n}[unit]
        return ref - dt.timedelta(days=days)
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,})\.?,?\s*(\d{4})?", s)
    if m and m.group(2)[:3].lower() in MONTHS:
        year = int(m.group(3)) if m.group(3) else ref.year
        d = dt.date(year, MONTHS[m.group(2)[:3].lower()], int(m.group(1)))
        if not m.group(3) and d > ref:
            d = d.replace(year=year - 1)
        return d
    return None


def band(posted, deadline, closed=False):
    t = today()
    p = parse_date(posted)
    d = parse_date(deadline)
    age = (t - p).days if p else None
    if closed or (d and d < t):
        return age, "expired"
    if d and (d - t).days <= 1:
        return age, "closing-soon"
    if age is None:
        return None, "unknown-age"
    if age <= 14:
        return age, "fresh"
    if age <= 30:
        return age, "aging"
    return age, "stale"


def tracker_index():
    p = tracker_path()
    urls, keys = {}, {}
    if not p.exists():
        return urls, keys
    header = None
    for line in p.read_text().splitlines():
        if not line.startswith("|") or line.startswith("|---"):
            if not line.startswith("|"):
                header = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells[0] in ("Employer", "Portal"):
            header = cells if cells[0] == "Employer" else None
            continue
        if not header or len(cells) < 3:
            continue
        col = dict(zip(header, cells))
        entry = {"source": "tracker", "employer": col.get("Employer"), "title": col.get("Role"),
                 "status": col.get("Status"), "employer_type": col.get("Employer type")}
        for u in re.findall(r"\((https?://[^)\s]+)\)", line):
            urls[norm_url(u)] = entry
        k = role_key(col.get("Employer"), col.get("Role"))
        if k:
            keys[k] = entry
    return urls, keys


def ledger_index(data):
    urls, keys = {}, {}
    for it in data["items"]:
        if it.get("url_key"):
            urls[it["url_key"]] = it
        if it.get("role_key"):
            keys[it["role_key"]] = it
    return urls, keys


def read_stdin_list():
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    data = json.loads(raw)
    return data if isinstance(data, list) else [data]


def split_title(c):
    if c.get("employer") or not c.get("title"):
        return c
    t = c["title"]
    if " at " in t:
        role, emp = t.rsplit(" at ", 1)
        c["title"], c["employer"] = role.strip(), emp.strip()
    return c


GENERIC_EMPLOYER_WORDS = {"international", "group", "africa", "holdings", "company", "corporation", "global"}


def employer_core(name):
    name = re.split(r"\s*[:|]\s*", name or "")[0]
    return set(norm_text(name).split()) - GENERIC_EMPLOYER_WORDS


def fuzzy_role(c, keys):
    title = norm_text(c.get("title"))
    emp = employer_core(c.get("employer"))
    if not title or not emp:
        return None
    for k, entry in keys.items():
        ke, kt = k.split("|", 1)
        ks = set(ke.split()) - GENERIC_EMPLOYER_WORDS
        if kt == title and ks and (ks <= emp or emp <= ks):
            return entry
    return None


def track_keywords(track):
    if not track or track == "core":
        return []
    try:
        import fields
        return fields.keywords_for(track)
    except Exception:
        return []


def title_hint(title, track=None):
    t = " " + norm_text(title) + " "
    tri = CFG.get("triage", {})
    extra = track_keywords(track)
    for kw in extra:
        words = norm_text(kw).split()
        if words and all(" " + w + " " in t for w in words):
            return "in", kw
    for pat in ([] if extra else tri.get("exclude_title", [])):
        n = norm_text(pat)
        if n and (" " + n + " " in t or " " + n + "s " in t or " " + n + "es " in t):
            return "out", pat
    include = list(tri.get("include_title", [])) + list(CFG.get("search", {}).get("keywords", []))
    for kw in include:
        words = norm_text(kw).split()
        if words and all(" " + w + " " in t for w in words):
            return "in", kw
    return "unsure", ""


def cmd_filter(args):
    data = load()
    l_urls, l_keys = ledger_index(data)
    t_urls, t_keys = tracker_index()
    out, seen_batch = [], set()
    dropped = {"ledger": 0, "tracker": 0, "batch": 0, "expired": 0}
    for c in read_stdin_list():
        c = split_title(c)
        uk = norm_url(c.get("url"))
        rk = role_key(c.get("employer"), c.get("title"))
        if uk in seen_batch or (rk and rk in seen_batch):
            dropped["batch"] += 1
            continue
        seen_batch.update(k for k in (uk, rk) if k)
        if uk and uk in t_urls:
            dropped["tracker"] += 1
            continue
        if uk and uk in l_urls:
            dropped["ledger"] += 1
            continue
        prev = t_keys.get(rk) or l_keys.get(rk) or fuzzy_role(c, t_keys) or fuzzy_role(c, l_keys)
        if prev:
            c["previously_seen"] = {k: prev.get(k) for k in ("source", "url", "status", "decision", "first_seen") if prev.get(k)}
            c["previously_seen"].setdefault("source", "ledger")
        c["age_days"], c["band"] = band(c.get("posted"), c.get("deadline"), c.get("closed", False))
        if args.track and args.track != "core":
            c["track"] = args.track
        c["hint"], c["hint_reason"] = title_hint(c.get("title"), c.get("track"))
        if c["band"] == "expired" and not args.keep_expired:
            dropped["expired"] += 1
            continue
        out.append(c)
    if args.save:
        Path(args.save).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    if args.compact:
        order = {"in": 0, "unsure": 1, "out": 2}
        for i, c in sorted(enumerate(out), key=lambda x: order.get(x[1]["hint"], 1)):
            seen = f" · seen:{c['previously_seen'].get('status') or c['previously_seen'].get('decision')}" if c.get("previously_seen") else ""
            print(f"{i}|{c['hint']}|{c['band']}|{'?' if c['age_days'] is None else c['age_days']}d|{c.get('employer') or '-'}|{c.get('title')}{seen}")
    else:
        json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
    bands = {}
    for c in out:
        bands[c["band"]] = bands.get(c["band"], 0) + 1
    print(f"new: {len(out)} {bands} · dropped: {dropped}", file=sys.stderr)


def cmd_add(args):
    add_items(read_stdin_list())


def add_items(items):
    data = load()
    l_urls, l_keys = ledger_index(data)
    added = updated = 0
    stamp = today().isoformat()
    for c in items:
        c = split_title(c)
        if not c.get("decision"):
            print(f"skipped (no decision): {c.get('title')}", file=sys.stderr)
            continue
        uk = norm_url(c.get("url"))
        rk = role_key(c.get("employer"), c.get("title"))
        existing = l_urls.get(uk) if uk else l_keys.get(rk)
        rec = {
            "site": c.get("site"),
            "url": c.get("url"),
            "title": c.get("title"),
            "employer": c.get("employer"),
            "posted": c.get("posted"),
            "deadline": c.get("deadline"),
            "decision": c["decision"],
            "reason": c.get("reason"),
            "status": c.get("status") or c["decision"],
            "url_key": uk,
            "role_key": rk,
        }
        if c.get("track"):
            rec["track"] = c["track"]
        if existing:
            existing.update({k: v for k, v in rec.items() if v is not None})
            existing["updated"] = stamp
            updated += 1
        else:
            rec["first_seen"] = stamp
            rec["updated"] = stamp
            data["items"].append(rec)
            if uk:
                l_urls[uk] = rec
            if rk:
                l_keys[rk] = rec
            added += 1
    save(data)
    print(f"added {added}, updated {updated} · ledger: {ledger_path()}")


def find(data, ref):
    r = ref.strip()
    uk = norm_url(r)
    for it in data["items"]:
        if uk and it.get("url_key") == uk:
            return [it]
    if " " not in r and ("-" in r or "/" in r):
        hits = [it for it in data["items"] if uk and uk in (it.get("url_key") or "")]
        if hits:
            return hits
    words = norm_text(r).split()
    hits = [it for it in data["items"]
            if all(w in norm_text(f"{it.get('employer')} {it.get('title')}") for w in words)]
    return hits


def cmd_status(args):
    data = load()
    hits = find(data, args.ref)
    if len(hits) != 1:
        print(f"{len(hits)} matches for '{args.ref}'", file=sys.stderr)
        for h in hits[:10]:
            print(f"  {h.get('employer')} — {h.get('title')} ({h.get('url')})", file=sys.stderr)
        sys.exit(2)
    it = hits[0]
    if args.status:
        it["status"] = args.status
    it["updated"] = today().isoformat()
    if args.note:
        it["note"] = args.note
    if args.deadline:
        d = parse_date(args.deadline)
        if not d:
            sys.exit(f"cannot read deadline '{args.deadline}'")
        it["deadline"] = d.isoformat()
    if args.remind is not None:
        it["remind"] = args.remind
    save(data)
    print(f"{it.get('employer')} — {it.get('title')}: {it.get('status')}"
          + (f" · deadline {it['deadline']}" if it.get("deadline") else "")
          + (" · reminders on" if it.get("remind") else ""))


def cmd_list(args):
    data = load()
    rows = [it for it in data["items"] if not args.status or it.get("status") == args.status]
    if not args.all and not args.status:
        rows = [it for it in rows if it.get("decision") not in ("no-go", "out-of-scope", "expired", "stale")]
    for it in sorted(rows, key=lambda x: x.get("updated", ""), reverse=True):
        ats = f"  ats {it['ats']['coverage']}%" if it.get("ats") else ""
        print(f"{it.get('updated', ''):10}  {it.get('status', ''):26}  {it.get('employer')} — {it.get('title')}{ats}  {it.get('url') or ''}")
    print(f"{len(rows)} shown of {len(data['items'])} in ledger", file=sys.stderr)


def record_ats(ref, result):
    data = load()
    hits = find(data, ref)
    if len(hits) != 1:
        return f"ats not recorded: {len(hits)} ledger matches for '{ref}'"
    it = hits[0]
    it["ats"] = dict(result, date=today().isoformat())
    it["updated"] = today().isoformat()
    save(data)
    return f"ats recorded: {it.get('employer')} — {it.get('title')}: {result['coverage']}%"


def cmd_ats(args):
    data = load()
    rows = [it for it in data["items"] if it.get("ats")]
    if args.status:
        rows = [it for it in rows if it.get("status") == args.status]
    if not rows:
        print("No ATS keyword results recorded yet (render_cv.py/ats.py --record).")
        return
    for it in sorted(rows, key=lambda x: x["ats"].get("date", ""), reverse=True):
        a = it["ats"]
        miss = ", ".join(a.get("gaps") or a.get("missing") or [])
        print(f"{a.get('date', ''):10}  {a['coverage']:3}%  {a.get('hit')}/{a.get('total')}  {it.get('status', ''):24}  {it.get('employer')} — {it.get('title')}"
              + (f"  · gaps: {miss}" if miss else ""))
    avg = round(sum(it["ats"]["coverage"] for it in rows) / len(rows))
    print(f"average keyword coverage: {avg}% across {len(rows)} job(s)")


def cmd_remind(args):
    data = load()
    now = today()
    rows = []
    for it in data["items"]:
        if not it.get("remind"):
            continue
        d = parse_date(it.get("deadline") or "")
        if not d or d < now:
            continue
        rows.append(((d - now).days, d, it))
    if not rows:
        print("No reminders: every flagged application is past its deadline or none are flagged.")
        return
    for left, d, it in sorted(rows, key=lambda r: r[0]):
        when = "today" if left == 0 else f"{left}d left"
        print(f"{d.isoformat()}  {when:9}  {it.get('status', ''):12}  {it.get('employer')} — {it.get('title')}")
        if it.get("note"):
            print(f"{'':23}{it['note']}")


def cmd_notes(args):
    data = load()
    day = args.date or today().isoformat()
    items = [it for it in data["items"] if it.get("first_seen") == day and (not args.site or it.get("site") == args.site)]
    groups = {}
    for it in items:
        groups.setdefault(it.get("decision") or "other", []).append(it)
    title = {"pursue": "Pursued", "stretch": "Stretch (opt-in only)", "no-go": "No-go (opened)",
             "out-of-scope": "Out of scope by title"}
    lines = [f"# {args.site or 'All sites'} sweep — {day}", "",
             f"{len(items)} listings triaged · " + " · ".join(f"{len(v)} {k}" for k, v in sorted(groups.items())), ""]
    for key in ["pursue", "stretch", "no-go", "out-of-scope"] + [k for k in groups if k not in title]:
        rows = groups.get(key)
        if not rows:
            continue
        lines += [f"## {title.get(key, key)}", ""]
        if key == "out-of-scope":
            lines.append("; ".join(f"{r.get('title')} ({r.get('employer')})" + (f" [{r['track']}]" if r.get("track") else "") for r in rows) + ".")
        else:
            for r in rows:
                link = f" — {r['url']}" if r.get("url") else ""
                tag = f" [{r['track']}]" if r.get("track") else ""
                lines.append(f"- **{r.get('title')} — {r.get('employer')}**{tag}: {r.get('reason') or r.get('status')}{link}")
        lines.append("")
    text = "\n".join(lines)
    if args.out:
        Path(args.out).write_text(text)
        print(f"wrote {args.out}")
    else:
        print(text)


def parse_decision(text):
    decision, _, reason = text.partition(":")
    return decision.strip(), reason.strip() or None


def cmd_triage(args):
    batch = json.loads(Path(args.src).read_text())
    named = {}
    for d in args.decisions:
        idx, _, rest = d.partition("=")
        named[int(idx)] = parse_decision(rest)
    unknown = set(named) - set(range(len(batch)))
    if unknown:
        raise SystemExit(f"indexes not in {args.src}: {sorted(unknown)}")
    skip = {int(i) for i in args.skip.split(",") if i.strip()}
    default = parse_decision(args.default) if args.default else None
    out = []
    for i, c in enumerate(batch):
        if i in skip:
            continue
        dec = named.get(i) or default
        if not dec:
            print(f"no decision for {i}: {c.get('employer')} — {c.get('title')}", file=sys.stderr)
            continue
        c["decision"], c["reason"] = dec
        out.append(c)
    add_items(out)


def cmd_cards(args):
    out = []
    for line in sys.stdin:
        parts = [x.strip() for x in line.rstrip("\n").split("|")]
        if len(parts) < 5 or not parts[0].isdigit():
            continue
        title = re.sub(r"^Selected,\s*", "", parts[1])
        posted = re.sub(r"^R:\s*", "", parts[4])
        d = parse_date(posted) if posted else None
        out.append({"site": args.site, "url": "", "title": title, "employer": parts[2],
                    "location": parts[3], "posted": d.isoformat() if d else None,
                    "flags": parts[5] if len(parts) > 5 else ""})
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")


def cmd_pay(args):
    root = common.ws_file(CFG, "reviews_dir")
    cutoff = today() - dt.timedelta(days=args.days)
    words = norm_text(args.employer).split()
    pay = re.compile(r"(salary|pay|glassdoor|kes|ksh|usd|per month|/month|gross|band)", re.I)
    shown = 0
    for f in sorted(root.glob("*.md"), reverse=True):
        m = re.match(r"(\d{4}-\d{2}-\d{2})", f.name)
        if m and dt.date.fromisoformat(m.group(1)) < cutoff:
            continue
        text = f.read_text(errors="replace")
        if not all(w in norm_text(text) for w in words):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if pay.search(line) and any(w in norm_text(line) for w in words) or (pay.search(line) and all(w in norm_text(f.name) for w in words)):
                print(f"{f.name}:{n}: {line.strip()[:220]}")
                shown += 1
                if shown >= args.max:
                    return
    if not shown:
        print(f"no pay check for '{args.employer}' in the last {args.days} days")


def parse_range(v):
    if not v or v.lower() in ("none", "no", "-"):
        return None
    nums = [int(float(x.replace(",", ""))) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", v)]
    if not nums:
        sys.exit(f"cannot read range '{v}' (use LOW-HIGH, e.g. 50000-120000, or 'none')")
    return [min(nums), max(nums)]


def pay_quote(pay):
    for key, label in (("listed", "top of the advertised range"), ("glassdoor", "upper end of the employer's Glassdoor range"),
                       ("market", "upper end of the market range for this level")):
        r = pay.get(key)
        if r:
            return r[1], label
    return None, "no pay data: fall back to the profile minimum"


def show_pay(it):
    p = it["pay"]
    fmt = lambda r: f"{r[0]:,}-{r[1]:,}" if r else "none"
    q, why = pay_quote(p)
    mn = (CFG.get("minimum_pay") or {}).get("amount")
    flag = f"  ⚠ below the profile minimum ({mn:,})" if q and mn and q < mn else ""
    return (f"{it.get('employer')} — {it.get('title')} [{p.get('level') or 'level ?'}] "
            f"listed {fmt(p.get('listed'))} · glassdoor {fmt(p.get('glassdoor'))} · market {fmt(p.get('market'))} "
            f"{p.get('currency', '')}/{p.get('period', 'month')}\n  quote: {q:,} ({why}){flag}" if q else
            f"{it.get('employer')} — {it.get('title')}: {why}")


def cmd_paycheck(args):
    data = load()
    hits = find(data, args.ref)
    if len(hits) != 1:
        sys.exit(f"{len(hits)} matches for '{args.ref}'")
    it = hits[0]
    listed = parse_range(args.listed)
    if not listed and args.glassdoor is None:
        sys.exit("run the Glassdoor search first (fit-review.md step 2) and pass --glassdoor LOW-HIGH or --glassdoor none")
    if not listed and not args.level:
        sys.exit("--level is required (the experience band the ad asks for, e.g. '1-3 yrs'): market figures must match it")
    it["pay"] = {"listed": listed, "glassdoor": parse_range(args.glassdoor), "market": parse_range(args.market),
                 "level": args.level, "currency": args.currency or (CFG.get("market") or {}).get("currency", ""),
                 "period": args.period, "sources": [s.strip() for s in (args.sources or "").split(",") if s.strip()],
                 "date": today().isoformat()}
    q, _ = pay_quote(it["pay"])
    it["pay"]["quote"] = q
    it["updated"] = today().isoformat()
    save(data)
    print(show_pay(it))


def cmd_quote(args):
    data = load()
    hits = find(data, args.ref)
    if len(hits) != 1:
        sys.exit(f"{len(hits)} matches for '{args.ref}'")
    if not hits[0].get("pay"):
        sys.exit("no structured pay check for this job: run jobs.py paycheck first; don't fill expected salary without it")
    print(show_pay(hits[0]))


def cmd_band(args):
    age, b = band(args.posted, args.deadline)
    print(json.dumps({"today": today().isoformat(), "age_days": age, "band": b}))


def main():
    ap = argparse.ArgumentParser(prog="jobs.py", description="Job listing ledger: dedupe and freshness.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("filter", help="stdin candidates JSON -> new candidates with age_days and band")
    f.add_argument("--keep-expired", action="store_true")
    f.add_argument("--save", help="write the full filtered JSON here")
    f.add_argument("--compact", action="store_true", help="print one line per candidate: index|hint|band|age|employer|title")
    f.add_argument("--track", choices=("core", "adjacent", "pivot"), default="core", help="tag the batch with a field track; title hints use that track's keywords")
    f.set_defaults(fn=cmd_filter)
    a = sub.add_parser("add", help="stdin triaged JSON (each with decision) -> ledger")
    a.set_defaults(fn=cmd_add)
    s = sub.add_parser("status", help="set a listing's status")
    s.add_argument("ref")
    s.add_argument("status", nargs="?", help="new status; omit to keep the current one")
    s.add_argument("--note")
    s.add_argument("--deadline", help="closing date, e.g. 2027-01-05 or 'Jan 5, 2027'")
    s.add_argument("--remind", action=argparse.BooleanOptionalAction, default=None,
                   help="include in `remind` until the deadline passes")
    s.set_defaults(fn=cmd_status)
    r = sub.add_parser("remind", help="flagged applications whose deadline has not passed, soonest first")
    r.set_defaults(fn=cmd_remind)
    l = sub.add_parser("list", help="listings in flight")
    l.add_argument("--status")
    l.add_argument("--all", action="store_true")
    l.set_defaults(fn=cmd_list)
    n = sub.add_parser("notes", help="sweep notes markdown from the ledger entries first seen on a date")
    n.add_argument("--site")
    n.add_argument("--date")
    n.add_argument("--out")
    n.set_defaults(fn=cmd_notes)
    t = sub.add_parser("triage", help="record decisions by index from a filter --save file: IDX=decision:reason …")
    t.add_argument("--from", dest="src", required=True, help="the JSON written by filter --save")
    t.add_argument("--default", help="decision:reason for every index not named")
    t.add_argument("--skip", default="", help="comma-separated indexes to leave out of the ledger")
    t.add_argument("decisions", nargs="*", help="e.g. 18=pursue:'Principal dev, Taleo'")
    t.set_defaults(fn=cmd_triage)
    c = sub.add_parser("cards", help="stdin card lines (index|title|company|location|posted|flags) -> candidates JSON")
    c.add_argument("--site", default="linkedin")
    c.set_defaults(fn=cmd_cards)
    p = sub.add_parser("ats", help="recorded ATS keyword coverage per job, with the average")
    p.add_argument("--status")
    p.set_defaults(fn=cmd_ats)
    p = sub.add_parser("paycheck", help="record a job's pay check (listed / Glassdoor / market for the ad's level) and compute the salary to quote")
    p.add_argument("ref")
    p.add_argument("--listed", help="advertised range LOW-HIGH")
    p.add_argument("--glassdoor", help="employer's Glassdoor range for the role LOW-HIGH, or 'none' when the search found nothing")
    p.add_argument("--market", help="market range LOW-HIGH for the same role AND the ad's experience level")
    p.add_argument("--level", help="experience band the ad asks for, e.g. '1-3 yrs'")
    p.add_argument("--currency")
    p.add_argument("--period", default="month", choices=("month", "year"))
    p.add_argument("--sources", help="comma-separated source URLs")
    p.set_defaults(fn=cmd_paycheck)
    p = sub.add_parser("quote", help="the expected salary to enter for a job, from its recorded pay check")
    p.add_argument("ref")
    p.set_defaults(fn=cmd_quote)
    p = sub.add_parser("pay", help="earlier pay checks for an employer in the reviews folder")
    p.add_argument("employer")
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--max", type=int, default=12)
    p.set_defaults(fn=cmd_pay)
    b = sub.add_parser("band", help="freshness band for one listing")
    b.add_argument("--posted")
    b.add_argument("--deadline")
    b.set_defaults(fn=cmd_band)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
