# Contributing a skill

Skills here are for personal, everyday use: job search, admin, paperwork, planning. Each one should
be useful to anyone who installs it, not just its author.

## Where it goes

- Same area as an existing plugin → add `plugins/<plugin>/skills/<new-skill>/`.
- New area → add `plugins/<new-plugin>/` with `.claude-plugin/plugin.json`, then list it in
  `.claude-plugin/marketplace.json`.

## What a skill contains

```
SKILL.md        front matter (name, description with trigger phrases) + instructions for Claude
README.md       for humans: what it does, requirements, first run, safety
references/     detail Claude reads only when needed
scripts/        deterministic helpers; Python standard library only
templates/      starter files the skill copies for a new user
evals/          example prompts and expected behaviour
```

## Principles

1. **No personal data in the repo.** Names, addresses, accounts, file paths and preferences belong in
   a per-user config (for example `~/.config/<skill>/config.json`) and in files the user chooses.
   Ship templates, not someone's real files.
2. **Onboard on first run.** The skill checks its setup (a `doctor`-style command), tells the user
   what it can do and what's available, asks for what it needs, and suggests a system-wide install if
   it isn't installed that way.
3. **Human confirmation for anything irreversible**: sending, submitting, paying, deleting, accepting
   terms.
4. **Never handle secrets**: passwords, one-time codes, payment details, government IDs.
5. **Extensible by data, not code**: where a skill works with many sites or providers, make each one a
   small file with a header the skill discovers automatically.
6. **Polite automation**: pace anything that runs inside a signed-in account, and stop on any
   security check.

## Checks before a pull request

```bash
claude plugin validate .
```

```bash
python3 -m py_compile plugins/*/skills/*/scripts/*.py
```

Then run the skill's own `doctor` (or equivalent) against a throwaway config, and try its evals.
