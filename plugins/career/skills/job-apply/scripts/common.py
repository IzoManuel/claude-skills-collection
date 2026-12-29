import datetime as dt
import json
import os
import re
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SITES_DIR = SKILL_DIR / "references" / "sites"
TEMPLATES_DIR = SKILL_DIR / "templates"

DEFAULTS = {
    "workspace": "~/job-search",
    "candidate_name": "",
    "files": {
        "profile": "master-profile.md",
        "evidence": [],
        "rules": ["application-answers.md"],
        "tracker": "application-tracker.md",
        "ledger": "job-ledger.json",
        "readiness": "readiness.json",
        "fields": "fields.json",
        "opportunities": "opportunities.json",
        "cv_dir": "customized-cvs",
        "cv_stylesheet": "customized-cvs/cv-template.css",
        "reviews_dir": "job-reviews",
        "drafts_dir": "application-drafts",
    },
    "cv_filename": "{name}-{company}-{role}",
    "market": {"country": "", "city": "", "timezone": "UTC", "currency": ""},
    "minimum_pay": {"amount": None, "currency": "", "period": "month"},
    "sites": {"default": [], "enabled": []},
    "browser": {"name": "", "pdf_binary": None},
    "search": {"keywords": []},
    "triage": {
        "exclude_title": [
            "intern", "internship", "attachment", "graduate trainee", "lecturer", "tutorial fellow",
            "teacher", "tutor", "director", "head of", "chief", "vice president", "enumerator",
            "supervisor", "driver", "cleaner", "security guard", "nurse", "accountant", "sales",
            "account manager", "call centre", "call center", "data entry", "receptionist",
        ],
        "include_title": [],
    },
}


def config_path():
    env = os.environ.get("JOB_APPLY_CONFIG")
    if env:
        return Path(env).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "job-apply" / "config.json"


def merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_config(required=False):
    p = config_path()
    if p.exists():
        cfg = merge(DEFAULTS, json.loads(p.read_text()))
        cfg["_path"] = str(p)
        cfg["_exists"] = True
    else:
        if required:
            raise SystemExit(f"No job-apply config at {p}. Run: python3 {SKILL_DIR}/scripts/setup.py init --workspace <folder>")
        cfg = merge(DEFAULTS, {})
        cfg["_path"] = str(p)
        cfg["_exists"] = False
    legacy = os.environ.get("JOB_APPLY_CAREER_DIR")
    if legacy:
        cfg["workspace"] = legacy
    return cfg


def workspace(cfg):
    return Path(cfg["workspace"]).expanduser()


def ws_file(cfg, key):
    return workspace(cfg) / cfg["files"][key]


def tz(cfg):
    name = cfg["market"].get("timezone") or "UTC"
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        m = re.fullmatch(r"UTC([+-]\d{1,2})", name)
        return dt.timezone(dt.timedelta(hours=int(m.group(1)))) if m else dt.timezone.utc


def today(cfg):
    override = os.environ.get("JOB_APPLY_TODAY")
    if override:
        return dt.date.fromisoformat(override)
    return dt.datetime.now(tz(cfg)).date()


def front_matter(path):
    text = Path(path).read_text()
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    meta = {}
    for line in text[3:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta


def parse_pace(value):
    out = {}
    for part in (value or "").split():
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        if "-" in v:
            a, b = v.split("-", 1)
            out[k] = (int(a), int(b))
        else:
            out[k] = int(v)
    return out


def site_adapters():
    sites = []
    for p in sorted(SITES_DIR.glob("*.md")):
        if p.name in ("README.md", "_template.md"):
            continue
        meta = front_matter(p)
        if not meta.get("key"):
            continue
        meta["file"] = str(p)
        meta["pace"] = parse_pace(meta.get("pace"))
        sites.append(meta)
    return sites
