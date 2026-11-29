#!/usr/bin/env python3
import argparse
import json
import os
import platform
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

TEMPLATE_FILES = {
    "master-profile.md": "profile",
    "application-answers.md": None,
    "application-tracker.md": "tracker",
}


def install_scope():
    home = Path.home()
    skill = common.SKILL_DIR
    personal = home / ".claude" / "skills" / "job-apply"
    if personal.exists():
        return "system-wide", f"personal skill at {personal}"
    settings = home / ".claude" / "settings.json"
    try:
        enabled = json.loads(settings.read_text()).get("enabledPlugins", {})
    except Exception:
        enabled = {}
    for name, on in enabled.items():
        if on and name.split("@")[0] == "career":
            return "system-wide", f"plugin {name} enabled in {settings}"
    parts = skill.parts
    if ".claude" in parts and "skills" in parts:
        return "project-only", f"project skill at {skill}"
    return "unknown", f"loaded from {skill}"


def cmd_init(a):
    cfg_path = common.config_path()
    ws = Path(a.workspace).expanduser().resolve()
    ws.mkdir(parents=True, exist_ok=True)
    for d in ("customized-cvs", "job-reviews", "application-drafts"):
        (ws / d).mkdir(exist_ok=True)
    created, kept = [], []
    for name in TEMPLATE_FILES:
        dst = ws / name
        if dst.exists():
            kept.append(name)
        else:
            shutil.copy(common.TEMPLATES_DIR / name, dst)
            created.append(name)
    css = ws / "customized-cvs" / "cv-template.css"
    if css.exists():
        kept.append("customized-cvs/cv-template.css")
    else:
        shutil.copy(common.TEMPLATES_DIR / "cv-template.css", css)
        created.append("customized-cvs/cv-template.css")
    if cfg_path.exists() and not a.force:
        print(f"config exists, left unchanged: {cfg_path} (use --force to overwrite)")
    else:
        cfg = json.loads((common.TEMPLATES_DIR / "config.example.json").read_text())
        cfg["workspace"] = str(ws)
        if a.name:
            cfg["candidate_name"] = a.name
        if a.country:
            cfg["market"]["country"] = a.country
        if a.city:
            cfg["market"]["city"] = a.city
        if a.timezone:
            cfg["market"]["timezone"] = a.timezone
        if a.currency:
            cfg["market"]["currency"] = a.currency
            cfg["minimum_pay"]["currency"] = a.currency
        if a.min_pay is not None:
            cfg["minimum_pay"]["amount"] = int(a.min_pay) if float(a.min_pay).is_integer() else a.min_pay
        if a.browser:
            cfg["browser"]["name"] = a.browser
        if a.sites:
            cfg["sites"]["default"] = a.sites.split(",")[:1]
            cfg["sites"]["enabled"] = a.sites.split(",")
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(cfg, indent=2) + "\n")
        print(f"config written: {cfg_path}")
    print(f"workspace: {ws}")
    if created:
        print("created: " + ", ".join(created))
    if kept:
        print("already present, not touched: " + ", ".join(kept))
    print("next: fill in master-profile.md (or give Claude your CV/LinkedIn PDF to draft it), then run doctor")


def check(label, ok, detail=""):
    mark = "ok  " if ok else "TODO"
    print(f"  [{mark}] {label}{(': ' + detail) if detail else ''}")
    return ok


def profile_status(path):
    if not path.exists():
        return False, "missing"
    text = path.read_text()
    if "<Your Name>" in text or "TEMPLATE" in text[:400]:
        return False, "still the template; build it (say 'build my master profile')"
    heads = [l.lower() for l in text.splitlines() if l.startswith("## ")]
    needed = {"target roles": ("target role",), "experience": ("experience",), "projects": ("project",),
              "skills": ("skill",), "application answers": ("application answers", "application facts")}
    missing = [k for k, keys in needed.items() if not any(any(x in h for x in keys) for h in heads)]
    if missing:
        return False, f"{path.name} lacks sections: {', '.join(missing)}"
    return True, str(path)


def cmd_doctor(a):
    cfg = common.load_config()
    print("job-apply status")
    print()
    print("Configuration")
    if not check("config file", cfg["_exists"], cfg["_path"] if cfg["_exists"] else f"not found at {cfg['_path']}"):
        print()
        print("First run: ask the user for a workspace folder (where CVs, reviews and the tracker live), their")
        print("name, country/city, currency and minimum acceptable pay, then run:")
        print(f"  python3 {common.SKILL_DIR}/scripts/setup.py init --workspace <folder> --name '<Name>' \\")
        print("    --country <Country> --city <City> --timezone <Area/City> --currency <CUR> --min-pay <amount> --browser <Chrome|Brave|Edge>")
    ws = common.workspace(cfg)
    check("workspace", ws.exists(), str(ws))
    ok, detail = profile_status(common.ws_file(cfg, "profile"))
    check("master profile", ok, detail)
    for f in cfg["files"].get("evidence", []):
        check("evidence file", (ws / f).exists(), f)
    for f in cfg["files"].get("rules", []):
        check("answers / standing rules", (ws / f.split("#")[0]).exists(), f)
    check("application tracker", common.ws_file(cfg, "tracker").exists(), cfg["files"]["tracker"])
    check("CV stylesheet", common.ws_file(cfg, "cv_stylesheet").exists(), cfg["files"]["cv_stylesheet"])
    mp = cfg["minimum_pay"]
    check("minimum pay", mp.get("amount") is not None,
          f"{mp.get('amount')} {mp.get('currency')} per {mp.get('period')}" if mp.get("amount") is not None else "not set; pay checks will report 'unknown'")
    mk = cfg["market"]
    check("market", bool(mk.get("country")), f"{mk.get('city') or '-'}, {mk.get('country') or '-'} · {mk.get('timezone')} · {mk.get('currency') or '-'}")
    print()
    print("Job sites (adapters in references/sites/)")
    enabled = cfg["sites"].get("enabled") or []
    default = cfg["sites"].get("default") or []
    for s in common.site_adapters():
        flags = []
        if s["key"] in default:
            flags.append("default")
        if enabled and s["key"] not in enabled:
            flags.append("disabled in config")
        if s.get("signed_in", "").lower() in ("yes", "true"):
            flags.append("needs sign-in, paced")
        print(f"  - {s['key']:<10} {s.get('name', '')} · {s.get('market', '')} · {s.get('status', '')}"
              + (f" · {', '.join(flags)}" if flags else ""))
    print("  Add a site: copy references/sites/_template.md to <key>.md and follow references/sites/README.md")
    print()
    print("Installation")
    scope, detail = install_scope()
    check(f"installed {scope}", scope == "system-wide", detail)
    if scope != "system-wide":
        print("  Suggest installing system-wide so the skill works in every session (see the repo README).")
    print()
    print("Browser (Claude checks this with the extension; this script cannot)")
    name = cfg["browser"].get("name") or "your chosen browser"
    print(f"  - Claude in Chrome extension installed and signed in, in {name}, and connected to Claude Code")
    signed = [s["name"] for s in common.site_adapters()
              if s.get("signed_in", "").lower() in ("yes", "true") and (not enabled or s["key"] in enabled)]
    if signed:
        print(f"  - Signed in, in {name}, to: {', '.join(signed)} (and your webmail for email applications)")
    print()
    print("Tools")
    check("python", sys.version_info >= (3, 9), platform.python_version())
    sys.path.insert(0, str(common.SKILL_DIR / "scripts"))
    import render_cv
    b = render_cv.find_browser()
    check("browser for PDF rendering", bool(b), b or "install Chrome, Chromium, Brave or Edge")
    check("pdfinfo/pdftotext (poppler)", bool(shutil.which("pdfinfo") and shutil.which("pdftotext")),
          "optional; enables page and header checks")


def cmd_sites(a):
    for s in common.site_adapters():
        print(json.dumps({k: v for k, v in s.items() if k != "file"}))


def main():
    ap = argparse.ArgumentParser(prog="setup.py", description="job-apply setup and status.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init", help="create a workspace from templates and write the config")
    i.add_argument("--workspace", required=True)
    i.add_argument("--name")
    i.add_argument("--country")
    i.add_argument("--city")
    i.add_argument("--timezone")
    i.add_argument("--currency")
    i.add_argument("--min-pay", type=float)
    i.add_argument("--browser")
    i.add_argument("--sites", help="comma-separated site keys; the first is the default")
    i.add_argument("--force", action="store_true")
    i.set_defaults(fn=cmd_init)
    sub.add_parser("doctor", help="show configuration, available sites and install scope").set_defaults(fn=cmd_doctor)
    sub.add_parser("sites", help="list site adapters as JSON").set_defaults(fn=cmd_sites)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
