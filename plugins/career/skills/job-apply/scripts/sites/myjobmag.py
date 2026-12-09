#!/usr/bin/env python3
import argparse
import html
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

BASE = "https://www.myjobmag.co.ke"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
DELAY = 1.5


def fetch(path):
    if "?" in path or path.startswith(("/apply-now", "/job-application", "/search")):
        raise SystemExit(f"refusing to fetch a path disallowed by robots.txt: {path}")
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=30) as r:
        final = r.geturl()
        return final, r.read().decode("utf-8", "replace")


def strip_tags(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>|</(p|li|div|h\d|tr)>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def parse_cards(page):
    cards = []
    for chunk in page.split('<li class="job-list-li')[1:]:
        m = re.search(r'<h2>\s*<a href="(/job/[^"]+)">(.*?)</a>', chunk, re.S)
        if not m:
            continue
        title = strip_tags(m.group(2))
        role, emp = (title.rsplit(" at ", 1) + [""])[:2] if " at " in title else (title, "")
        d = re.search(r'<li id="job-date">(.*?)</li>', chunk, re.S)
        date_text = strip_tags(d.group(1)) if d else ""
        dm = re.match(r"(\d{1,2}\s+[A-Za-z]+)\s*(.*)", date_text)
        sal = re.search(r'class="job-salary">(.*?)<', chunk, re.S)
        desc = re.search(r'<li class="job-desc">(.*?)</li>', chunk, re.S)
        cards.append({
            "site": "myjobmag",
            "url": BASE + m.group(1),
            "title": role.strip(),
            "employer": emp.strip(),
            "posted": dm.group(1) if dm else date_text,
            "location": dm.group(2).strip() if dm else "",
            "salary": strip_tags(sal.group(1)) if sal else None,
            "snippet": strip_tags(desc.group(1))[:160] if desc else "",
            "featured": "job-featured" in chunk[:40],
        })
    return cards


def cmd_collect(a):
    out, seen = [], set()
    for field in a.fields.split(","):
        for page in range(1, a.pages + 1):
            path = f"/jobs-by-field/{field.strip()}" + (f"/{page}" if page > 1 else "")
            final, body = fetch(path)
            if final.rstrip("/").endswith("/jobs-by-field"):
                print(f"unknown field slug: {field} (redirected to the field index)", file=sys.stderr)
                break
            cards = parse_cards(body)
            new = [c for c in cards if c["url"] not in seen]
            seen.update(c["url"] for c in new)
            out.extend(new)
            print(f"{path}: {len(cards)} cards", file=sys.stderr)
            if a.since and new and all(older_than(c["posted"], a.since) for c in new if not c["featured"]):
                break
            time.sleep(DELAY)
    if a.since:
        out = [c for c in out if not older_than(c["posted"], a.since)]
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")
    print(f"{len(out)} listings" + (f" posted on/after {a.since}" if a.since else ""), file=sys.stderr)


def older_than(posted, since):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import jobs
    d = jobs.parse_date(posted)
    return bool(d) and d.isoformat() < since


def section(text, start, ends):
    i = text.find(start)
    if i < 0:
        return ""
    j = min([k for k in (text.find(e, i + len(start)) for e in ends) if k > 0] or [len(text)])
    return text[i + len(start):j].strip()


def parse_detail(url, body, limit):
    text = strip_tags(body)
    a = text.find("View All Jobs at")
    if a >= 0:
        text = text[a:]
    text = text.split("Build your CV for free")[0]
    posted = re.search(r"Posted:\s*([A-Za-z]{3} \d{1,2}, \d{4})", strip_tags(body))
    expires = re.search(r"Expires:\s*([A-Za-z]{3} \d{1,2}, \d{4})", strip_tags(body))
    info = {}
    for key in ("Job Type", "Qualification", "Experience", "Location", "Job Field", "Salary Range"):
        m = re.search(re.escape(key) + r"\s*\n?\s*([^\n]+)", text)
        if m and not m.group(1).strip().startswith(("Job Type", "Qualification", "Experience", "Location", "Job Field", "Salary")):
            info[key] = m.group(1).strip()
    how_html = body[body.find("Method of Application"):] if "Method of Application" in body else ""
    how_html = how_html.split("Build your CV for free")[0]
    links = sorted(set(re.findall(r'href="((?:https?://|/apply-now/|mailto:)[^"]+)"', how_html)))
    emails = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", strip_tags(how_html))))
    desc = text
    for key in ("Check how your CV matches this job", "Method of Application"):
        desc = desc.split(key)[0]
    desc = re.sub(r"^View All Jobs at[^\n]*\n", "", desc).strip()
    return {
        "url": url,
        "posted": posted.group(1) if posted else None,
        "expires": expires.group(1) if expires else None,
        "expired": bool(re.search(r"(has expired|no longer accepting)", text, re.I)),
        "info": info,
        "apply_text": strip_tags(how_html.replace("Method of Application", "", 1))[:400],
        "apply_links": [BASE + l if l.startswith("/") else l for l in links],
        "apply_emails": emails,
        "description": desc[:limit] + (" …" if len(desc) > limit else ""),
        "full": desc,
    }


INFO_KEYS = ("Job Type", "Qualification", "Experience", "Location", "Job Field", "Salary Range")
REQ = re.compile(r"\n\s*(Requirements?\b|Qualifications?\b|Knowledge, experience|Key Competencies|Requisite|"
                 r"Role/person specification|Job specifications|Skills (?:and|&) Experience|What (?:we.re|we are) looking for|"
                 r"What you.ll (?:need|bring)|What skills do you need|Minimum (?:Requirements|Qualifications)|"
                 r"Academic qualifications|Who you are|About you|The Ideal Candidate|Person Specifications?)", re.I)


def body_only(desc):
    lines = desc.split("\n")
    i = 1
    while i < len(lines) and (lines[i].strip().startswith(INFO_KEYS) or not lines[i].strip()):
        i += 1
    return "\n".join(lines[i:])


def route(d):
    if d["apply_emails"]:
        return "email " + ", ".join(d["apply_emails"])
    m = re.search(r" on ([\w.-]+\.[a-z]{2,})", d["apply_text"])
    return (m.group(1) if m else (d["apply_links"][0] if d["apply_links"] else "?"))


def brief(d, limit):
    info = d["info"]
    head = " | ".join(x for x in (
        f"{d['posted'] or '?'} -> {d['expires'] or 'no deadline'}" + (" EXPIRED" if d["expired"] else ""),
        info.get("Experience"), info.get("Qualification"), info.get("Location"), info.get("Salary Range")) if x)
    text = "\n" + body_only(d["full"])
    m = REQ.search(text)
    req = text[m.start():] if m else text
    req = re.sub(r"\s*\n\s*", " / ", req.strip())
    return f"{d['url']}\n  {head}\n  APPLY: {route(d)}\n  REQ: {req[:limit]}{' …' if len(req) > limit else ''}"


def cmd_detail(a):
    urls = a.urls or [line.strip() for line in sys.stdin if line.strip()]
    out = []
    for i, u in enumerate(urls):
        path = "/" + u.split("myjobmag.co.ke/", 1)[-1].lstrip("/") if "myjobmag" in u else u
        final, body = fetch(path)
        d = parse_detail(BASE + path, body, a.limit)
        if a.brief:
            print(brief(d, a.limit))
        else:
            d.pop("full")
            d["route"] = route(d)
            out.append(d)
        if i < len(urls) - 1:
            time.sleep(DELAY)
    if not a.brief:
        json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
        sys.stdout.write("\n")


def main():
    ap = argparse.ArgumentParser(prog="myjobmag.py", description="Read MyJobMag Kenya listings over plain HTTP (robots.txt-allowed paths only).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="listing cards from one or more fields -> candidates JSON for jobs.py filter")
    c.add_argument("--fields", default="information-technology,research-data-analysis")
    c.add_argument("--pages", type=int, default=2)
    c.add_argument("--since", help="YYYY-MM-DD; keep listings posted on or after this date and stop paging past it")
    c.set_defaults(fn=cmd_collect)
    d = sub.add_parser("detail", help="compact detail for job URLs (args or stdin, one per line)")
    d.add_argument("urls", nargs="*")
    d.add_argument("--limit", type=int, default=2500, help="max description characters per job (requirements characters with --brief)")
    d.add_argument("--brief", action="store_true", help="text: dates, experience, route and the requirements section only (use --limit ~1200)")
    d.set_defaults(fn=cmd_detail)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
