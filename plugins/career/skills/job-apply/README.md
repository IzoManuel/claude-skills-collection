# job-apply

A job-search assistant for Claude Code. It finds jobs on the sites you choose, checks each one
honestly against your own profile and your minimum pay, writes a tailored CV per job, fills in the
application, and **stops before every final Submit/Send** so you approve each one.

## What it does

| You say | It does |
|---|---|
| "set up job-apply" / "what can you do?" | Checks your setup, lists the job sites available, and walks you through first-time setup |
| "build my master profile" / "update my profile" | Builds your private master profile from your CV, LinkedIn PDF, repositories and a short interview, and has you verify it |
| "make me a CV" | Writes a general CV for one of your target role families (Markdown → HTML → PDF) |
| "run a job sweep" / "daily check" | Sweeps your default sites for new listings, skips ones it has seen, triages by title, reviews the promising ones, checks pay on Glassdoor, prepares a CV per role and fills the forms, then shows you a queue to approve |
| "check LinkedIn" / "both" | Sweeps only the named site(s) |
| "is this a fit?" + a link or pasted posting | Writes a fit review: requirements present or missing, fit class, pay check |
| "tailor my CV for …" / "apply to this" | Prepares the CV (and email or letter if needed) and fills the application up to the final button |
| "submit the Acme one" | Re-checks the form, submits, verifies the confirmation, updates the tracker |
| "I got an interview at Acme" | Updates the tracker |
| "add BrighterMonday as a job source" | Writes a new site adapter from a supervised first run |

## Safety by design

- **You approve every submission**, one application at a time. "Apply to all" isn't enough.
- **No invented facts.** Everything on a CV or form comes from your master profile or from you.
- **No secrets.** It never types passwords, one-time codes, payment details or ID numbers; you sign in
  and type those yourself.
- **Stops on CAPTCHAs, security checks and fee requests** and hands them to you.
- **Signed-in sites are paced** (LinkedIn by default: 40 page loads per sweep, 80 per day, 12–25 s
  apart, a week's pause after any security check), and it never messages, connects, follows or edits
  your profile.

Automating sites you're signed in to can still break a site's terms. Use your own account only if
you're comfortable with that.

## Requirements

- Claude Code, with this skill installed (system-wide recommended; see the repository README). The
  **Claude desktop app (Code tab)** is the best place to run it: you can watch the browser work, open
  the CV and review links directly, and approve each step. The `claude` CLI in a terminal works the
  same way.
- The **Claude in Chrome** browser extension, installed and signed in, in the browser you choose
  (see Browser setup below).
- Signed in, in that same browser, to the sites that need an account (LinkedIn, your webmail).
- Python 3.9+ (standard library only).
- A Chromium browser installed locally for PDF rendering (the same one is fine).
- Optional: `poppler-utils` (`pdfinfo`, `pdftotext`) for page-count and header checks on PDFs.

## Browser setup (do this first)

The skill works in **your own browser**, through Anthropic's Claude in Chrome extension, so it can use
the sites you're already signed in to. It never types your passwords.

1. **Pick one browser** for job hunting: Google Chrome, Brave, Microsoft Edge or another
   Chromium-based browser. Use the same one every time.
2. **Install the Claude in Chrome extension** in that browser from the Chrome Web Store (Brave and
   Edge can install Chrome Web Store extensions too).
3. **Sign in to the extension** with the same Claude account you use for Claude Code.
4. **Connect it to Claude Code** and check it shows as connected (in Claude Code, ask "which browsers
   are connected?"). If several browsers are connected, put the one you chose in the config
   (`browser.name`) so the skill always picks it.
5. **Sign in to the sites that need an account, in that same browser:**
   - **LinkedIn**: required. Signed-out visitors see a "Sign in to view more jobs" wall and can't use
     Easy Apply.
   - **Your webmail** (Gmail, Outlook, …): needed for jobs that ask you to apply by email; the skill
     prepares the email as a draft there.
   - **Employer portals** (Workday, SuccessFactors and similar): sign in when the skill asks; it
     pauses and waits for you.
   - Public job boards such as MyJobMag don't need an account.

If the extension isn't connected, the skill can still read public job listings, but it stops before
anything that needs your accounts and asks you to connect it.

## First run

Ask Claude "set up job-apply". It runs `scripts/setup.py doctor`, asks a few questions, and runs
`scripts/setup.py init`, which creates:

```
<your workspace>/
  master-profile.md          your facts: identity, target roles + search keywords, experience, projects, skills, application answers
  application-answers.md     your standing rules ("always leave marketing opt-ins unticked", ...)
  application-tracker.md     one row per role
  customized-cvs/cv-template.css
  customized-cvs/            tailored CVs (Markdown, HTML, PDF)
  job-reviews/               fit reviews and sweep notes
  application-drafts/        emails and letters
```

and a config at `~/.config/job-apply/config.json` (see `templates/config.example.json`).

### The master profile comes first

Everything the skill writes is cut down from one private, detailed file: `master-profile.md`.
Claude builds it with you ([references/profile-building.md](references/profile-building.md)):

1. reads your old CV, LinkedIn PDF export, portfolio and (for engineers) your local repositories,
   checking which work is really yours from commit authorship and confirming technologies from code;
2. asks you short questions about context, ownership and real numbers;
3. writes identity, positioning, target roles with search keywords, experience and projects (with
   strong bullet candidates and numbers worth confirming), skills with honest levels, differentiators,
   a bullet bank, CV structures per target role, open questions, and an application-answers checklist;
4. asks you to verify it.

It keeps improving: when an application confirms something new, Claude proposes adding it.

### From profile to CV

```
master profile → fit review for the job → CV in Markdown → HTML with your stylesheet → PDF (checked)
```

The Markdown is the working copy: read it, ask for changes, and the HTML and PDF are rebuilt. Each CV
uses the job's vocabulary and the 2–3 projects that best match it, following real-CV patterns
([references/cv-patterns.md](references/cv-patterns.md)).

You can also run the scripts yourself:

```bash
python3 scripts/setup.py doctor
```

```bash
python3 scripts/setup.py init --workspace ~/job-search --name "Alex Doe" --country Portugal --city Lisbon --timezone Europe/Lisbon --currency EUR --min-pay 3000 --browser Chrome --sites linkedin
```

## Job sites

| Key | Site | Market |
|---|---|---|
| `linkedin` | LinkedIn Jobs | Any country (uses the country in your config) |
| `myjobmag` | MyJobMag | Kenya |

Sweeps cover the sites in `sites.default` unless you name others ("check LinkedIn", "both").

### Adding a site

Each site is one Markdown file in `references/sites/`. Its header tells the skill the site's key,
market and pacing limits; its body explains how to search, read listings and apply. Nothing else
needs to change: `setup.py doctor` lists new adapters automatically.

1. Ask Claude to "add <site> as a job source" (or copy `references/sites/_template.md` yourself).
2. Claude does a supervised first run (a few searches, one listing, the apply flow up to its first
   step, nothing submitted) and writes what it confirmed into the adapter as `status: draft`.
3. Review it, set `status: active`, and add the key to `sites.enabled` in your config.

See [references/sites/README.md](references/sites/README.md) for the full adapter format and tips for
job boards, signed-in sites, freelance marketplaces and remote boards.

## How it decides

- **Freshness:** listings over 14 days old need a future deadline or a strong fit; over 30 days are
  skipped unless the employer's own site shows them open.
- **Fit:** each requirement is marked present / phrase differently / missing / irrelevant, then the
  role is a strong fit, fit with gaps, stretch (listed for you to opt in), or no-go.
- **Pay:** a Glassdoor check (then other salary sites) against your minimum before any CV is written.
- **CV:** short factual summary in the job's vocabulary, experience first, and 2–3 projects chosen
  for that job, rendered to PDF with your stylesheet and checked for page count, working links and
  stray browser headers.

## Files in this skill

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions Claude follows |
| `references/` | Profile building, CV patterns, CV tailoring, fit review, application routes, answers, tracker, site adapters |
| `scripts/setup.py` | `doctor`, `init`, `sites` |
| `scripts/jobs.py` | Dedupe ledger, freshness bands, title triage hints, compact listing view, sweep notes, status updates |
| `scripts/tracker.py` | Add and update tracker rows by column name |
| `scripts/sites/myjobmag.py` | Reads MyJobMag listings and job pages over plain HTTP, without the browser |
| `scripts/sites/linkedin.js` | In-page helpers that read LinkedIn result cards and job requirements compactly (about a tenth of a full page read) |
| `scripts/pace.py` | Page-load pacing and cooldowns for signed-in sites |
| `scripts/render_cv.py` | CV Markdown → HTML → PDF, with checks |
| `templates/` | Starter config, profile, answers, tracker, CV stylesheet, example CV |
| `evals/evals.json` | Behaviour checks for skill development |
