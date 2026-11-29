# claude-skills-collection

Practical [Claude Code](https://claude.com/claude-code) skills for the personal side of life:
tasks you'd otherwise do by hand in a browser and a pile of documents. Each skill keeps your data on
your own machine, works from your own files, and stops before anything irreversible (sending,
submitting, paying) so you stay in control.

| Plugin | Skill | What it does |
|---|---|---|
| `career` | `job-apply` | Finds jobs on supported sites, checks fit and pay honestly, tailors a CV per job, fills application forms, and waits for your go-ahead before every submit. Ships with LinkedIn and MyJobMag; add any other site as a small Markdown adapter. |

More skills will be added over time. See [CONTRIBUTING.md](CONTRIBUTING.md) to add your own.

## Where to run it

**Recommended: the Claude desktop app (Code tab).** These skills work alongside your browser and your
files, and the desktop app makes that easy to follow: you can watch and take over the browser while it
works, open the generated CVs and reviews straight from the links it gives you, follow its task list,
and approve each step with a click.

**The terminal works too.** Everything runs the same in the `claude` CLI (and in the IDE extensions);
you just open the linked files yourself.

The desktop app and the CLI share the same setup (`~/.claude`), so installing once covers both.

## Install

### Recommended: system-wide (every session, every folder)

Installing as a plugin at **user scope** makes the skills available in every Claude Code session,
desktop app or terminal, whatever folder you start it in.

Run these once in a terminal (they apply to the desktop app as well):

```bash
claude plugin marketplace add IzoManuel/claude-skills-collection
```

```bash
claude plugin install career@claude-skills-collection
```

Or, inside Claude Code in a terminal:

```
/plugin marketplace add IzoManuel/claude-skills-collection
/plugin install career@claude-skills-collection
```

From a local clone (useful while editing the skills; changes apply in the next session):

```bash
git clone https://github.com/IzoManuel/claude-skills-collection.git ~/claude-skills-collection
```

```bash
claude plugin marketplace add ~/claude-skills-collection
```

```bash
claude plugin install career@claude-skills-collection
```

Start a new session afterwards (in the desktop app, open a new Code session). Skills from plugins are namespaced: `job-apply` appears
as `/career:job-apply`, and Claude also picks it up from plain requests such as "find me jobs".

### Alternative: personal skill without the plugin system

Copy or link a skill folder into your personal skills folder. It is then available in every session as
`/job-apply`:

```bash
mkdir -p ~/.claude/skills && ln -s ~/claude-skills-collection/plugins/career/skills/job-apply ~/.claude/skills/job-apply
```

### Project only

To use a skill in one project only, copy its folder into that project's `.claude/skills/`. It will
not be available elsewhere; the skill will suggest a system-wide install when it notices this.

## Requirements

- Claude Code: the **Claude desktop app (Code tab)** is recommended; the `claude` CLI and IDE
  extensions also work.
- Python 3.9 or newer.
- Skill-specific needs are listed in each skill's README. For `job-apply`: the **Claude in Chrome
  extension installed and signed in** in the browser you choose (Chrome, Brave, Edge), connected to
  Claude Code, and you **signed in to LinkedIn** (and your webmail) in that same browser. Optional:
  poppler-utils for PDF checks.

## Privacy

Skills here never send your data anywhere except the sites you ask them to use. Personal files
(profiles, CVs, trackers, configs) live in folders you choose, outside this repository. The
`.gitignore` keeps configs and ledgers out of commits if you work inside a clone.

## Layout

```
.claude-plugin/marketplace.json       lists the plugins in this repo
plugins/<plugin>/.claude-plugin/plugin.json
plugins/<plugin>/skills/<skill>/SKILL.md      instructions Claude follows
plugins/<plugin>/skills/<skill>/README.md     human guide for that skill
plugins/<plugin>/skills/<skill>/references/   detail loaded only when needed
plugins/<plugin>/skills/<skill>/scripts/      deterministic helpers (Python, stdlib only)
plugins/<plugin>/skills/<skill>/templates/    starter files for a new user
```

## License

MIT. See [LICENSE](LICENSE).
