#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CFG = common.load_config()
DEFAULT = {"budget": 40, "daily_cap": 80, "gap": (8, 15), "cooldown_days": 3}

EXIT_GO, EXIT_WAIT, EXIT_BUDGET, EXIT_BLOCKED = 0, 3, 4, 6


def state_dir(site):
    base = Path(os.environ.get("JOB_APPLY_STATE_DIR", Path.home() / ".local/state/job-apply"))
    d = base / "pace" / site
    d.mkdir(parents=True, exist_ok=True)
    return d


def now():
    return dt.datetime.now(common.tz(CFG))


def cfg(site):
    for meta in common.site_adapters():
        if meta["key"] == site:
            return {**DEFAULT, **meta["pace"]}
    return DEFAULT


def log_path(site, day=None):
    return state_dir(site) / f"{(day or now().date()).isoformat()}.jsonl"


def events(site, day=None):
    p = log_path(site, day)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def append(site, rec):
    rec = {"t": now().isoformat(timespec="seconds"), **rec}
    with log_path(site).open("a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def cooldown_file(site):
    return state_dir(site) / ".cooldown"


def active_cooldown(site):
    p = cooldown_file(site)
    if not p.exists():
        return None
    until = dt.date.fromisoformat(p.read_text().split()[0])
    if until <= now().date():
        p.unlink()
        return None
    return until


def open_sweep(evts):
    starts = [i for i, e in enumerate(evts) if e["kind"] == "start"]
    if not starts:
        return None
    last = starts[-1]
    if any(e["kind"] in ("end", "stop") for e in evts[last:]):
        return None
    return evts[last:]


def cmd_start(a):
    until = active_cooldown(a.site)
    if until:
        print(f"BLOCKED cooldown until {until} ({cooldown_file(a.site).read_text().strip()})")
        sys.exit(EXIT_BLOCKED)
    evts = events(a.site)
    if open_sweep(evts):
        print("BLOCKED a sweep is still open today; run end first")
        sys.exit(EXIT_BLOCKED)
    loads_today = sum(1 for e in evts if e["kind"] == "load")
    c = cfg(a.site)
    if loads_today >= c["daily_cap"]:
        print(f"BLOCKED daily cap reached ({loads_today}/{c['daily_cap']} page loads)")
        sys.exit(EXIT_BLOCKED)
    append(a.site, {"kind": "start"})
    print(f"STARTED {a.site}: budget {c['budget']} loads this sweep, {c['daily_cap'] - loads_today} left today, gap {c['gap'][0]}-{c['gap'][1]}s")


def cmd_next(a):
    evts = events(a.site)
    sweep = open_sweep(evts)
    if not sweep:
        print("BLOCKED no open sweep; run start first")
        sys.exit(EXIT_BLOCKED)
    c = cfg(a.site)
    loads = [e for e in sweep if e["kind"] == "load"]
    today = sum(1 for e in evts if e["kind"] == "load")
    if len(loads) >= c["budget"] or today >= c["daily_cap"]:
        print(f"BUDGET {len(loads)}/{c['budget']} this sweep, {today}/{c['daily_cap']} today")
        sys.exit(EXIT_BUDGET)
    last = loads[-1] if loads else sweep[0]
    elapsed = (now() - dt.datetime.fromisoformat(last["t"])).total_seconds()
    need = last.get("next_gap", 0) if loads else 0
    if elapsed < need:
        if a.wait:
            time.sleep(need - elapsed + 0.5)
        else:
            print(f"WAIT {int(need - elapsed) + 1}")
            sys.exit(EXIT_WAIT)
    gap = random.randint(*c["gap"])
    append(a.site, {"kind": "load", "what": a.what, "url": a.url, "next_gap": gap})
    print(f"GO ({len(loads) + 1}/{c['budget']})")


def cmd_stop(a):
    c = cfg(a.site)
    until = now().date() + dt.timedelta(days=c["cooldown_days"])
    cooldown_file(a.site).write_text(f"{until.isoformat()} {a.reason}\n")
    append(a.site, {"kind": "stop", "reason": a.reason})
    print(f"STOPPED {a.site}: cooldown until {until}. Reason: {a.reason}")


def cmd_end(a):
    evts = events(a.site)
    sweep = open_sweep(evts)
    if not sweep:
        print("no open sweep")
        return
    append(a.site, {"kind": "end"})
    loads = [e for e in sweep if e["kind"] == "load"]
    c = cfg(a.site)
    gaps = []
    for x, y in zip(loads, loads[1:]):
        gaps.append((dt.datetime.fromisoformat(y["t"]) - dt.datetime.fromisoformat(x["t"])).total_seconds())
    too_fast = [g for g in gaps if g < c["gap"][0]]
    kinds = {}
    for e in loads:
        kinds[e["what"]] = kinds.get(e["what"], 0) + 1
    status = "PASS" if not too_fast and len(loads) <= c["budget"] else "FAIL"
    print(f"Pacing {status} · {a.site} · {len(loads)}/{c['budget']} loads {kinds} · "
          f"min gap {min(gaps):.0f}s" if gaps else f"Pacing {status} · {a.site} · {len(loads)}/{c['budget']} loads {kinds}")
    if too_fast:
        print(f"  {len(too_fast)} loads closer than {c['gap'][0]}s")


def cmd_status(a):
    until = active_cooldown(a.site)
    evts = events(a.site)
    today = sum(1 for e in evts if e["kind"] == "load")
    print(json.dumps({"site": a.site, "cooldown_until": until.isoformat() if until else None,
                      "open_sweep": bool(open_sweep(evts)), "loads_today": today, **cfg(a.site)}))


def main():
    ap = argparse.ArgumentParser(prog="pace.py", description="Per-site page-load pacing and cooldowns for job sweeps.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("start", cmd_start), ("end", cmd_end), ("status", cmd_status)):
        p = sub.add_parser(name)
        p.add_argument("--site", required=True)
        p.set_defaults(fn=fn)
    p = sub.add_parser("next")
    p.add_argument("--site", required=True)
    p.add_argument("what", choices=["search", "view", "apply", "scroll", "page"])
    p.add_argument("--url", default="")
    p.add_argument("--wait", action="store_true", help="sleep until the gap has passed instead of printing WAIT")
    p.set_defaults(fn=cmd_next)
    p = sub.add_parser("stop")
    p.add_argument("--site", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(fn=cmd_stop)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
