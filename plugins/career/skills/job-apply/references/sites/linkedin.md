---
key: linkedin
name: LinkedIn Jobs
market: Any country (location from config market.country)
status: active
signed_in: yes
pace: budget=40 daily_cap=80 gap=12-25 cooldown_days=7
---

# LinkedIn Jobs adapter

- **Base URL:** https://www.linkedin.com/jobs/
- **Market:** whatever country is set in `market.country` in the config, plus remote roles open there
- **Mapped:** supervised run on 2026-11-26 (Kenya); the page structure is the same in every country.

Runs when the user names LinkedIn, says "both"/"all", or has `linkedin` as a default site.

## Account safety (read first)

LinkedIn's terms prohibit bots and scraping, and LinkedIn restricts accounts that behave like them.
The user's account matters more than any listing.

- Every navigation, scroll-load and "next page" goes through `pace.py next --site linkedin …`
  (budget 40 loads per sweep, 80 per day, 12–25 s between loads). No `GO`, no load.
- Read with `get_page_text`, `find` and `read_page`. No in-page `fetch()` of LinkedIn URLs and no
  background requests: every page is a normal, visible navigation in the user's own tab.
- At most one scroll-load per search page, and at most two result pages per search.
- Stop immediately and run `pace.py stop --site linkedin --reason "…"` on: a checkpoint or "verify
  it's you" page, CAPTCHA, "unusual activity" or restriction notice, a login wall while the user was
  signed in, or a "You've reached the limit" message. Tell the user; don't retry.
- Never: connect, follow, message, react, comment, endorse, "I'm interested", save a job, toggle
  Open to Work, edit the profile, accept a Premium or trial prompt, or click promoted ads.

## Sign-in

LinkedIn hides most results and all Easy Apply forms from signed-out visitors (a "Sign in to view
more jobs" wall). Before the first search, check that the user is signed in to the browser profile that
the extension controls (the global nav shows the "Me" menu). If not, stop and ask the user to sign in
personally in that tab. Never type the email or password.

## Discovery

Search URL (LinkedIn redirects it to `/jobs/search-results/?keywords=…&f_TPR=…`; the redirect drops
`location` and `f_E` from the URL but keeps the location as the active filter in the page. Check the
location chip shows the configured country before reading results):

```
https://www.linkedin.com/jobs/search/?keywords=<q>&location=<country>&f_TPR=<window>&f_E=2%2C3%2C4&sortBy=DD
```

| Param | Value | Meaning |
|---|---|---|
| `keywords` | URL-encoded query | See query list |
| `location` | `market.country` from the config, URL-encoded | Country-wide; on-site, hybrid and remote roles open there |
| `f_TPR` | `r86400` daily sweep · `r604800` first run or after a gap | Posted in the last 24 h / 7 days |
| `f_E` | `2,3,4` | Entry, Associate, Mid-Senior (excludes internships, director, executive) |
| `f_WT` | `2` (optional) | Remote only |
| `f_AL` | `true` (optional) | Easy Apply only |
| `sortBy` | `DD` | Most recent first |

Query list: take the **search keywords** from `search.keywords` in the config (else the master
profile's Target roles table), one search per keyword, at most 8 per sweep (rotate the rest across
days), plus one remote search (`f_WT=2`) for the main keyword. Trim if the budget is tight. Skip very
generic keywords (for example "developer") on LinkedIn; they return mostly loose matches.

No script reads LinkedIn outside the browser: everything happens in the user's signed-in tab, paced.

A search page with no relevant titles ends that query; don't page further.

### Cheap reading with the helper script (confirmed 2026-12-09)

Reading full pages with `get_page_text` costs about 15,000 characters per results page. Instead, after
each **full page load**, paste the whole of `scripts/sites/linkedin.js` into `javascript_tool`. It loads
the helpers **and reads the page in the same call** (`__jaRead()` runs last):

| Page | What the paste returns | Typical size |
|---|---|---|
| Search results | `N results, M cards` then card lines `index\|title\|company\|location\|posted\|flags` (EA Easy Apply, V viewed, early, P promoted) | ~80 chars per card |
| `/jobs/view/<id>/` | header line, `APPLY: EASY_APPLY/EXTERNAL/?`, the requirements section | ~1,000 chars |

- Longer results: `window.__jaMore(1)`, `__jaMore(2)` … return the next slices (`javascript_tool` cuts
  results at about 1,000 characters).
- After a card click (no navigation, helpers stay): `window.__ja = window.__jaDetail(); window.__ja.slice(0, 950)`.
- External apply destination: `window.__jaApplyTarget()`.
- Run the paste in its **own call after `navigate`**, never with a sleep inside it: LinkedIn redirects
  `/jobs/search/` to `/jobs/search-results/`, which wipes helpers and aborts a script that is waiting.
  If it returns `0 cards`, the list was still loading: paste again.
- Save the card lines to a scratch file and run
  `jobs.py cards --site linkedin < cards.txt | jobs.py filter --save new.json --compact` (no URL needed;
  employer + title dedupe catches cross-site duplicates and the same job across several searches).

### Card extraction (confirmed 2026-11-26)

The results page is a two-pane layout: the list (about 20 cards, "N results" at the top) on the left
and the **selected job's full description** on the right. One `get_page_text` returns both.

- Cards are `button` elements labelled "<Title> <Company> <Location>…", each with a separate
  **"Dismiss <Title> job"** button next to it. Never click Dismiss (it hides the job for good).
- Each card's text gives: title (sometimes with "(Verified job)"), company, location with work mode in
  parentheses ("<City> (Hybrid)", "<Country> (Remote)"), "Posted N days ago", and badges: "Easy Apply",
  "Viewed", "Be an early applicant", "N connections / school alumni work here".
- Results below "We found more results related to your search…" are loose matches; triage them by
  title only.
- Card links carry no job id. Open a card with `find` "<title> job card" → `left_click` (gate as
  `view`); the tab URL then contains `currentJobId=<id>`. Record
  `url: https://www.linkedin.com/jobs/view/<id>/`.
- Read the detail with `get_page_text`; the description starts after "Get job alerts for this search".
  A JS read of `main.innerText` sliced from that marker works when only the detail is needed.
- Location strings like "Thitani location" or "Customer (Hybrid)" with no city are usually low-quality
  or foreign postings; treat as out of scope unless the title is clearly relevant.

## Detail page

Shown in the right pane after a card click (or at `https://www.linkedin.com/jobs/view/<id>/`; gate
either with `pace.py next --site linkedin view`). Its header reads
"<Company> · <Title> · <Location> · Posted/Reposted N days ago · Over N applicants", then work mode,
employment type, and "Promoted by hirer" / "Responses managed off LinkedIn" when the employer handles
applications elsewhere. Capture: full description, seniority and employment type, posted text and
applicant count, the company, the employer type (aggregators such as Jobgether say "listed on behalf of
a partner company": `Recruiter`), and the apply button type:

- **Easy Apply** → LinkedIn's in-page form (below).
- **Apply** (external) → note the destination domain from the button, then follow
  `references/routes.md` on the employer's own site. Leave LinkedIn for that application.
- "No longer accepting applications" → `expired`.

## Easy Apply (confirmed 2026-11-26)

Clicking **Easy Apply** (`button[aria-label="Easy Apply to this job"]`) moves the tab to
`/jobs/view/<id>/` and opens a dialog "Apply to <Company>" with a page counter ("1/4 pages"). Its
buttons aren't always reachable through `find`; click by screenshot coordinates when needed.

1. **Contact info:** profile card, email (dropdown), phone country code, mobile number, all prefilled.
   Check they match the master profile.
2. **Resume:** a list of resumes previously uploaded to LinkedIn, with an **old one pre-selected**
   (often an old CV from years ago). Always upload the tailored PDF with
   `file_upload` and confirm its radio button is the selected one before moving on.
3. **Screening questions** (varies by job).
4. **Review**, then **Submit application**.

- Closing the dialog asks "Save this application?". Choose **Discard** unless the user wants a draft.
- Screening questions follow `references/answers.md` (Application answers in the master profile,
  standing rules file, and pause-and-ask fields). Years-of-experience questions use the dated roles in the
  master profile, never rounding up.
- Leave "Follow <company>" unticked.
- **Submit application** is a final action: stop at Review, show the queue, submit only after the user
  names the role. After submitting, confirm the "Your application was sent" state.
- Each Easy Apply step is in-page, not a navigation; still call `pace.py next --site linkedin apply`
  before opening the modal.

## Dates

Relative only ("3 hours ago", "1 week ago", "Reposted 2 days ago", "30+ days ago"). Record the text
as shown; `jobs.py` converts it. "Reposted" uses the repost date for freshness but note it in the review.

## Quirks

- The same role often appears on local job boards too; `jobs.py filter` flags it via employer + title. Prefer
  the employer's own application route over Easy Apply when both exist.
- Many listings are posted by staffing agencies; record them as `Recruiter` or
  `Offshore staffing`.
- Applicant counts ("Over 100 applicants") are useful context for the review, not a reason to skip.

## Never

See Account safety. Also never use LinkedIn messaging or InMail to contact recruiters unless the user
asks for that specific message, and then only as a draft the user sends personally.
