#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import sys

import common

CFG = common.load_config()

CAPS = [
    {"id": "sweep", "name": "Job sweeps", "say": "run a job sweep", "what": "Find, triage and queue new roles on your default sites."},
    {"id": "multi-site", "name": "Several sites in one run", "say": "sweep all sites", "what": "Each site in its own tab and pacing, one combined queue."},
    {"id": "review", "name": "Fit review of one posting", "say": "is this a fit? <link>", "what": "Requirement-by-requirement fit and a pay check for a single posting."},
    {"id": "pay-check", "name": "Pay check", "say": "how much does <employer> pay for this?", "what": "Glassdoor and market pay against your minimum before any CV is written."},
    {"id": "general-cv", "name": "General CV", "say": "make me a general <role> CV", "what": "A reusable CV for a role family, not tied to one job."},
    {"id": "reminders", "name": "Deadline reminders", "say": "remind me about the long ones", "what": "Skipped or paused applications are reminded until their deadline passes."},
    {"id": "readiness", "name": "Readiness audit", "say": "what's holding my applications back?", "what": "Gaps outside any one application (documents, LinkedIn, GitHub, metrics), one reminder at a time."},
    {"id": "fields", "name": "Adjacent and pivot fields", "say": "suggest adjacent and pivot fields", "what": "Extra search tracks beyond your own field."},
    {"id": "opportunities", "name": "Opportunities beyond jobs", "say": "find scholarships / fellowships / programs for me", "what": "Scholarships, fellowships, grants, government, church and community programs, tracked with deadlines."},
    {"id": "whatsapp", "name": "WhatsApp groups and channels", "say": "sweep WhatsApp", "what": "Read job posts in your WhatsApp groups and channels (read-only)."},
    {"id": "add-site", "name": "Add any job site", "say": "add <site> as a job source", "what": "A new site adapter from one supervised run."},
    {"id": "log", "name": "Outcome log", "say": "<employer> invited me to interview", "what": "Tracker and ledger updated; the profile learns from outcomes."},
    {"id": "profile-update", "name": "Profile updates", "say": "add my new job / project to my profile", "what": "Keeps the master profile, the source for every CV, current."},
]


def state_path():
    return common.workspace(CFG) / ".job-apply-state.json"


def load_state():
    p = state_path()
    return json.loads(p.read_text()) if p.exists() else {}


def save_state(s):
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, indent=2) + "\n")


def read_json(key):
    try:
        p = common.ws_file(CFG, key)
        return json.loads(p.read_text()) if p.exists() else None
    except (KeyError, ValueError):
        return None


def probes():
    ledger = read_json("ledger") or {}
    items = ledger.get("items", []) if isinstance(ledger, dict) else []
    sites = {i.get("site") for i in items}
    fields = read_json("fields") or {}
    out = {
        "sweep": bool(items),
        "multi-site": len(sites - {None}) > 1,
        "reminders": any(i.get("remind") for i in items),
        "readiness": bool((read_json("readiness") or {}).get("items")),
        "fields": any(f.get("status") == "approved" for t in ("adjacent", "pivot") for f in fields.get(t, [])),
        "opportunities": bool((read_json("opportunities") or {}).get("items")),
        "whatsapp": "whatsapp" in sites,
    }
    return out


def used(state):
    u = dict(probes())
    for k in state.get("used", []):
        u[k] = True
    return u


def cmd_list(a):
    u = used(load_state())
    for c in CAPS:
        mark = "used" if u.get(c["id"]) else ("unused" if c["id"] in u else "  ?")
        print(f"{mark:6} {c['name']:32} say \"{c['say']}\": {c['what']}")


def cmd_tip(a):
    s = load_state()
    now = common.today(CFG)
    last = s.get("tip_date")
    if last and dt.date.fromisoformat(last) + dt.timedelta(days=a.every) > now and not a.force:
        return
    u = used(s)
    shown = s.get("tips_shown", {})
    pool = [c for c in CAPS if not u.get(c["id"])]
    if not pool:
        return
    pool.sort(key=lambda c: (0 if c["id"] in u else 1, shown.get(c["id"], "")))
    c = pool[0]
    shown[c["id"]] = now.isoformat()
    s.update(tips_shown=shown, tip_date=now.isoformat())
    save_state(s)
    print(f"Did you know? {c['name']}: {c['what']} Say \"{c['say']}\".")


def cmd_used(a):
    ids = {c["id"] for c in CAPS}
    bad = [i for i in a.ids if i not in ids]
    if bad:
        sys.exit("unknown id(s): " + ", ".join(bad))
    s = load_state()
    s["used"] = sorted(set(s.get("used", [])) | set(a.ids))
    save_state(s)
    print("marked used: " + ", ".join(a.ids))


def main():
    ap = argparse.ArgumentParser(prog="capabilities.py", description="What the skill can do, and a gentle tip about features not used yet.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list", help="every capability, marked used/unused where it can be told from the workspace")
    s.set_defaults(fn=cmd_list)
    s = sub.add_parser("tip", help="one unused capability, at most every --every days")
    s.add_argument("--every", type=int, default=5)
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_tip)
    s = sub.add_parser("used", help="record that capabilities were used (for ones the workspace can't show)")
    s.add_argument("ids", nargs="+")
    s.set_defaults(fn=cmd_used)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
