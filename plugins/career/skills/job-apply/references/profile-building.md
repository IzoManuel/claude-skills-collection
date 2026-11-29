# Building and maintaining the master profile

The master profile is the private, detailed source of truth. Every CV, letter and form answer is cut
down from it, so it should be long, specific and verified. A tailored CV is never better than the
profile behind it.

```
sources (old CV, LinkedIn, repos, portfolio, the user's answers)
   → master profile (private, long, verified)
      → fit review per job
         → tailored CV .md (2 pages, job vocabulary, 2–3 selected projects)
            → HTML (shared stylesheet) → PDF (checked) → application
```

## When to run this

- First setup, before the first sweep (`doctor` reports the profile as a template).
- The user asks: "build my master profile", "update my profile", "add my new job", "I finished a
  project".
- During applications, when new evidence is confirmed (a technology verified in a repo, a metric the
  user confirms, a new role). Propose the exact addition and write it once the user agrees.

## Step 1: Gather sources

Ask the user what exists and read everything they point to:

| Source | How to use it |
|---|---|
| Existing CV or resume (PDF, DOCX, Markdown) | Roles, dates, education, first bullet drafts |
| LinkedIn profile PDF export ("More → Save to PDF") | Titles, dates, headline, skills; compare with the CV and flag mismatches |
| Code repositories on this machine | Evidence of what the user actually built (Step 2) |
| Portfolio, live products, client sites | Product context and proof links |
| Previous applications, cover letters, performance reviews | Wording and outcomes already stated |
| The user, in conversation | Everything else (Step 3) |

Never import a fact only because a sample CV or template contains it.

## Step 2: Evidence audit from repositories (optional, strongly recommended for engineers)

When the user's repositories are available locally, verify ownership instead of assuming it:

1. Ask for the user's git identities (names and emails used in commits).
2. For each repository: `git log --author="<identity>" --format='%ad' --date=short | sort | sed -n '1p;$p'`
   for the active date range, and `git log --author="<identity>" --oneline | wc -l` for volume.
3. Find what they built: `git log --author="<identity>" --name-only --format=''` grouped by
   directory, plus commit subjects. Check current ownership with `git blame` on key files when it
   matters.
4. Confirm facts the CV will rely on from the code itself: database engines from settings files,
   frameworks from dependency files, infrastructure from templates, migrations and tests authored.
5. Ignore clones, vendored code, generated files, lock files and repos with no matching commits.
6. Record a short audit in the profile (repo, role, date range, confidence high/medium/low, what it
   proves). Keep commit counts private: they are evidence for the profile, not CV metrics.

A separate evidence file (for example `project-contribution-index.md`, listed under
`files.evidence` in the config) is useful when there are many repositories.

## Step 3: Interview the user

Ask short, specific questions, a few at a time (`AskUserQuestion` where available), and record the
answers in the profile. Keep unanswered ones in an **Open questions** section so later runs can ask
again.

- **Identity:** preferred name vs legal name on documents; name and headline used on LinkedIn (they
  should match the CV).
- **Each role:** what the product or company does, who used it, team size, what the user personally
  owned, hardest problem solved, what changed because of their work.
- **Numbers:** users, customers, volume, speed, cost, time saved, error reduction. Only real numbers;
  ask how each was measured. Unconfirmed numbers stay out of CVs.
- **Each project:** what it is, the user's part, stack, status (production, client, personal,
  learning), links.
- **Skills:** honest level for each (proficient / project experience / familiar).
- **Targets:** role families, seniority, locations or remote, deal-breakers, minimum pay.
- **Application answers:** walk through the checklist; tick only what the user confirms can be
  reused.

## Step 4: Write the profile

Follow `templates/master-profile.md`. Per role and per project, write:

- context (what it is, for whom),
- **strong bullet candidates** in the shapes from [cv-patterns.md](cv-patterns.md) (system, action,
  technology, outcome),
- **evidence to quantify** (numbers worth confirming later),
- technologies actually used.

Then write the cross-cutting sections: strongest career narrative, target roles with search keywords,
differentiators, current CV weaknesses, a reusable bullet bank grouped by job type, and one suggested
CV structure per target role family.

## Step 5: Verify with the user

Show a summary of what was added or changed (not the whole file) and ask the user to correct
anything wrong. Mark unverified items as questions rather than facts. Update the "Last evidence
review" date.

## Rules

- Facts only from sources or the user. When unsure, ask; don't fill gaps with plausible guesses.
- Keep the profile private: it lives in the user's workspace, never in this skill or any repository.
- Prefer concrete, verifiable statements over adjectives.
- When a tailored CV or form needs a fact that isn't in the profile, add it to the profile first
  (with the user's confirmation), then use it.
