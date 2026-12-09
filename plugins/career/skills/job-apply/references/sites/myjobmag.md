---
key: myjobmag
name: MyJobMag Kenya
market: Kenya
status: active
signed_in: no
pace: budget=60 daily_cap=200 gap=1-2 cooldown_days=1
---

# MyJobMag Kenya adapter

- **Base URL:** https://www.myjobmag.co.ke
- **Market:** Kenya (Nairobi-heavy). The same platform runs sites for other countries (see the
  country menu on the site); copy this adapter and verify URLs and selectors before using one.
- **Mapped:** daily sweeps from 2026-11-20 to 2026-11-26.

## Sign-in

Not needed to read listings or see the method of application. Most listings send candidates to the
employer (email or ATS). If a listing genuinely collects applications on MyJobMag, use the user's
existing signed-in session; if signed out, ask the user to sign in.

## Discovery

**Use the script first** (no browser, plain HTTP on robots.txt-allowed paths, about 1.5 s between pages):

```bash
python3 <skill-dir>/scripts/sites/myjobmag.py collect --fields information-technology,research-data-analysis --pages 2 --since <YYYY-MM-DD> > <scratch>/cands.json
python3 <skill-dir>/scripts/jobs.py filter --save <scratch>/new.json --compact < <scratch>/cands.json
python3 <skill-dir>/scripts/sites/myjobmag.py detail <job-url> [<job-url> ...] --brief --limit 1200
```

`collect` stops paging once a whole page is older than `--since` (use the day after the last sweep).
`detail --brief` prints three lines per job: dates, experience, qualification, location and salary;
`APPLY:` the route (email address or ATS host); `REQ:` the requirements section only (found by its
heading, so requirements late in a long posting are not cut off). About half the size of the JSON, and
it holds what triage needs. Without `--brief`, `detail` returns JSON with the full info block, the
description (trimmed to `--limit`), the method of application with its links and emails, and `route`. The
browser is needed only to apply. The browser recipe below is the fallback if the script breaks (for
example after a site redesign); fix the script when that happens.

Listings are grouped by field at `https://www.myjobmag.co.ke/jobs-by-field/<field>`. Pick the fields
that match the master profile's Target roles. Verified field slugs:

| Field | Slug |
|---|---|
| ICT / Computer | `information-technology` |
| Data, Business Analysis and AI | `research-data-analysis` |

Other fields are listed at `/jobs-by-field`. An unknown slug silently redirects to that index, so a page
with zero cards means "check `location.href`", not "no jobs".

Pagination: append `/2`, `/3`, … (about 25 cards a page). Read page 1 normally, then fetch later pages
in the same tab with `fetch()` + `DOMParser` (a public site, no sign-in), pausing about a second
between pages. Stop once a whole page is older than the freshness window.

Card extraction (`javascript_tool`; pass a parsed document for fetched pages):

```js
const parse = doc => [...doc.querySelectorAll('li.job-list-li')].map(li => ({
  title: li.querySelector('h2 a')?.innerText.trim(),
  url: new URL(li.querySelector('h2 a')?.getAttribute('href') || '', location.origin).href,
  date: (li.querySelector('#job-date')?.innerText || '').replace(/\s+/g, ' ').trim(),
  salary: li.querySelector('.job-salary')?.innerText.trim() || null,
  snippet: (li.querySelector('.job-desc')?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 200)
})).filter(j => j.title);
```

- `title` reads "<Role> at <Employer>": `jobs.py` splits it on the last " at ".
- `date` reads like "19 November Nairobi": day and month (no year), then the location.
- Some `li.job-list-li` entries are ads with no title; the filter drops them.
- `javascript_tool` results are cut off at about 1,000 characters. For long output, write the result
  into the page (`document.body.innerHTML = '<article><pre id=d></pre></article>'`, then set its
  `textContent`) and read it with `get_page_text`.

## Detail page (`/job/<slug>`)

Read with `get_page_text`, or fetch several detail pages in one script (strip `script`/`style`
elements, keep the text between "View All Jobs at" and "Build your CV for free"). In the text:

- `Posted: Nov 23, 2026` and `Expires: Nov 30, 2026` near the top (Expires may be absent).
- A block with Job Type, Qualification, Experience, Location, Job Field, sometimes Salary Range.
- The description, then **Method of Application**: an email address, a link ("Go to <Employer> on
  <domain> to apply"), or instructions (subject line, reference code, required documents).
- Ignore everything after "Jobs You Might Be Interested in".
- "This job has expired" / "no longer accepting applications" → `expired`.

The "Go to … to apply" link is `/apply-now/<id>`, which redirects to the employer's form. Navigate to it
to land on the real destination.

## Dates

- Card dates have no year: `jobs.py filter` assumes the current year, or last year if that would be
  in the future.
- Detail-page dates are `Mon D, YYYY`; prefer them over card dates.

## Apply flow

Follow the Method of Application exactly: email → email route; link → employer/ATS route; "apply on
MyJobMag" → on-site route with the user's account. See `references/routes.md`.

## Recruiter forms seen via this site

- **Talent Match Africa** (HubSpot form at `4mboj.share.hsforms.com`, via `/apply-now/<id>`): offshore
  staffing; places staff in its own city office hubs with overseas clients. The same form is used for
  every role; only `deal_id` changes. Asks for National ID (the user types it), a resume named
  `firstnamelastname.pdf`, province, a years-of-experience band, an AI-use dropdown plus a free-text AI
  example, flexible hours, expected monthly salary (KES or ZAR only), and willingness to work from the
  office hub. Submit triggers an image reCAPTCHA: ask the user to solve it in the tab, then verify the
  "submitted successfully" message.
- **Excelon** (email applications): HR outsourcing; replies with a short applicant questionnaire link.

## Quirks

- Category pages are not strictly chronological; featured listings repeat across pages and fields.
- The same role is often reposted with a `-1`, `-2` slug suffix. `jobs.py filter` flags these as
  `previously_seen` via employer + title.
- "Never pay for any notarisation, certificate or assessment" is MyJobMag's own scam warning. Treat
  any employer request for such a fee as a stop condition.
- The "Check how your CV matches this job" link is an upsell; ignore it.

## Never

- Don't use MyJobMag's "Build your CV" or job-alert signup.
- Don't click "Save" or "Share" on listings.
- Don't page beyond the freshness window just because more pages exist.
