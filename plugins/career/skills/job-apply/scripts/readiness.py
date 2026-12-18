#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import sys

import common

CFG = common.load_config()
PRIORITY = {"1": "high", "2": "medium", "3": "low"}


def path():
    return common.ws_file(CFG, "readiness")


def today():
    return common.today(CFG)


def load():
    p = path()
    if not p.exists():
        return {"items": []}
    return json.loads(p.read_text())


def save(data):
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def find(data, ref):
    hits = [it for it in data["items"] if it["id"] == ref]
    if not hits:
        hits = [it for it in data["items"] if ref.lower() in it["id"].lower() or ref.lower() in it["title"].lower()]
    if len(hits) != 1:
        print(f"{len(hits)} matches for '{ref}'", file=sys.stderr)
        for h in hits[:10]:
            print(f"  {h['id']}: {h['title']}", file=sys.stderr)
        sys.exit(2)
    return hits[0]


def is_open(it, now):
    if it["status"] == "done":
        return False
    until = it.get("snooze_until")
    return not (until and dt.date.fromisoformat(until) > now)


def line(it):
    pr = PRIORITY.get(str(it.get("priority", 2)), "medium")
    state = it["status"] if it["status"] != "open" else ""
    if it.get("snooze_until") and it["status"] != "done":
        state = f"snoozed to {it['snooze_until']}"
    return f"{it['id']:22} {pr:6} {it['title']}" + (f"  [{state}]" if state else "")


def cmd_add(a):
    data = load()
    now = today().isoformat()
    it = next((x for x in data["items"] if x["id"] == a.id), None)
    if it is None:
        it = {"id": a.id, "added": now, "status": "open"}
        data["items"].append(it)
    for k in ("title", "why", "action", "area"):
        v = getattr(a, k)
        if v is not None:
            it[k] = v
    if a.priority is not None:
        it["priority"] = a.priority
    it.setdefault("priority", 2)
    it.setdefault("area", "profile")
    if not it.get("title") or not it.get("action"):
        sys.exit("a new item needs --title and --action")
    it["updated"] = now
    save(data)
    print("saved: " + line(it))


def cmd_list(a):
    data = load()
    now = today()
    rows = [it for it in data["items"] if a.all or is_open(it, now)]
    rows.sort(key=lambda x: (x["status"] == "done", int(x.get("priority", 2)), x.get("added", "")))
    for it in rows:
        print(line(it))
    done = sum(1 for it in data["items"] if it["status"] == "done")
    print(f"{sum(1 for it in data['items'] if is_open(it, now))} open, {done} done", file=sys.stderr)


def cmd_next(a):
    data = load()
    now = today()
    gap = dt.timedelta(days=a.every)
    due = [it for it in data["items"] if is_open(it, now)
           and (a.force or not it.get("reminded") or dt.date.fromisoformat(it["reminded"]) + gap <= now)]
    if not due:
        left = sum(1 for it in data["items"] if is_open(it, now))
        print(f"No readiness reminder due ({left} open item(s), each shown every {a.every} days)." if left
              else "Application readiness: nothing open.")
        return
    due.sort(key=lambda x: (int(x.get("priority", 2)), x.get("reminded") or "", x.get("added", "")))
    it = due[0]
    it["reminded"] = now.isoformat()
    it["times_reminded"] = it.get("times_reminded", 0) + 1
    save(data)
    left = sum(1 for x in data["items"] if is_open(x, now)) - 1
    print(f"Readiness ({PRIORITY.get(str(it.get('priority', 2)))}): {it['title']}")
    if it.get("why"):
        print(f"  Why: {it['why']}")
    print(f"  Do: {it['action']}")
    print(f"  ({left} more open; done: readiness.py done {it['id']}; later: readiness.py snooze {it['id']} --days 14)")


def cmd_done(a):
    data = load()
    it = find(data, a.ref)
    it["status"] = "done"
    it["done"] = today().isoformat()
    it.pop("snooze_until", None)
    if a.note:
        it["note"] = a.note
    save(data)
    print("done: " + line(it))


def cmd_snooze(a):
    data = load()
    it = find(data, a.ref)
    it["snooze_until"] = (today() + dt.timedelta(days=a.days)).isoformat()
    save(data)
    print("snoozed: " + line(it))


def cmd_reopen(a):
    data = load()
    it = find(data, a.ref)
    it["status"] = "open"
    it.pop("snooze_until", None)
    it.pop("done", None)
    save(data)
    print("reopened: " + line(it))


def cmd_show(a):
    it = find(load(), a.ref)
    print(json.dumps(it, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(prog="readiness.py", description="Application readiness: gaps that undermine applications, worked through over time.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="add or update an item")
    s.add_argument("--id", required=True, help="short kebab-case id")
    s.add_argument("--title")
    s.add_argument("--why", help="what it costs the user's applications")
    s.add_argument("--action", help="the concrete next step")
    s.add_argument("--priority", choices=["1", "2", "3"], help="1 high, 2 medium, 3 low")
    s.add_argument("--area", help="profile, documents, online-presence, cv, timing …")
    s.set_defaults(fn=cmd_add)
    s = sub.add_parser("list", help="open items, highest priority first")
    s.add_argument("--all", action="store_true", help="include done and snoozed")
    s.set_defaults(fn=cmd_list)
    s = sub.add_parser("next", help="one item to remind about now, then marks it reminded")
    s.add_argument("--every", type=int, default=3, help="days before the same item is shown again")
    s.add_argument("--force", action="store_true", help="ignore --every")
    s.set_defaults(fn=cmd_next)
    s = sub.add_parser("done", help="mark an item done")
    s.add_argument("ref")
    s.add_argument("--note")
    s.set_defaults(fn=cmd_done)
    s = sub.add_parser("snooze", help="hide an item for a while")
    s.add_argument("ref")
    s.add_argument("--days", type=int, default=14)
    s.set_defaults(fn=cmd_snooze)
    s = sub.add_parser("reopen", help="reopen a done or snoozed item")
    s.add_argument("ref")
    s.set_defaults(fn=cmd_reopen)
    s = sub.add_parser("show", help="one item in full")
    s.add_argument("ref")
    s.set_defaults(fn=cmd_show)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
