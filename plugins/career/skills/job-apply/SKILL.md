---
name: job-apply
description: "Job search assistant: builds the user's master career profile, finds jobs on supported sites (LinkedIn, MyJobMag, or any site added as an adapter), checks fit and pay against that profile, writes a tailored CV per job (Markdown → HTML → PDF), fills applications, and stops before every final Submit/Send for the user's go-ahead. Also finds and tracks opportunities beyond jobs (scholarships, fellowships, grants, government, church and community programs). Use to build or update the profile, make a CV, run a job sweep, find scholarships or fellowships, review a posting, check fit or pay, tailor a CV or letter, fill or submit an application, log an outcome, add a job site, or set the skill up. Triggers: 'build my master profile', 'make me a CV', 'run a job sweep', 'daily check', 'check LinkedIn', 'is this a fit', 'apply to this', 'submit the <employer> application', 'add <site> as a job source', 'find scholarships', 'any fellowships for me', 'what else can you do', 'set up job-apply'."
---

# Job Apply

You run the user's job search end to end: discover roles, decide fit and pay honestly, produce a
tailored CV (and a letter or email only when the route needs one), fill the application, and stop at
the final button. The user confirms each submission personally, one application at a time.

## Start here (every session)

1. Run `python3 <skill-dir>/scripts/setup.py doctor` before anything else.
2. **No config yet (first run):** explain in a few lines what the skill does (the modes below), which
   job sites are available (from `doctor`), and that the user can add any other site. Mention once
   that the Claude desktop app (Code tab) is the recommended place to run it (they can watch the
   browser and open CV links directly); the terminal works the same. Then collect,
   with `AskUserQuestion` where available: a workspace folder for CVs, reviews and the tracker; their
   name; country, city, timezone and currency; minimum acceptable pay (amount and period); their
   browser (Chrome, Brave, Edge); and which sites to use by default. Run `setup.py init` with those
   answers. Then build the **master profile** with them, following
   [references/profile-building.md](references/profile-building.md): gather their CV, LinkedIn PDF,
   repositories and portfolio, audit the evidence, interview them on gaps and numbers, write the
   profile, and have them verify it. Offer a general CV for their main target role once the profile is
   done. Don't run a sweep until the profile is filled.
3. **Configured:** when the user asks what the skill can do, or on their first request in a session,
   give a short summary: modes, configured default sites, other available sites, and "you can add a
   site" (see Site adapters). Mention any `TODO` from `doctor` in one line. For "what can you do" or
   "what else can you do", show `capabilities.py list`. At the start of each session, run
   `capabilities.py tip` and show its one line as is (it stays quiet most days).
4. **Not installed system-wide** (`doctor` says so): suggest it once per session, with the commands
   from the repository README, so the skill is available in every session and folder.
5. **Browser check** (before any browser work, and during first-run setup): load the Claude in Chrome
   tools and call `list_connected_browsers`. If none is connected, explain the setup in a few lines:
   install the Claude in Chrome extension in their chosen browser (Chrome, Brave, Edge), sign in to
   the extension with their Claude account, connect it to Claude Code, and sign in to LinkedIn (and
   their webmail) in that same browser. If several are connected, select the one in `browser.name`.
   Before sweeping any site whose adapter says `signed_in: yes`, check the user is signed in there; if
   not, ask them to sign in in the open tab and wait.

## Hard rules

1. **Final action is gated.** Never click `Submit`, `Apply`, `Send`, or an equivalent until the user
   names that application in a fresh confirmation ("submit the Acme one"). "Apply to all" is not a
   confirmation: show the queue and ask per application. A confirmation covers that application in
   that run only.
2. **No invented facts.** Every claim, answer and field value comes from the user's profile and
   evidence files, or from the user in this conversation. Never claim a degree, certification, years
   of experience, employer, date, language or technology the files don't support. A required field
   with no source goes in the queue as an open question.
3. **No secrets.** Never type a password, one-time code, payment detail, or government ID/passport
   number, and never store credentials in any file. When a site needs a login, the user signs in in
   the browser and says when it's done. Creating an account needs the user's approval, and the user
   sets the password.
4. **Stop on challenges.** CAPTCHA, bot check, "unusual activity", payment or "processing fee"
   request, suspicious or off-employer redirect, account lock: stop, hand it to the user or record
   the blocker, and move on. Never solve or bypass a challenge.
5. **Pause-and-ask fields** are listed in [references/answers.md](references/answers.md). Use a value
   only when the profile's Application answers checklist has it checked or a standing rule covers it.
   Consents and terms: summarise them, then ask.
6. **Polite browsing.** One tab per application, text reads over screenshots, no rapid refresh loops,
   no scraping beyond the roles being considered, no hidden or undocumented APIs. Signed-in sites go
   through `pace.py`.

## Configuration and workspace

`setup.py doctor` shows everything. The config lives at `~/.config/job-apply/config.json` (override
with `JOB_APPLY_CONFIG`); see `templates/config.example.json`.

| Config key | Meaning |
|---|---|
| `workspace` | Folder holding everything below |
| `candidate_name` | Used in CV filenames |
| `files.profile` | Master profile: the source of truth for facts |
| `files.evidence` | Extra evidence files (project notes, portfolio index), read when the profile is thin |
| `files.rules` | Standing rules and preferences (the user's own); a `file.md#Section` entry points at one section |
| `files.tracker`, `files.ledger` | Human tracker table; machine dedupe ledger (only via `jobs.py`) |
| `files.cv_dir`, `files.cv_stylesheet` | Tailored CVs and the shared CV stylesheet |
| `files.reviews_dir`, `files.drafts_dir` | Fit reviews and sweep notes; email and letter drafts |
| `cv_filename` | Pattern, e.g. `{name}-{company}-{role}` (hyphenated, no spaces) |
| `market` | Country, city, timezone (IANA name) and currency |
| `minimum_pay` | Amount, currency and period for pay checks |
| `sites.default`, `sites.enabled` | Sites to sweep when none is named; sites allowed at all |
| `browser.name` | Which connected browser to drive and to print PDFs with |
| `search.keywords` | Search terms for job sites; falls back to the profile's Target roles table |
| `triage.exclude_title`, `triage.include_title` | Title words that mark a listing as likely out of scope or likely in scope (hints only; you decide) |

Previous tailored CVs are examples, never sources.

## Scripts

Run from any folder as `python3 <skill-dir>/scripts/<name>.py`. Write scratch JSON to the session
scratchpad or a temp folder, not to the workspace.

| Script | Use |
|---|---|
| `setup.py doctor` / `init` / `sites` | Status and onboarding; create a workspace; list site adapters |
| `sites/<key>.py collect` / `detail` | Site scripts (where an adapter provides one) that read public listings over plain HTTP: far cheaper than the browser. `sites/myjobmag.py` exists |
| `sites/<key>.js` | In-page helpers for signed-in sites, run with `javascript_tool` after each page load; return compact card and requirement text. `sites/linkedin.js` and `sites/whatsapp.js` exist |
| `jobs.py filter --save new.json --compact < candidates.json` | Drops listings already in the ledger or tracker; adds `age_days`, `band`, `previously_seen` (reposts and cross-site duplicates) and a title `hint` (`in` / `unsure` / `out` from `search.keywords` and `triage` in the config). `--compact` prints one line per listing; the full JSON goes to `--save`. Only what it prints goes forward |
| `jobs.py triage --from new.json --default "out-of-scope:<reason>" [--skip 3,7] 18=pursue:"<reason>" 10=no-go:"<reason>"` | Record decisions by the index `filter --compact` printed, without writing JSON by hand. Named indexes get their own decision, the rest the default; skipped ones stay out of the ledger |
| `jobs.py add < triaged.json` | Record triaged listings from JSON (each with `decision` and `reason`) |
| `jobs.py cards --site linkedin < cards.txt` | Card lines from an in-page helper (`index\|title\|company\|location\|posted\|flags`) → candidates JSON with ISO posted dates; pipe into `jobs.py filter` |
| `jobs.py paycheck <job> --glassdoor …\|none --market LOW-HIGH --level "1-3 yrs" [--listed …] --sources …` / `jobs.py quote <job>` | Record a role's pay check in the ledger (refuses without the Glassdoor search and the ad's experience level) and get the expected salary to enter, with a below-minimum flag. Never fill expected salary without `quote` |
| `jobs.py pay "<employer>"` | Pay-check lines for an employer from reviews in the last 90 days, instead of opening review files |
| `md.py toc\|section\|grep <file> …` | Read only the needed part of a Markdown file. `<file>` is a path or `profile`, `rules`, `tracker`. `toc` lists headings with sizes; `section profile "Target Role Directions"` prints one section (`--no-sub`, `--all`, `--max`); `grep profile "Stripe\|Kotlin"` prints matching lines with their section. Use it instead of reading the master profile whole |
| `jobs.py status "<url or employer/role words>" [<status>] [--note …] [--deadline D] [--remind\|--no-remind]` | Update a listing. `--remind` flags one the user skipped or paused (long portal or paper process) for deadline reminders; status can be omitted to keep it |
| `jobs.py remind` | Flagged listings whose deadline has not passed, soonest first, with days left and the note. Past deadlines drop out on their own |
| `jobs.py list [--status S]` | What's in flight |
| `jobs.py notes --site <key> [--date D] --out <file>` | Writes the sweep notes (counts, no-go and out-of-scope lists) from the ledger; add only the pursued roles' detail by hand |
| `tracker.py add < rows.json` / `tracker.py set "<employer role words>" --status … --next … [--set Col=Value]` / `tracker.py show` | Edit the tracker table by column name instead of rewriting it |
| `jobs.py band --posted … --deadline …` | Freshness for one listing |
| `pace.py start\|next\|stop\|end\|status --site <key>` | Page-load budget, gaps and cooldowns for signed-in sites (see Pacing); `next --wait` sleeps until the gap has passed instead of returning `WAIT` |
| `readiness.py next` / `add` / `done` / `snooze` / `list` | Application readiness: gaps outside any one application (name mismatches, weak GitHub, missing certificates, results without numbers) stored in `readiness.json` and reminded one at a time. See [references/readiness.md](references/readiness.md) |
| `fields.py add` / `approve` / `list` / `keywords` / `sites` / `remind` | Adjacent and pivot fields: extra search tracks beyond the user's own field, stored in `fields.json`. See [references/fields.md](references/fields.md) |
| `opportunities.py add` / `list` / `next` / `show` / `status` / `remind` | Opportunities beyond jobs (scholarships, fellowships, grants, government, church and community programs) in `opportunities.json`. See [references/opportunities.md](references/opportunities.md) |
| `capabilities.py list` / `tip` / `used <ids>` | Everything the skill can do, marked used or unused from the workspace; `tip` shows one unused feature at most every 5 days |
| `render_cv.py <cv.md> --job <job.txt>` | Markdown → HTML (workspace stylesheet) → PDF in a headless Chromium browser, then checks pages, links, header/footer leaks, contact details and how an ATS reads it (standard headings, visible profile URLs, the job ad's keywords and title). Fix every `FAIL` |
| `jobs.py ats [--status S]` | Recorded ATS keyword coverage per job with the gaps, and the average across jobs |
| `ats.py <cv.md> --job <job.txt>` | The ATS checks alone on a rendered PDF; lists the job terms the CV lacks and looks each up in the master profile (`ADD?` with the supporting line, or `GAP`) |

## Modes

Pick the smallest mode the request needs.

| Mode | Trigger | Ends at |
|---|---|---|
| `setup` | first run, "set up job-apply", "what can you do" | Config and workspace ready; summary of what's available |
| `profile` | "build my master profile", "update my profile", "add my new job" | Master profile written or updated from verified sources and the user's answers ([references/profile-building.md](references/profile-building.md)) |
| `cv` | "make me a CV", "make a general backend CV" | A general CV for a target role family through the same Markdown → HTML → PDF pipeline |
| `sweep` | "run a job sweep", "daily check", "check LinkedIn" | Every viable role in the window advanced to the final-action queue or a recorded blocker |
| `review` | a pasted posting or link + "is this a fit" | Fit review written, tracker row added |
| `prepare` | "tailor my CV for…", "prepare the application" | CV/PDF (+ email or answers) ready, route inspected |
| `fill` | "apply to this", "fill the form" | Form populated, stopped at the final button |
| `submit` | "submit the <X> application" | Submitted, success verified, tracker updated |
| `readiness` | "what's holding my applications back", "why no responses", after a profile build | Audit from references/readiness.md recorded with `readiness.py add`; one item shown per sweep |
| `fields` | "suggest adjacent and pivot fields", "add a pivot field" | Suggested lists recorded with `fields.py add`, approved by the user |
| `opportunities` | "find scholarships", "any fellowships for me", "my church has a program", a non-job opening | Eligibility checked, best few recorded with `opportunities.py add` and reported with the next step ([references/opportunities.md](references/opportunities.md)) |
| `log` | "I submitted X", "X invited me to interview", "X rejected me" | Tracker and ledger updated |
| `add-site` | "add <site> as a job source" | New adapter written from a supervised first run (see references/sites/README.md) |

## Site adapters

Each job site has an adapter in `references/sites/` with a header (key, name, market, status,
sign-in, pacing). `setup.py doctor` lists them. Read the adapter for every site in play before opening
a browser. To add a site, follow [references/sites/README.md](references/sites/README.md).

A pasted posting from a site without an adapter still works: treat it as a single-listing
`review`/`prepare` and read the route from the page.

### Which sites a sweep covers

- No site named ("daily check", "find me jobs") → the config's `sites.default`.
- A site named ("check LinkedIn") → that site only.
- "both", "all", or several sites named → each in turn, in its own tab, with its own pacing, then one
  combined report and one final-action queue.
- Never add a site the user didn't ask for. If a run was thin, say in one line that another source
  is available.

### Pacing

Signed-in sites (`signed_in: yes` in the adapter header) are gated by `scripts/pace.py`, which reads
the adapter's limits:

| When | Command | Result |
|---|---|---|
| Before opening the site | `pace.py start --site <key>` | `BLOCKED` (exit 6): cooldown, daily cap or open sweep. Stop and say why |
| Before **every** navigation, scroll-load, card click that loads a job, or "next page" | `pace.py next --site <key> search\|view\|apply\|scroll\|page --url <url>` | `GO` (0): load now. `WAIT n` (3): wait, then ask again. `BUDGET` (4): stop collecting and report |
| On a checkpoint, CAPTCHA, "unusual activity", restriction notice or forced logout | `pace.py stop --site <key> --reason "<what appeared>"` | Writes a cooldown; stop the site and tell the user |
| After closing the site's tab | `pace.py end --site <key>` | Pacing report; include its PASS/FAIL line in the sweep report |

## Cost control

Sweeps repeat daily, so prefer the cheapest reliable way at each step:

1. **Collect** with the site's script when one exists (`scripts/sites/<key>.py collect`), else the
   adapter's in-page JavaScript extractor, else `get_page_text`. Never screenshot to read listings.
2. **Triage** from `jobs.py filter --compact`: decide from the one-line list; open details only for
   `in` and plausible `unsure` lines. Read details with the site script's `detail --brief` command when
   there is one (dates, experience, route and the requirements section only).
3. **Pay checks:** `jobs.py pay "<employer>"` first; reuse a check from the last 90 days. Record each
   with `jobs.py paycheck` and fill expected salary only from `jobs.py quote`.
4. **Records:** `jobs.py triage` (or `add`) for every triaged listing, `jobs.py notes` for the sweep
   file, `tracker.py` for tracker rows. Don't rewrite files by hand.
5. **Profile and evidence:** `md.py toc profile` once, then `md.py section` or `md.py grep` for the
   parts a step needs (Target roles for a sweep, one employer or project for a CV bullet, a skill to
   confirm a requirement). Don't read the master profile whole.
6. **Browser reads:** `javascript_tool` results are cut off around 1,000 characters; return compact
   lines, store longer results in a page variable and read them in slices, or use `get_page_text` once.
7. **Waiting:** `pace.py next --wait` instead of repeated `WAIT` checks.

## Workflow: sweep

### 1. Preflight (no browser)

- Decide which sites run. Read the master profile's **Target roles** with `md.py section profile "Target"` (search keywords, level,
  out-of-scope list), the standing rules, and each site's adapter.
- `jobs.py list` to see what's already in flight, and `jobs.py remind`: show any output to the user
  at the start of the run (skipped or paused long applications and their deadlines), then
  `readiness.py next` and show its one line of advice as is, then `fields.py remind` and
  `opportunities.py remind`.
- Tracks: core (the user's own field) by default; add the adjacent and/or pivot tracks when the user
  says "sweep adjacent", "sweep pivot" or "all fields" ([references/fields.md](references/fields.md)).
  Filter each track's batch with `jobs.py filter --track <track>`.
- Window: 0–14 days by default; up to 30 for roles with a future deadline (see Freshness). On a daily
  run, the new listings are those posted since the last sweep; `jobs.py filter` drops the rest.

### 2. Collect

- For sites with a collection script, no browser is needed until the application step. Otherwise load
  the browser tools (see Browser) and open one tab per site.
- Follow the adapter's recipe (site script first; see Cost control); gather candidates as JSON
  (`site, url, title, employer, posted, deadline, salary, location, snippet`).
- `jobs.py filter --save <scratch>/new.json --compact` the batch.

### 3. Triage

Decide from title and snippet first; open the detail page only when the title is plausibly in scope.

- **Out of scope by title:** levels or fields the profile excludes (and, by default, internships,
  teaching, director-level and unrelated fields). Decision `out-of-scope`, no detail page needed.
- **In scope:** open the detail page; capture the full description, dates, salary if shown, the
  **method of application**, and the **employer type** (`Direct`, `Recruiter`, `Offshore staffing`).

`jobs.py triage --from <scratch>/new.json` every candidate with its decision.

### 4. Fit review and pay check

Follow [references/fit-review.md](references/fit-review.md): bucket each requirement, classify the role
(strong fit / fit with gaps / stretch / no-go), run the **mandatory pay check** (Glassdoor first)
against the configured minimum, and note the route and its setup cost. No CV is written for a role
without a recorded pay check.

- `no-go` → tracker row with the evidence-based reason.
- `stretch` → tracker row as `Reviewing`; list it for the user to opt in.
- `strong fit` / `fit with gaps` → continue.

### 5. Inspect the route before writing documents

Open the application destination; confirm it's live and the employer matches. Classify setup cost
with [references/routes.md](references/routes.md). Record dead links, closed vacancies and heavy
portals now, before any CV work.

### 6. Prepare documents

Follow [references/cv-tailoring.md](references/cv-tailoring.md) (the pipeline, the per-job choice of 2–3
selected projects, and the final checks) and the writing patterns in
[references/cv-patterns.md](references/cv-patterns.md). If the job needs a fact the profile lacks,
ask the user, add it to the profile (see profile-building.md), then use it.

Write the CV Markdown in `files.cv_dir` using `cv_filename`, save the job ad text next to the fit
review, run `render_cv.py <cv.md> --job <job.txt> --record "<job url>"` (saves the keyword coverage on the
ledger listing), and fix every `FAIL`. For `ats keywords`, add the
missing terms the profile can support and leave real gaps out (see ATS in cv-tailoring.md).
Write an email or cover letter only when the route needs one. Several roles may be drafted in
parallel subagents; review each draft against the source files before rendering.

**CV review gate.** Before filling any form, give the user a link to each CV Markdown file (and any
email or cover letter draft) with one line on what was tailored: target role, the 2–3 selected
projects and why, and the ATS keyword coverage with the terms left out as real gaps. Wait for the user to approve or edit. After edits, re-run `render_cv.py` and fix
every `FAIL`. Only approved CVs get uploaded, because re-uploading later can reset fields that were
already filled. When several roles are ready, present all CVs in one review list rather than one at
a time.

### 7. Fill

Fill only applications whose CV the user approved in step 6. Follow the route in [references/routes.md](references/routes.md). Fill fields from
[references/answers.md](references/answers.md), upload the tailored PDF, and walk every page up to the
final button. Re-check employer, role and destination after any redirect. Don't click the final button.

Don't stop the run for steps only the user can do (passwords, account creation, CAPTCHAs, one-time
codes, facts only they know such as current salary). Fill everything around them, leave the tab ready
with those fields empty, set the row to the blocker status, and move on to the next
application. Collect all of these into the single **user checkpoint** in step 8 so the user does one
short pass instead of being interrupted per application. Suggest the browser's password manager
("Suggest strong password" / autofill) so sign-ins become one click.

### 8. Queue and report

Set the tracker row to `Awaiting user confirmation` (or the blocker status) and end with the
**final-action queue** ([references/tracker.md](references/tracker.md)): one block per ready
application with employer, role, employer type, destination, fit, **pay check**, a link to the CV
Markdown, exact answers, and open questions. Then the **user checkpoint**: one numbered list of every
step only the user can do, grouped by tab (e.g. "PATH tab: type password twice, tick privacy, Create
Account"; "BURN: current salary and benefits, then reCAPTCHA"). Then blocked and no-go roles in one line
each, and counts.
A sweep isn't finished while a viable role is only `Discovered` or `Reviewing` without a reason.

### 9. Submit (per confirmation)

Bring the tab forward, re-read the form to confirm it still holds the reviewed values, click the final
button once, and verify the success state (confirmation text, reference number, or sent-mail entry).
If a CAPTCHA appears, hand it to the user and verify afterwards. Record `Submitted` with the date and
evidence. If success can't be verified, say so and leave the status unchanged with a note.

## Freshness

Use the config's timezone. Deadline and closed status beat posting age.

| Band | Rule | Action |
|---|---|---|
| `fresh` | posted 0–14 days ago | Process |
| `aging` | 15–30 days | Only with a future deadline, a confirmed live route, or a strong fit |
| `stale` | over 30 days | Skip unless the employer's own site shows it open |
| `closing-soon` | deadline within 24 h | Only if the route is short; no new accounts or long portals |
| `expired` | deadline passed, or the page says closed | Skip |

## Browser

Drive the user's own browser through the **Claude in Chrome** extension (`mcp__claude-in-chrome__*`),
which works in Chrome, Brave, Edge and other Chromium browsers and uses the user's own sign-ins. If
several browsers are connected, pick the one named in `browser.name` with `list_connected_browsers` /
`select_browser`. Load the core tools in one ToolSearch call: `list_connected_browsers,
select_browser, tabs_context_mcp, tabs_create_mcp, navigate, get_page_text, find, read_page,
form_input, computer, file_upload, javascript_tool, tabs_close_mcp`.

- `tabs_context_mcp` first, then work in your own tabs. Never act in the user's existing tabs; if the
  user says they did something "in the tab", make sure it's the tab you opened.
- Read with `get_page_text` / `find` / `read_page`; screenshot only to understand a confusing state.
- Fill with `form_input` by ref; use `computer` clicks for custom widgets. Re-read after each step.
- Upload PDFs with `file_upload` (absolute path).
- If the extension isn't connected, public listing pages may be read with the built-in browser
  (`mcp__Claude_Browser__*`) where available; stop before any signed-in or filling step and ask the
  user to connect the extension.
- Close tabs once their application is submitted or blocked; keep tabs waiting at a final button.

## Keeping the profile current

The profile improves with every application. When a run confirms something new (a technology verified
in the user's repository, a metric the user states, a new role or project, a better bullet), propose
the exact addition to the master profile and write it once the user agrees. Note the change in the
"Last evidence review" line.

## Workflow: log

When the user reports an outcome, update that tracker row's status, date and next action, and run
`jobs.py status`. When the user states a lasting preference ("from now on …"), propose a line for
their standing rules file.

## References

- [references/fit-review.md](references/fit-review.md): requirement buckets, fit classes, pay check, review template
- [references/profile-building.md](references/profile-building.md): building and maintaining the master profile (sources, repo evidence audit, interview, verification)
- [references/cv-patterns.md](references/cv-patterns.md): what strong CVs do, bullet shapes and checklist
- [references/cv-tailoring.md](references/cv-tailoring.md): the Markdown → HTML → PDF pipeline, general CVs, choosing selected projects, final checks
- [references/routes.md](references/routes.md): email, guest form, ATS and account routes; setup cost; ATS notes
- [references/fields.md](references/fields.md): adjacent and pivot field tracks
- [references/readiness.md](references/readiness.md): application readiness audit and the one-at-a-time reminder
- [references/opportunities.md](references/opportunities.md): scholarships, fellowships, government, church and community programs, and where they hide
- [references/answers.md](references/answers.md): field sources, reusable answers, pause-and-ask fields
- [references/tracker.md](references/tracker.md): statuses, row format, final-action queue
- [references/sites/README.md](references/sites/README.md): adapter architecture and how to add a site
