#!/usr/bin/env python3
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CFG = common.load_config()
HEAD = re.compile(r"^(#{1,6})\s+(.*)")


def resolve(name):
    ws = common.workspace(CFG)
    files = CFG["files"]
    if name in ("profile", "tracker"):
        return ws / files[name]
    if name == "rules":
        return ws / files["rules"][-1].split("#")[0]
    p = Path(name)
    return p if p.is_absolute() or p.exists() else ws / name


def headings(lines):
    out, fence = [], False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fence = not fence
        m = None if fence else HEAD.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip()))
    return out


def span(lines, heads, k):
    start, level, _ = heads[k]
    end = next((h[0] for h in heads[k + 1:] if h[1] <= level), len(lines))
    return start, end


def cmd_toc(a):
    lines = resolve(a.file).read_text().splitlines()
    heads = headings(lines)
    for k, (i, level, title) in enumerate(heads):
        if level > a.depth:
            continue
        s, e = span(lines, heads, k)
        size = sum(len(x) + 1 for x in lines[s:e])
        print(f"{i + 1:5} {'  ' * (level - 1)}{title} ({size // 1000 or '<1'}k)")


def cmd_section(a):
    lines = resolve(a.file).read_text().splitlines()
    heads = headings(lines)
    budget = a.max
    for want in a.headings:
        words = want.lower().split()
        hits = [k for k, h in enumerate(heads) if all(w in h[2].lower() for w in words)]
        hits.sort(key=lambda k: (heads[k][2].lower() != want.lower(), len(heads[k][2])))
        if not hits:
            print(f"[no heading matching '{want}']")
            continue
        for k in (hits if a.all else hits[:1]):
            s, e = span(lines, heads, k)
            text = "\n".join(lines[s:e]).rstrip()
            if a.no_sub:
                nxt = next((h[0] for h in heads[k + 1:] if h[0] < e), e)
                text = "\n".join(lines[s:nxt]).rstrip()
            if len(text) > budget:
                text = text[:budget] + f"\n[… cut at {budget} chars; ask for a subsection]"
            budget -= len(text)
            print(f"[{a.file}:{s + 1}]\n{text}\n")
            if budget <= 0:
                return


def cmd_grep(a):
    lines = resolve(a.file).read_text().splitlines()
    heads = headings(lines)
    pat = re.compile(a.pattern, re.I)
    shown = 0
    for i, line in enumerate(lines):
        if pat.search(line) and not HEAD.match(line):
            h = [x for x in heads if x[0] < i]
            where = h[-1][2] if h else "-"
            print(f"{i + 1}|{where}|{line.strip()[:a.width]}")
            shown += 1
            if shown >= a.limit:
                break


def main():
    ap = argparse.ArgumentParser(prog="md.py", description="Read only the part of a Markdown file you need. FILE is a path or one of: profile, rules, tracker.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("toc", help="headings with line numbers and sizes")
    t.add_argument("file")
    t.add_argument("--depth", type=int, default=3)
    t.set_defaults(fn=cmd_toc)
    s = sub.add_parser("section", help="print sections whose heading contains all the given words")
    s.add_argument("file")
    s.add_argument("headings", nargs="+")
    s.add_argument("--all", action="store_true", help="every matching heading, not only the first")
    s.add_argument("--no-sub", action="store_true", help="leave out subsections")
    s.add_argument("--max", type=int, default=6000, help="total characters to print")
    s.set_defaults(fn=cmd_section)
    g = sub.add_parser("grep", help="matching lines with their section heading")
    g.add_argument("file")
    g.add_argument("pattern")
    g.add_argument("--limit", type=int, default=25)
    g.add_argument("--width", type=int, default=180)
    g.set_defaults(fn=cmd_grep)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
