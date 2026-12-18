# Site adapters

The skill splits job hunting into two layers:

- **The core workflow** (same for every site): freshness rules, dedupe, fit review, pay check, CV
  tailoring, application routes, answers, tracker, and the confirmation gate before any submission.
- **Site adapters** (one Markdown file per site, in this folder): how to find listings on that site,
  read them, and apply through it.

Adding a site means writing one adapter. No code changes are needed: `setup.py doctor` lists every
adapter it finds here, and `pace.py` reads each adapter's pacing limits from its header.

## Adapter header

Every adapter starts with a header block:

```
---
key: linkedin
name: LinkedIn Jobs
market: Any country (location from config market.country)
status: active
signed_in: yes
pace: budget=40 daily_cap=80 gap=12-25 cooldown_days=7
---
```

| Field | Meaning |
|---|---|
| `key` | Short id used in config (`sites.default`, `sites.enabled`), in `jobs.py` candidates (`site`), and in `pace.py --site` |
| `name` | Display name |
| `market` | Country or region the site serves, or "Any" |
| `status` | `draft` until a supervised first run confirms the recipe, then `active` |
| `signed_in` | `yes` when searching or applying uses the user's account. These sites must be paced |
| `pace` | Page loads per sweep, per day, seconds between loads (min-max), and cooldown days after a block |

## What the body must cover

Copy `_template.md`. Every adapter explains:

1. **Account safety** (signed-in sites): the site's rules on automation, what must never be clicked,
   and which pages mean "stop now".
2. **Sign-in:** whether reading needs an account and what the user does personally.
3. **Discovery:** search/listing URLs and parameters, where keywords come from, pagination, and a
   card-extraction recipe.
4. **Detail page:** where dates, salary, requirements, employer type and the application method are.
5. **Dates:** formats and relative dates (`jobs.py` understands "3 days ago", "19 November",
   "Nov 23, 2026" and ISO dates).
6. **Apply flow:** on-site form, redirect, email, or proposal, and which step is the final action.
7. **Quirks** and **Never**.

## Adding a site, step by step

1. Copy `_template.md` to `<key>.md` and fill in the header with `status: draft`.
2. Ask Claude for a **supervised first run**: a few paced searches, one or two listings, and opening
   the apply flow up to its first step **without submitting**. Claude writes what it confirmed into the
   adapter.
3. Check the adapter, then set `status: active`.
4. Add the key to `sites.enabled` in your config (and to `sites.default` if it should run when no site
   is named).

## Site-specific advice

- **Job boards** (MyJobMag, BrighterMonday, Indeed, …) are often only a discovery layer. Follow each
  listing's own application method.
- **LinkedIn and other signed-in sites:** slow, read-only discovery; every load paced; the in-site
  apply button (Easy Apply) is a final action.
- **Freelance marketplaces** (Upwork, Fiverr, Toptal, …) replace the CV with a profile plus a proposal
  or bid. The adapter must say what replaces the CV, what connects or credits cost, and treat spending
  credits or sending a proposal as a final action that needs the user's confirmation.
- **Messaging apps** (WhatsApp, Telegram): discovery only, read-only, paced, on the user's own
  signed-in web client. Following a public channel is private; joining a group exposes the user's
  number, so it needs the user's approval per group. Never send anything.
- **International and remote boards** (We Work Remotely, Remote OK, Wellfound, …) often state
  timezone overlap or location limits. Capture them in the fit review.

## Bundled adapters

| Key | Site | Market | Status |
|---|---|---|---|
| `linkedin` | LinkedIn Jobs | Any country | active |
| `myjobmag` | MyJobMag Kenya | Kenya | active |
| `whatsapp` | WhatsApp groups and channels (WhatsApp Web) | Any | active |
