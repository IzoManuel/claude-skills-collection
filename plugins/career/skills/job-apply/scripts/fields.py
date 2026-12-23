#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import sys

import common

CFG = common.load_config()
TRACKS = ("adjacent", "pivot")


def path():
    return common.ws_file(CFG, "fields")


def today():
    return common.today(CFG)


def load():
    p = path()
    if not p.exists():
        return {"adjacent": [], "pivot": []}
    d = json.loads(p.read_text())
    for t in TRACKS:
        d.setdefault(t, [])
    return d


def save(d):
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def split(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def approved(d, track):
    return [f for f in d[track] if f.get("status") == "approved"]


def core_keywords():
    return list(CFG.get("search", {}).get("keywords", []))


def keywords_for(track, d=None):
    d = d or load()
    if track == "core":
        return core_keywords()
    tracks = TRACKS if track == "all" else (track,)
    out = core_keywords() if track == "all" else []
    for t in tracks:
        for f in approved(d, t):
            out += f.get("keywords", [])
    seen, uniq = set(), []
    for k in out:
        if k.lower() not in seen:
            seen.add(k.lower())
            uniq.append(k)
    return uniq


def line(f, track):
    st = "" if f.get("status") == "approved" else f"  [{f.get('status')}]"
    kw = ", ".join(f.get("keywords", [])[:4]) + ("…" if len(f.get("keywords", [])) > 4 else "")
    return f"{track:8} {f['id']:24} {f['name']}  ({kw}){st}"


def cmd_add(a):
    d = load()
    f = next((x for x in d[a.track] if x["id"] == a.id), None)
    if f is None:
        if not a.name or not a.keywords:
            sys.exit("a new field needs --name and --keywords")
        f = {"id": a.id, "status": "suggested", "added": today().isoformat()}
        d[a.track].append(f)
    if a.name:
        f["name"] = a.name
    if a.why:
        f["why"] = a.why
    if a.keywords:
        f["keywords"] = split(a.keywords)
    for site in ("myjobmag", "linkedin"):
        v = getattr(a, site)
        if v is not None:
            f.setdefault("sites", {})[site] = split(v)
    save(d)
    print("saved: " + line(f, a.track))


def set_status(a, status):
    d = load()
    tracks = (a.track,) if a.track else TRACKS
    hits = [(t, f) for t in tracks for f in d[t] if a.all or f["id"] in a.ids]
    missing = [i for i in a.ids if not any(f["id"] == i for _, f in hits)]
    if missing:
        sys.exit("unknown id(s): " + ", ".join(missing))
    for t, f in hits:
        f["status"] = status
        f[status] = today().isoformat()
    save(d)
    for t, f in hits:
        print(f"{status}: " + line(f, t))


def cmd_approve(a):
    set_status(a, "approved")


def cmd_drop(a):
    d = load()
    tracks = (a.track,) if a.track else TRACKS
    n = 0
    for t in tracks:
        before = len(d[t])
        d[t] = [f for f in d[t] if f["id"] not in a.ids]
        n += before - len(d[t])
    save(d)
    print(f"dropped {n}")


def cmd_list(a):
    d = load()
    tracks = (a.track,) if a.track else TRACKS
    for t in tracks:
        rows = d[t] if a.all else approved(d, t)
        for f in rows:
            print(line(f, t))
    counts = {t: (len(approved(d, t)), len(d[t])) for t in TRACKS}
    print(" · ".join(f"{t}: {c[0]} approved of {c[1]}" for t, c in counts.items()), file=sys.stderr)


def cmd_keywords(a):
    kws = keywords_for(a.track)
    print(json.dumps(kws) if a.json else "\n".join(kws))


def cmd_sites(a):
    d = load()
    tracks = TRACKS if a.track == "all" else (a.track,)
    out = []
    for t in tracks:
        for f in approved(d, t):
            for s in f.get("sites", {}).get(a.site, []):
                if s not in out:
                    out.append(s)
    print(",".join(out))


def cmd_remind(a):
    d = load()
    now = today()
    last = d.get("reminded")
    if last and dt.date.fromisoformat(last) + dt.timedelta(days=a.every) > now and not a.force:
        return
    n_adj, n_piv = len(approved(d, "adjacent")), len(approved(d, "pivot"))
    pending = sum(1 for t in TRACKS for f in d[t] if f.get("status") == "suggested")
    if not d["adjacent"] and not d["pivot"]:
        msg = ("Tip: besides your own field, sweeps can also cover adjacent fields (related roles your skills "
               "already fit) and pivot fields (a step into a new domain). Say \"suggest adjacent and pivot fields\" "
               "to get a list to approve.")
    elif pending and not (n_adj or n_piv):
        msg = f"{pending} suggested adjacent/pivot field(s) are waiting for approval (fields.py list --all)."
    else:
        msg = (f"This sweep covers your own field. You also have {n_adj} adjacent and {n_piv} pivot field(s) "
               "approved: say \"sweep adjacent\", \"sweep pivot\" or \"sweep all fields\" to include them.")
        if pending:
            msg += f" {pending} more suggested field(s) await approval."
    d["reminded"] = now.isoformat()
    save(d)
    print(msg)


def main():
    ap = argparse.ArgumentParser(prog="fields.py", description="Adjacent and pivot fields: extra search tracks beyond the user's own field.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="add (as suggested) or update a field")
    s.add_argument("--track", choices=TRACKS, required=True)
    s.add_argument("--id", required=True, help="short kebab-case id")
    s.add_argument("--name")
    s.add_argument("--why", help="why it suits the user")
    s.add_argument("--keywords", help="comma-separated search keywords and title words")
    s.add_argument("--myjobmag", help="comma-separated MyJobMag field slugs")
    s.add_argument("--linkedin", help="comma-separated LinkedIn search queries (defaults to keywords)")
    s.set_defaults(fn=cmd_add)
    for name, fn, hlp in (("approve", cmd_approve, "approve suggested fields"),):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("ids", nargs="*")
        s.add_argument("--track", choices=TRACKS)
        s.add_argument("--all", action="store_true")
        s.set_defaults(fn=fn)
    s = sub.add_parser("drop", help="remove fields")
    s.add_argument("ids", nargs="+")
    s.add_argument("--track", choices=TRACKS)
    s.set_defaults(fn=cmd_drop)
    s = sub.add_parser("list", help="approved fields (--all for suggested too)")
    s.add_argument("--track", choices=TRACKS)
    s.add_argument("--all", action="store_true")
    s.set_defaults(fn=cmd_list)
    s = sub.add_parser("keywords", help="search keywords for a track (approved fields only)")
    s.add_argument("--track", choices=("core",) + TRACKS + ("all",), default="core")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_keywords)
    s = sub.add_parser("sites", help="site-specific categories for a track, comma-separated")
    s.add_argument("--track", choices=TRACKS + ("all",), required=True)
    s.add_argument("--site", default="myjobmag")
    s.set_defaults(fn=cmd_sites)
    s = sub.add_parser("remind", help="one-line nudge about adjacent/pivot tracks, at most every --every days")
    s.add_argument("--every", type=int, default=7)
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_remind)
    a = ap.parse_args()
    if getattr(a, "cmd", "") == "approve" and not a.ids and not a.all:
        sys.exit("give ids or --all")
    a.fn(a)


if __name__ == "__main__":
    main()
