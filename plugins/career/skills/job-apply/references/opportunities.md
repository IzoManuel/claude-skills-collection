# Opportunities beyond jobs

Jobs are one route. Scholarships, fellowships, grants, training programs, government schemes, church
and faith-based programs, competitions and volunteer placements can do as much for a career, and they
are often posted where nobody looks: a denomination's mission board, a county government notice, a
university's research office, an embassy page, a WhatsApp channel. This mode finds them, checks the
user's eligibility honestly, and keeps them in the workspace's `opportunities.json`, handled only
through `scripts/opportunities.py`.

| Command | Use |
|---|---|
| `opportunities.py add --id <kebab> --name … --kind <kind> [--org --url --deadline YYYY-MM-DD --opens … --fit 1-5 --why … --region … --cost … --contact …] [--eligibility "a;b"] [--covers "a;b"] [--steps "a;b"] [--documents "a;b"] [--gaps "a;b"] [--sources "url;url"]` | Record one, or update it by id. List fields are `;`-separated |
| `opportunities.py list [--kind K] [--all]` | Open ones, best fit first, then soonest deadline |
| `opportunities.py next [-n 3]` | The best open ones with their next step |
| `opportunities.py show <id>` | One in full |
| `opportunities.py status <id> [status] [--note … --deadline … --remind/--no-remind]` | Statuses: idea, researching, preparing, applied, shortlisted, won, declined, skipped, closed |
| `opportunities.py check [--all]` | Open ones still missing required details; nothing goes into a recommendation until this is clean for it |
| `opportunities.py remind [--within 21]` | Open ones closing within the window; run in sweep preflight and show the output as is |

Kinds: scholarship, fellowship, grant, program, government, church, competition, volunteer, training,
certification, gig, other.

## Finding them

When the user asks ("find scholarships", "any fellowships for me", "my church has a program") or names
one they heard about:

1. **Profile first.** From the master profile: nationality, age (from date of birth), degree and year,
   field, years of experience, languages, faith (only if the profile records it), home county or
   region, and what the user wants (study, money, network, a move abroad, a change of field).
2. **Search wide, then confirm at the source.** Aggregators (Opportunity Desk, Opportunities for
   Africans, scholarship lists) are good for leads but often stale; every deadline and rule must come
   from the organiser's own page or PDF. When the user only half-remembers a name ("the Methodist
   fellow something"), search for the organisation's programs and confirm which one it is.
3. **Look in the unlikely places** for the user's country and situation:
   - Faith bodies: denominational mission boards and their partner churches (for example the United
     Methodist Global Mission Fellows, church-run universities' scholarship offices, diocesan bursaries).
   - Government: national scholarship and higher-education portals, county bursaries and youth funds,
     public-service internship and graduate schemes, ministry of ICT or digital-skills programs.
   - Foreign governments and embassies: Chevening, Commonwealth, DAAD, Fulbright, Erasmus Mundus,
     Mandela Washington (YALI), Japanese, Korean, Chinese and Indian government scholarships.
   - Foundations and companies: Mastercard Foundation, tech-company fellowships and research programs,
     developer and startup programs, cloud credits and certification vouchers.
   - Universities: local master's scholarships with stipends, research-lab fellowships.
   - Communities: the WhatsApp groups and channels already followed (see the WhatsApp adapter), alumni
     networks, professional bodies.
4. **Check eligibility line by line** against the profile: age in the year it starts, nationality,
   degree, experience, language, faith or membership, references needed (a pastor, an employer, an
   academic). Anything the profile can't answer becomes a question for the user, never a guess.
5. **Rate the fit (1–5)** and write one honest `why` with the trade-off: what it gives, what it costs
   (leaving a job, unpaid time, fees, travel, a service commitment), and how it fits the user's goals.
6. **Record** each with `opportunities.py add`, including steps, documents and gaps. Missing documents
   that block it (degree scan, passport, transcripts) also go into `readiness.py add`.
7. **Report** the best few in one message, numbered, with deadline, fit, what it covers, the catch,
   and the next step. Suggest the best; the user decides.

## Complete details, verified (required)

An opportunity is reported as a recommendation only when `opportunities.py check` shows it complete:
the official URL, the deadline (or when the next round opens), **everything the applicant pays**
(application fee, tuition, test fees, travel; "none" when nothing), what it covers and any stipend
with the amount, the eligibility rules and whether **this user** meets each (age in the start year,
nationality, degree and year, experience, language, employment or residence limits, service
commitments), the documents and steps, and `--verified` with the official page the facts came from.

- Aggregators are leads. Every fact comes from the organiser's own page or PDF.
- When a fetch is refused (403, redirect to another domain, JavaScript-only page), open the official
  page in the browser (Claude in Chrome, or the built-in browser) and read it there with
  `get_page_text`. Find the official page through the organiser's parent site (the coordinating
  university, the ministry, the foundation) when the programme's own domain fails.
- If it still can't be verified, it goes in a short "couldn't verify" list with the reason and the
  page tried, never among the recommendations, and never with guessed details.
- The user's standing rules filter the list (for example "fully funded only, no fees, stipend
  preferred"): anything with a fee or cost to the user is dropped, not listed.

## What counts as an opportunity

Think wider than scholarships: fellowships and paid research or residency programmes, fully funded
degrees, exchange and leadership programmes, grants and prize competitions, accelerators for the
user's own projects, free certification vouchers and exam-fee waivers, conference travel grants and
diversity scholarships, government schemes (youth, digital skills, public-service graduate
programmes), church, community and alumni programmes, and volunteer placements with stipends. Search
each family that fits the profile, not only the one the user named.

## During job sweeps

Job sources also carry these (a scholarship notice in a WhatsApp channel, a fellowship on MyJobMag, a
county bursary in a government jobs feed). Don't discard them as out of scope: record them with
`opportunities.py add` (status `idea`) and list them in one line at the end of the sweep report.

## Safety

- Never pay an "application fee" or "processing fee" to a third party, and treat a program that asks
  for one, or for a bank detail or ID number up front, as a likely scam until the organiser's own site
  confirms it. Hard rule 4 applies.
- Hard rules 1–3 apply to these applications exactly as to jobs: the user confirms each final submit,
  nothing is invented, and no secrets or ID numbers are typed.
- Faith, health, family and similar personal details are used only when the user gave them and the
  opportunity needs them.

## When to mention it

`capabilities.py tip` brings this mode up for users who have never used it. Mention it unprompted
when a sweep turns up nothing viable, when the user is between roles, or when the profile shows a
recent degree, a target country abroad or an interest in study.
