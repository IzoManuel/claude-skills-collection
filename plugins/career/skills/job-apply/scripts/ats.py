#!/usr/bin/env python3
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

TERMS = """
python django flask fastapi "django rest framework" drf java spring kotlin "jetpack compose" android ios swift
javascript typescript node node.js nestjs express react "react native" next.js vue vue.js nuxt angular svelte
php laravel symfony wordpress ruby rails go golang rust "c#" .net "asp.net" c++ scala elixir
html css sass tailwind bootstrap pwa
sql postgresql postgres mysql mariadb "sql server" mssql oracle sqlite mongodb redis dynamodb elasticsearch cassandra firebase supabase
"data modelling" "data modeling" etl "data pipelines" "data warehouse" airflow spark kafka dbt "power bi" tableau pandas numpy
aws azure gcp "google cloud" lambda "api gateway" s3 ec2 ecs eks fargate rds cloudfront route53 iam cloudwatch "step functions" sns sqs ses eventbridge appsync bedrock sagemaker
cloudformation sam terraform ansible pulumi "infrastructure as code" iac
docker kubernetes k8s helm "docker compose" containers containerization
"ci/cd" ci cd jenkins "github actions" gitlab "gitlab ci" circleci codebuild codepipeline argocd gitops
linux bash shell windows "windows server" "active directory" nginx apache networking dns vpn firewall cloudflare "zero trust" virtualization vmware proxmox "bare metal" "on-premises" "on-prem"
monitoring logging prometheus grafana "elk" datadog "new relic" sentry observability
security "owasp" "penetration testing" siem soc "identity and access management" oauth jwt sso saml encryption
git github gitlab bitbucket jira confluence agile scrum kanban "code review" tdd "unit testing" "integration testing" "end-to-end" e2e pytest jest cypress playwright selenium "test automation" qa
"rest" "rest api" "restful" graphql grpc websockets webhooks microservices "event-driven" serverless "system design" "api design"
"machine learning" "artificial intelligence" ai llm llms "generative ai" openai claude "prompt engineering" rag langchain nlp "computer vision" "vector database"
stripe "payment" "payments" mpesa "m-pesa" crm erp salesforce hubspot gohighlevel odoo sap
"project management" "stakeholder management" "technical documentation" mentoring mentorship "team lead" leadership
"""


def vocab():
    return [t.strip('"').lower() for t in re.findall(r'"[^"]+"|\S+', TERMS)]


def has(term, text):
    t = re.escape(term)
    return re.search(rf"(?<![\w.#+-]){t}(?![\w#+-])", text, re.I) is not None


def job_terms(job_text):
    return [t for t in dict.fromkeys(vocab()) if has(t, job_text)]


def pdf_text(path):
    if not shutil.which("pdftotext"):
        return None
    return subprocess.run(["pdftotext", "-raw", str(path), "-"], capture_output=True, text=True).stdout


def coverage(cv_text, job_text):
    terms = job_terms(job_text)
    hit = [t for t in terms if has(t, cv_text)]
    miss = [t for t in terms if t not in hit]
    return terms, hit, miss


def title_words(job_text):
    first = next((ln.strip() for ln in job_text.splitlines() if ln.strip()), "")
    first = re.sub(r"^(title|role|position)\s*:\s*", "", first, flags=re.I)
    return first


def profile_text():
    try:
        import common
        cfg = common.load_config()
        p = common.ws_file(cfg, "profile")
        return p.read_text() if p.exists() else ""
    except Exception:
        return ""


def evidence(term, profile):
    head = ""
    for ln in profile.splitlines():
        s = ln.strip()
        if s.startswith("#"):
            head = s.lstrip("# ").strip()
            continue
        if s and has(term, s):
            return f"[{head[:40]}] " + s.lstrip("-* ").strip()[:120]
    return None


def suggestions(miss, profile):
    out = []
    for term in miss:
        ev = evidence(term, profile)
        out.append((term, ev))
    return out


def result(text, job_text, md_name, profile=None):
    terms, hit, miss = coverage(text, job_text)
    if not terms:
        return None
    r = {"coverage": round(100 * len(hit) / len(terms)), "hit": len(hit), "total": len(terms), "missing": miss, "cv": md_name}
    if profile:
        r["gaps"] = [t for t, ev in suggestions(miss, profile) if not ev]
    return r


def record(ref, text, job_text, md_name):
    r = result(text, job_text, md_name, profile_text())
    if not r:
        return "ats not recorded: no known job terms in the ad"
    import jobs
    return jobs.record_ats(ref, r)


def parse_checks(text, md_text):
    out = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    name = re.search(r"^#\s+(.+)$", md_text, re.M)
    if name and lines and lines[0] != name.group(1).strip():
        out.append(("WARN", "ats order", f"first text line is '{lines[0][:40]}', not the name"))
    heads = {h.lower() for h in re.findall(r"^##\s+(.+)$", md_text, re.M)}
    need = {"experience": r"experience|employment|work history", "education": r"education", "skills": r"skills"}
    missing = [k for k, rx in need.items() if not any(re.search(rx, h) for h in heads)]
    out.append(("FAIL" if missing else "PASS", "ats headings",
                "missing standard section: " + ", ".join(missing) if missing else "experience, education, skills present"))
    header = next((ln for ln in md_text.splitlines()[1:] if ln.strip()), "")
    hidden = [lbl for lbl, url in re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", header)
              if not re.search(r"[\w-]+\.[a-z]{2,}/", lbl)]
    out.append(("FAIL" if hidden else "PASS", "ats links",
                "link text hides the URL from text-only parsers: " + ", ".join(hidden) + " (write the URL as the link text, e.g. [linkedin.com/in/you](https://...))"
                if hidden else "profile URLs visible as text"))
    if re.search(r"[-]", text):
        out.append(("WARN", "ats glyphs", "private-use glyphs (icon fonts) in the text layer"))
    return out


def keyword_checks(cv_text, job_text, md_text):
    out = []
    terms, hit, miss = coverage(cv_text, job_text)
    if terms:
        pct = round(100 * len(hit) / len(terms))
        status = "PASS" if pct >= 70 else ("WARN" if pct >= 50 else "FAIL")
        out.append((status, "ats keywords", f"{len(hit)}/{len(terms)} job terms in the CV ({pct}%)"
                    + (f"; missing: {', '.join(miss)}" if miss else "")))
    title = title_words(job_text)
    if title:
        summary = "\n".join(md_text.splitlines()[:6]).lower()
        words = [w for w in re.findall(r"[a-z+#.]+", title.lower()) if len(w) > 2 and w not in {"and", "the", "for", "with", "senior", "junior", "mid"}]
        found = [w for w in words if w in summary]
        ok = len(found) >= max(1, len(words) - 1)
        out.append(("PASS" if ok else "WARN", "ats title", f"job title '{title}'" + ("" if ok else f": summary lacks {', '.join(w for w in words if w not in found)}")))
    return out


def main():
    ap = argparse.ArgumentParser(prog="ats.py", description="Check a rendered CV the way an applicant tracking system reads it.")
    ap.add_argument("cv", help="the CV markdown (its PDF must sit next to it)")
    ap.add_argument("--job", help="text file with the job ad; first line is the job title")
    ap.add_argument("--record", metavar="JOB", help="save the keyword result on this ledger listing (URL or employer/role words)")
    ap.add_argument("--no-evidence", action="store_true", help="skip looking up missing terms in the master profile")
    a = ap.parse_args()
    md = Path(a.cv)
    pdf = md.with_suffix(".pdf")
    if not pdf.exists():
        sys.exit(f"no PDF at {pdf}; run render_cv.py first")
    text = pdf_text(pdf)
    if text is None:
        sys.exit("pdftotext not found (install poppler-utils)")
    md_text = md.read_text()
    res = parse_checks(text, md_text)
    if a.job:
        res += keyword_checks(text, Path(a.job).read_text(), md_text)
    for s, k, m in res:
        print(f"{s:5} {k}: {m}")
    if a.job and not a.no_evidence:
        _, _, miss = coverage(text, Path(a.job).read_text())
        prof = profile_text()
        if miss and prof:
            print("Missing terms, checked against the master profile:")
            for term, ev in suggestions(miss, prof):
                print(f"  ADD?  {term}: profile says \"{ev}\"" if ev else f"  GAP   {term}: no evidence in the profile, leave it out")
    if a.job and a.record:
        print(record(a.record, text, Path(a.job).read_text(), md.name))
    sys.exit(1 if any(s == "FAIL" for s, _, _ in res) else 0)


if __name__ == "__main__":
    main()
