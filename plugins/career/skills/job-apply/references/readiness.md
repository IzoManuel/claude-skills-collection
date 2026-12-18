# Application readiness

Things outside any single application that make reviewers skip a strong candidate. They are stored in
the workspace's `readiness.json` and handled only through `scripts/readiness.py`, so they cost no
reading: one reminder at a time, worked through over weeks.

| Command | Use |
|---|---|
| `readiness.py next` | At the start of every sweep and in the daily reminder: shows one open item (highest priority first, the same item at most every 3 days) and marks it reminded. Show its output to the user as is |
| `readiness.py add --id <kebab> --title … --why … --action … --priority 1\|2\|3 --area …` | Record a gap (or update one by id). `why` is what it costs applications; `action` is one concrete next step the user or Claude can take |
| `readiness.py done <id> [--note …]` / `snooze <id> --days N` / `reopen <id>` | When the user fixes it, wants it later, or it comes back |
| `readiness.py list [--all]` | Open items, highest priority first |

## When to add items

- After building or updating the master profile, run the audit below once.
- When an application is blocked by something missing (a certificate scan, a KCSE grade, a clearance),
  add it even after working around it.
- When the user asks why applications aren't getting responses, or what would make reviewers skip them.
- Never add the same gap twice: reuse the id and update it.

## Audit checklist

| Area | Gap | Typical action |
|---|---|---|
| online-presence | Name differs across CV, LinkedIn (display name and URL) and ID documents | Use one name everywhere; change the LinkedIn display name |
| online-presence | LinkedIn headline or current title contradicts the CV | Align the headline with the target role family |
| online-presence | GitHub/portfolio shows clones, labs or stale work first | Pin 4–6 best repos with READMEs; archive or make private the clones |
| online-presence | Portfolio links dead, private or slow | Check every CV link; fix or remove |
| online-presence | LinkedIn URL on the CV no longer resolves (changing the LinkedIn name can change the profile URL; the old one returns 404) | Open the CV's LinkedIn link while signed out or in a fresh tab; update the profile and every CV source |
| cv | Bullets list duties with no results | Collect rough numbers (users, volume, time or cost saved, uptime) from the user and add them to the profile |
| cv | Slash or mixed titles ("Developer / IT Support") | Use one title that matches the work and the target roles |
| cv | Unexplained gaps over 6 months | Ask the user what happened; add a one-line entry (freelance, study, caregiving, own project) |
| cv | Own company or family business shown as an employer | Present it honestly (founder, co-founder, lead engineer) with verifiable outcomes |
| cv | Short experience against common asks (3–5 years) | Lead with projects and outcomes; count concurrent and freelance work honestly |
| documents | Degree title or award status unconfirmed; certificate not scanned | Confirm and scan the degree certificate and transcripts (PDF, under 2 MB) |
| documents | Secondary school results missing (needed by public-sector portals) | Record school, year and grade in the profile; scan the certificate |
| documents | ID, tax PIN certificate, passport photo not ready as files | Scan once into a private folder the user controls |
| documents | Government clearances (good conduct, tax compliance, credit, loans board, ethics) take weeks | Start the slow ones before a shortlist arrives |
| references | Referees not told, or details stale | Confirm with each referee once a quarter |
| timing | Applying days after a listing goes up | Approve CVs the same day as the sweep |
| strategy | Several applications to one employer at once | Pick the one or two best fits per employer |

Ask, don't guess: facts about the user (gaps, ownership, numbers) come from the user. Claude may fix
online-presence items itself only with the user's go-ahead for that item (for example, editing a
LinkedIn name or pinning repos).
