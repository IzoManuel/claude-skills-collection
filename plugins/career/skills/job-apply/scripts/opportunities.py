#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import sys

import common

CFG = common.load_config()
KINDS = ("scholarship", "fellowship", "grant", "program", "government", "church", "competition",
         "volunteer", "training", "certification", "gig", "other")
STATUSES = ("idea", "researching", "preparing", "applied", "shortlisted", "won", "declined", "skipped", "closed")
ACTIVE = ("idea", "researching", "preparing")
LIST_FIELDS = ("eligibility", "covers", "steps", "documents", "gaps", "sources")


def path():
    return common.ws_file(CFG, "opportunities")


def today():
    return common.today(CFG)


def load():
    p = path()
    if not p.exists():
        return {"items": []}
    return json.loads(p.read_text())


def save(d):
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def split(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


def find(d, ref):
    hits = [o for o in d["items"] if o["id"] == ref]
    if not hits:
        hits = [o for o in d["items"] if ref.lower() in o["id"].lower() or ref.lower() in o["name"].lower()]
    if len(hits) != 1:
        print(f"{len(hits)} matches for '{ref}'", file=sys.stderr)
        for h in hits[:10]:
            print(f"  {h['id']}: {h['name']}", file=sys.stderr)
        sys.exit(2)
    return hits[0]


def days_left(o, now):
    dl = o.get("deadline")
    if not dl:
        return None
    try:
        return (dt.date.fromisoformat(dl) - now).days
    except ValueError:
        return None


def is_live(o, now):
    left = days_left(o, now)
    return o.get("status") in ACTIVE and (left is None or left >= 0)


def rank(o, now):
    left = days_left(o, now)
    return (-(o.get("fit") or 0), left if left is not None else 10_000)


REQUIRED = ("url", "deadline_or_opens", "fees", "covers", "eligible", "eligibility", "steps", "documents", "verified")


def missing(o):
    out = []
    for k in REQUIRED:
        if k == "deadline_or_opens":
            if not (o.get("deadline") or o.get("opens")):
                out.append("deadline/opens")
        elif not o.get(k):
            out.append(k)
    return out


def line(o, now):
    left = days_left(o, now)
    when = f"{o['deadline']} ({left}d)" if left is not None and left >= 0 else (o.get("deadline") or ("next round" if o.get("opens") else "rolling"))
    if left is not None and left < 0:
        when += " passed"
    mark = "" if o.get("verified") else "  [unverified]"
    return f"{o['id']:26} {o['kind']:11} fit {o.get('fit') or '-'}  {when:22} {o['status']:11} {o['name']}{mark}"


def cmd_add(a):
    d = load()
    o = next((x for x in d["items"] if x["id"] == a.id), None)
    if o is None:
        if not (a.name and a.kind):
            sys.exit("a new opportunity needs --name and --kind")
        o = {"id": a.id, "status": "idea", "added": today().isoformat()}
        d["items"].append(o)
    for k in ("name", "kind", "org", "url", "deadline", "opens", "why", "fit", "status", "region", "cost", "contact",
              "fees", "stipend", "eligible", "duration"):
        v = getattr(a, k)
        if v is not None:
            o[k] = v
    for k in LIST_FIELDS:
        v = getattr(a, k)
        if v is not None:
            o[k] = split(v)
    if a.remind is not None:
        o["remind"] = a.remind
    if a.verified:
        o["verified"] = {"date": today().isoformat(), "source": a.verified}
    o["updated"] = today().isoformat()
    save(d)
    print("saved: " + line(o, today()))
    miss = missing(o)
    if miss:
        print("  still missing: " + ", ".join(miss))


def cmd_list(a):
    d, now = load(), today()
    rows = d["items"]
    if a.kind:
        rows = [o for o in rows if o["kind"] == a.kind]
    if not a.all:
        rows = [o for o in rows if is_live(o, now) or o["status"] in ("applied", "shortlisted")]
    for o in sorted(rows, key=lambda o: rank(o, now)):
        print(line(o, now))
    if not rows:
        print("No opportunities recorded" + ("" if a.all else " that are still open") + ".")


def cmd_show(a):
    o = find(load(), a.ref)
    now = today()
    print(line(o, now))
    for k in ("org", "url", "opens", "duration", "region", "fees", "stipend", "eligible", "cost", "contact", "why"):
        if o.get(k):
            print(f"  {k}: {o[k]}")
    for k in LIST_FIELDS:
        if o.get(k):
            print(f"  {k}:")
            for x in o[k]:
                print(f"    - {x}")
    for n in o.get("notes", [])[-5:]:
        print(f"  note {n['date']}: {n['text']}")
    v = o.get("verified")
    print(f"  verified: {v['date']} from {v['source']}" if v else "  verified: NO")
    miss = missing(o)
    if miss:
        print("  missing: " + ", ".join(miss))


def cmd_status(a):
    d = load()
    o = find(d, a.ref)
    if a.status:
        o["status"] = a.status
    if a.note:
        o.setdefault("notes", []).append({"date": today().isoformat(), "text": a.note})
    if a.deadline:
        o["deadline"] = a.deadline
    if a.remind is not None:
        o["remind"] = a.remind
    o["updated"] = today().isoformat()
    save(d)
    print("updated: " + line(o, today()))


def cmd_remind(a):
    d, now = load(), today()
    rows = [o for o in d["items"] if is_live(o, now) and o.get("remind", True)]
    rows = [o for o in rows if (days_left(o, now) is not None and days_left(o, now) <= a.within)]
    for o in sorted(rows, key=lambda o: days_left(o, now)):
        nxt = (o.get("steps") or [""])[0]
        print(f"{o['name']}: {days_left(o, now)} day(s) left (deadline {o['deadline']}), {o['status']}"
              + (f". Next: {nxt}" if nxt else ""))


def cmd_check(a):
    d, now = load(), today()
    rows = [o for o in d["items"] if (is_live(o, now) and o.get("deadline")) or a.all]
    bad = [(o, missing(o)) for o in rows]
    bad = [(o, m) for o, m in bad if m]
    for o, m in bad:
        print(f"{o['id']:34} missing: {', '.join(m)}")
    print(f"{len(rows) - len(bad)} of {len(rows)} open ones complete" + ("" if not bad else ": complete the rest before reporting them as recommendations")
          + ("" if a.all else " (future rounds without a deadline are a watch list; --all includes them)"))


def cmd_next(a):
    d, now = load(), today()
    rows = sorted([o for o in d["items"] if is_live(o, now)], key=lambda o: rank(o, now))
    for o in rows[: a.n]:
        print(line(o, now))
        if o.get("why"):
            print(f"  why: {o['why']}")
        if o.get("steps"):
            print(f"  next step: {o['steps'][0]}")


def main():
    ap = argparse.ArgumentParser(prog="opportunities.py",
                                 description="Non-job opportunities: scholarships, fellowships, grants, government, church and community programs.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="add (as idea) or update an opportunity by id; list fields are ';'-separated")
    s.add_argument("--id", required=True)
    s.add_argument("--name")
    s.add_argument("--kind", choices=KINDS)
    s.add_argument("--org")
    s.add_argument("--url")
    s.add_argument("--deadline", help="YYYY-MM-DD")
    s.add_argument("--opens", help="when the next round opens, if closed")
    s.add_argument("--fit", type=int, choices=range(1, 6), help="1-5, how well it suits the user")
    s.add_argument("--why", help="why it suits the user, and the trade-off")
    s.add_argument("--status", choices=STATUSES)
    s.add_argument("--region")
    s.add_argument("--cost", help="what applying or taking part costs the user")
    s.add_argument("--contact")
    for k in LIST_FIELDS:
        s.add_argument(f"--{k}")
    s.add_argument("--fees", help="everything the applicant pays (application fee, tuition, test fees), or 'none'")
    s.add_argument("--stipend", help="living allowance or stipend and amount, or 'none'")
    s.add_argument("--eligible", help="yes / no / unclear for this user, with the reason")
    s.add_argument("--duration")
    s.add_argument("--verified", metavar="OFFICIAL_URL", help="mark as checked today against this official page")
    s.add_argument("--remind", action=argparse.BooleanOptionalAction, default=None)
    s.set_defaults(fn=cmd_add)
    s = sub.add_parser("list", help="open opportunities, best fit first")
    s.add_argument("--kind", choices=KINDS)
    s.add_argument("--all", action="store_true")
    s.set_defaults(fn=cmd_list)
    s = sub.add_parser("show", help="one opportunity in full")
    s.add_argument("ref")
    s.set_defaults(fn=cmd_show)
    s = sub.add_parser("status", help="change status, add a note or deadline")
    s.add_argument("ref")
    s.add_argument("status", nargs="?", choices=STATUSES)
    s.add_argument("--note")
    s.add_argument("--deadline")
    s.add_argument("--remind", action=argparse.BooleanOptionalAction, default=None)
    s.set_defaults(fn=cmd_status)
    s = sub.add_parser("remind", help="open opportunities with a deadline within --within days")
    s.add_argument("--within", type=int, default=21)
    s.set_defaults(fn=cmd_remind)
    s = sub.add_parser("check", help="open opportunities still missing required details (fees, eligibility, documents, verification…)")
    s.add_argument("--all", action="store_true")
    s.set_defaults(fn=cmd_check)
    s = sub.add_parser("next", help="the best open opportunities and their next step")
    s.add_argument("-n", type=int, default=3)
    s.set_defaults(fn=cmd_next)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
