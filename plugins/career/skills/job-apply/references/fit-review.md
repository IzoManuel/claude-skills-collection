# Fit review

## 1. Capture the posting

Title, employer, employer type (direct, recruiter, offshore staffing), location / remote / hybrid, job type, posted, expires, salary if shown, required
qualifications, preferred qualifications, tools and stack, domain, tone (product, platform,
consulting, internal tools, client-facing), application method, required documents, and every
question the form will ask.

## 2. Bucket each requirement

Compare against the master profile and the evidence files in the config only.

| Bucket | Meaning |
|---|---|
| present | Directly evidenced; cite the role or project |
| phrase differently | Evidenced, but the profile uses other words; note the employer's term to use |
| missing | Not evidenced; never paper over it in the CV |
| irrelevant | Boilerplate or nice-to-have that doesn't change the decision |

## 3. Classify

| Class | Rule of thumb |
|---|---|
| strong fit | Every hard requirement present or phrase-differently; gaps are nice-to-haves |
| fit with gaps | Core work matches; one or two hard requirements missing but learnable or adjacent |
| stretch | Years, seniority, or a core domain/standard is clearly beyond the evidence |
| no-go | Core work is a different field (embedded hardware, pure sales, teaching), or a mandatory licence/certification is absent |

Judge on the real requirements, not the title. Experience years: compare to the master profile's
dated roles honestly; don't stretch freelance or overlapping periods to meet a number.

## 4. Pay check (mandatory before preparing anything)

Every role that reaches `strong fit` / `fit with gaps` gets a pay check **before** a CV is written.
A role without a recorded pay check must not be filled or queued.

1. **Listing:** salary shown on the listing → record it as "listed by employer/site".
2. **Glassdoor, always:** run `WebSearch` restricted to Glassdoor
   (`allowed_domains: ["glassdoor.com", "glassdoor.co.uk", "glassdoor.co.in", "glassdoor.ca",
   "glassdoor.com.au", "glassdoor.de"]`) for "<employer> <role> salary <city>" and
   "<employer> salaries <city>" (city and country from the config). Record the closest figure, whether
   it is role-specific, company-wide in that city, or not found, the sample size if shown, and the
   employee pay rating if shown. Ignore figures from other countries.
3. **Market proxy** only if Glassdoor has nothing relevant: Paylab, PayScale or similar, labelled as a
   proxy.
4. **Compare with the minimum** (`minimum_pay` in the config; convert annual or daily figures to the
   same period and currency): `meets`, `below`, or `unknown`. With no minimum configured, record the
   figure and `no minimum set`.
5. **Decide:** `below` with credible evidence → `No-go (pay)` unless the user overrides. Apply any
   pay-related standing rules (for example a junior-roles rule). `unknown` otherwise → continue, but
   flag it in the queue.

Record the result as a **Pay check** line in the review file and in the final-action queue entry,
with links, and in the ledger with `jobs.py paycheck` (listed, Glassdoor and level-matched market
ranges, the ad's experience band, sources). `jobs.py quote <job>` then gives the expected salary to
enter (answers.md). Never present an estimate as an offer.

## 5. Write the review

For a role worth preparing, write `job-reviews/YYYY-MM-DD-<company>-<role>.md`:

```markdown
# <Employer> — <Role>

- **Source:** <listing URL> · **Site:** <site>
- **Posted:** YYYY-MM-DD · **Expires:** YYYY-MM-DD or none · **Band:** fresh/aging/...
- **Employer type:** Direct / Recruiter / Offshore staffing (end client: <if known>)
- **Location / type:** <...>
- **Pay check:** <listed / Glassdoor / proxy, with links> → meets · below · unknown vs the configured minimum
- **Route:** <email to … / employer ATS at <domain> / guest form / account required> · **Setup cost:** light / moderate / heavy
- **Fit:** strong fit / fit with gaps / stretch / no-go

## Requirements

| Requirement | Bucket | Evidence or note |
|---|---|---|

## Selected projects and why

## Gaps and how the CV handles them

## Application questions and proposed answers

## Decision
```

In a sweep, roles that end as no-go or out-of-scope get one line each in the sweep file
(`job-reviews/YYYY-MM-DD-<site>-sweep.md`), not their own review.
