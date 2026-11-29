# CV tailoring

## Rules

- Short factual summary in the job's vocabulary. No self-ranking ("senior", "mid-level") unless
  the job title uses it and the evidence supports it.
- Plain grouped skills. Only list skills the job asks for or that support the narrative.
- Experience first, strongest matching role on top within reverse-chronological order.
- Direct verbs: built, delivered, supported, improved, automated, fixed, maintained, investigated.
- Every CV has a **Selected projects** section with the 2–3 projects that best match this job,
  chosen fresh for each application (see Choosing selected projects).
- Never carry unrelated project text from another tailored CV. Never evidence-speak
  ("strong evidence for…").
- GitHub and LinkedIn in the header only.
- Education exactly as the master profile records it.
- Target two pages.

Before rendering, check every bullet against the master profile or contribution index. If you
can't point to the source line, cut it.

## Choosing selected projects

Projects are often the strongest evidence on a CV, so pick them deliberately for each job instead of
reusing the last CV's choice.

1. **List the job's top requirements** from the fit review (the 4–6 that decide the hire).
2. **Score every project** in the master profile's Projects section (and any evidence files in the
   config) against those requirements: how many it directly evidences, how strongly (production and
   client work beats learning or hobby projects), and how recent it is.
3. **Pick the top 2–3.** Prefer production systems. Use niche projects (mobile, hardware, research)
   only when the job is in that niche. If the user's standing rules file has a project selection
   guide, start from it, but still score.
4. **Write each project for this job:** name it, say what it is in a few words, put the technology the
   job cares about in the heading when it matters (e.g. "(PostgreSQL, DynamoDB)" for a data role), and
   describe the parts that match the job, from the source files only.
5. **Don't repeat the experience bullets.** If a project is already an experience bullet, move the
   detail into the project entry and shorten the bullet, or pick the next project.
6. **Verify specifics when they matter.** If the job hinges on a detail the profile doesn't state
   (which database, which framework version), check the user's own repositories or files when they
   are available locally, and suggest adding what you confirm to the master profile.
7. **Record the choice** in the fit review ("Selected projects: A, B, C, because …") so the user can
   see why each was picked and change it.

## Markdown format for `render_cv.py`

```markdown
# Alex Doe

Lisbon, Portugal · +351 900 000 000 · alex.doe@example.com · [LinkedIn](https://www.linkedin.com/in/example) · [GitHub](https://github.com/example)

<one summary paragraph>

## Skills

- **Group label:** item, item, item

## Professional experience

### Employer — Role title
Month YYYY – Month YYYY

- Bullet
- Bullet

Technologies: comma-separated list.

## Selected projects

### Project name
One-paragraph description.

## Education

**Example University, City** — BSc Computer Science, 2018–2022
```

How it maps to `cv-template.css`:

- `# Name` → `header.header h1.name`; the next paragraph → `p.contact` (email becomes a `mailto:` link).
- The paragraph after that → `p.summary`.
- Any `##` → `section.section` + `h2.section-title`.
- Section named like *skills* → list items become `div.skills > p`.
- Section named like *experience* → each `###` is an `article.role` with `.role-head`
  (`.role-title` + `.role-date` from the first line under it), bullets, and `p.technologies`
  for a line starting `Technologies:`.
- Section named like *project* → each `###` is an `article.project` with `.project-title` + `.project-desc`.
- Section named like *education* → `section.section.education`.
- Inline `**bold**`, `*italic*`, `[text](url)` are supported.

## Render and check

```bash
python3 <skill-dir>/scripts/render_cv.py "<workspace>/<cv_dir>/<cv filename>.md"
```

It writes the `.html` and `.pdf` next to the markdown and prints checks:

| Check | Pass when |
|---|---|
| pages | 1–2 pages (3 is a WARN) |
| links | at least 3 clickable links (email, LinkedIn, GitHub) |
| header/footer | no `file://`, no date/time stamp, no page-title header in the text |
| contact | name, email and phone appear in the text |

Fix every FAIL by editing the markdown and re-running. Never hand-edit the HTML: the markdown is the
working copy.

## Letters and emails

Only when the route asks for one. Keep to three short paragraphs: the role and why it fits, two or
three evidenced strengths in the job's words, and a close. Save as
`application-drafts/YYYY-MM-DD-<company>-<role>-email.md` with `To:` and `Subject:` lines on top. A
separate cover-letter PDF is needed only when the form has a distinct cover-letter upload.
