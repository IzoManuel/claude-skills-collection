# Adjacent and pivot fields

Sweeps search the user's own field by default (the **core** track: `search.keywords` in the config and
the master profile's Target roles). Two optional tracks widen the net:

- **Adjacent:** related roles the user's current skills and evidence already fit, even though they are
  not the headline job title (for a software engineer: solutions or implementation engineering,
  technical training, application support, QA automation, systems analysis).
- **Pivot:** a step into a different domain the user could credibly move into, usually with a gap to
  explain (for a software engineer: product management, technical writing, data analysis,
  cybersecurity, instructional design).

Both lists live in the workspace's `fields.json` and are handled only through `scripts/fields.py`, so
nothing needs re-reading. Each field has an id, a name, why it suits the user, search keywords (title
words and LinkedIn queries) and, where the site has categories, site-specific slugs (MyJobMag field
slugs). A field is `suggested` until the user approves it; only approved fields are searched.

| Command | Use |
|---|---|
| `fields.py add --track adjacent\|pivot --id <kebab> --name … --why … --keywords "a,b" [--myjobmag "slug,slug"] [--linkedin "query,query"]` | Suggest a field, or update one by id |
| `fields.py approve <ids> \| --all [--track …]` / `drop <ids>` | The user approves or removes fields |
| `fields.py list [--track …] [--all]` | Approved fields (`--all` includes suggestions) |
| `fields.py keywords --track core\|adjacent\|pivot\|all [--json]` | Search keywords for a track, approved fields only |
| `fields.py sites --track adjacent\|pivot\|all --site myjobmag` | Comma-separated site categories for that track |
| `fields.py remind` | At most once a week: a one-line nudge that the tracks exist (or that suggestions wait for approval). Show its output as is |

## Suggesting the lists

When the user asks (or on first setup, after the master profile is built), suggest 4–6 adjacent and
3–5 pivot fields from the profile: the skills and evidence they already have, their seniority, and the
local market. For each, give a one-line why and the honest gap. Record each with `fields.py add`, show
the list in one message (numbered so the user can approve by number), then `fields.py approve` what
they choose. Invite them to add their own. Adjacent fields should be ones a reviewer would accept
without a story; pivots need one, so keep pivot CVs explicit about transferable evidence.

## Sweeping with tracks

- Default sweep: core only. Run `fields.py remind` in preflight and show its line.
- "sweep adjacent", "sweep pivot", "all fields" or "sweep everything": run core plus the named tracks.
- Per track, collect with that track's sources: MyJobMag `collect --fields "$(fields.py sites --track adjacent --site myjobmag)"`,
  LinkedIn searches from `fields.py keywords --track adjacent` (respect the site's search budget; trim to
  the strongest 2–3 queries per track), WhatsApp posts filtered with the track's keywords.
- Filter each track's batch with `jobs.py filter --track <track>`: listings are tagged, title hints use
  that track's keywords, and anything already seen under another track is deduplicated as usual.
- Fit review applies the same rules; for pivots, record the gap and the transferable evidence in the
  reason. Notes tag non-core listings with `[adjacent]` or `[pivot]`.
- Report results grouped by track so the user sees what each track is worth.
