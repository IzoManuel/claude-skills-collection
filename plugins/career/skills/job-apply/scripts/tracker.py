#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CFG = common.load_config()


def path():
    return common.ws_file(CFG, "tracker")


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).split())


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def join_row(cells):
    return "| " + " | ".join(cells) + " |"


def clean(v):
    return str(v).replace("|", "/").replace("\n", " ").strip() or "—"


def table(lines):
    for i, line in enumerate(lines):
        if line.startswith("| Employer |") and i + 1 < len(lines) and lines[i + 1].startswith("|---"):
            header = split_row(line)
            end = i + 2
            while end < len(lines) and lines[end].startswith("|"):
                end += 1
            return header, i + 2, end
    raise SystemExit(f"no '| Employer |' table found in {path()}")


def find(lines, header, start, end, ref):
    words = norm(ref).split()
    hits = []
    for i in range(start, end):
        col = dict(zip(header, split_row(lines[i])))
        hay = norm(f"{col.get('Employer')} {col.get('Role')}")
        if all(w in hay.split() or w in hay for w in words):
            hits.append(i)
    return hits


def cmd_add(a):
    p = path()
    lines = p.read_text().split("\n")
    header, start, end = table(lines)
    rows = json.loads(sys.stdin.read())
    rows = rows if isinstance(rows, list) else [rows]
    added = updated = 0
    for r in rows:
        ref = f"{r.get('Employer', '')} {r.get('Role', '')}"
        hits = [i for i in find(lines, header, start, end, ref)
                if norm(dict(zip(header, split_row(lines[i]))).get("Role")) == norm(r.get("Role"))]
        if hits:
            i = hits[0]
            col = dict(zip(header, split_row(lines[i])))
            col.update({k: clean(v) for k, v in r.items() if k in header})
            lines[i] = join_row([col.get(h, "—") for h in header])
            updated += 1
        else:
            lines.insert(start, join_row([clean(r.get(h, "—")) for h in header]))
            end += 1
            added += 1
    p.write_text("\n".join(lines))
    print(f"added {added}, updated {updated} · {p}")


def cmd_set(a):
    p = path()
    lines = p.read_text().split("\n")
    header, start, end = table(lines)
    hits = find(lines, header, start, end, a.ref)
    if len(hits) != 1:
        print(f"{len(hits)} rows match '{a.ref}'", file=sys.stderr)
        for i in hits[:10]:
            c = dict(zip(header, split_row(lines[i])))
            print(f"  {c.get('Employer')} — {c.get('Role')}", file=sys.stderr)
        sys.exit(2)
    i = hits[0]
    col = dict(zip(header, split_row(lines[i])))
    changes = {}
    if a.status:
        changes["Status"] = a.status
    if a.next:
        changes["Next action"] = a.next
    if a.submitted:
        changes["Date submitted"] = a.submitted
    for kv in a.set or []:
        k, v = kv.split("=", 1)
        if k not in header:
            raise SystemExit(f"unknown column '{k}'; columns: {', '.join(header)}")
        changes[k] = v
    col.update({k: clean(v) for k, v in changes.items()})
    lines[i] = join_row([col.get(h, "—") for h in header])
    p.write_text("\n".join(lines))
    print(f"{col.get('Employer')} — {col.get('Role')}: " + ", ".join(f"{k}={v}" for k, v in changes.items()))


def cmd_show(a):
    lines = path().read_text().split("\n")
    header, start, end = table(lines)
    for i in find(lines, header, start, end, a.ref or ""):
        col = dict(zip(header, split_row(lines[i])))
        print(json.dumps(col, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(prog="tracker.py", description="Edit the application tracker table by column name.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("add", help="stdin JSON rows keyed by column name; updates a row with the same employer and role").set_defaults(fn=cmd_add)
    s = sub.add_parser("set", help="update one row found by employer/role words")
    s.add_argument("ref")
    s.add_argument("--status")
    s.add_argument("--next", help="Next action")
    s.add_argument("--submitted", help="Date submitted")
    s.add_argument("--set", action="append", metavar="COLUMN=VALUE")
    s.set_defaults(fn=cmd_set)
    sh = sub.add_parser("show", help="print matching rows as JSON")
    sh.add_argument("ref", nargs="?")
    sh.set_defaults(fn=cmd_show)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
