# Field mapping, reusable answers and standing rules

## Sources by field

| Field | Source |
|---|---|
| Name, email, phone, location, LinkedIn, GitHub | Master profile → Identity |
| Education | Master profile → Education, exactly as written |
| Employment history (employer, title, dates) | Master profile → Professional experience, dates exactly as recorded |
| Skills | Master profile → Skills, filtered to the job; only levels the profile states |
| Years of experience | Count from the dated roles in the profile; never round up or count overlaps twice |
| Short answers ("why this role", "describe a project", "how do you use AI") | Draft from the fit review and profile evidence; show the exact text in the queue |
| CV upload | The tailored PDF for this application |
| Cover letter upload | Only if requested; see cv-tailoring.md |

## Reusable answers

Two places hold answers that can be entered without asking again:

1. The master profile's **Application answers** checklist. A checked `[x]` item may be entered on
   ordinary forms. Unchecked items and "ask each time" go in the queue as open questions.
2. The user's **standing rules** files (`files.rules` in the config, normally
   `application-answers.md`). Read them before filling any form; they override the profile's
   "ask each time" notes where they say so.

Only the user edits these files. When the user says "from now on …" or "always …", propose the exact
wording to add to the standing rules file and add it once they agree.

## Pause-and-ask fields

Unless a checked answer or standing rule covers it: expected or current salary, ID/passport number,
date of birth, work authorization, notice period, relocation, references, demographic/EEO questions,
health, criminal record, misconduct findings, conflicts of interest, legal declarations, consents and
terms. Ask once per application; batch the questions with `AskUserQuestion` where available.

Consents and terms (data-processing consent, candidate terms, arbitration clauses, background-check
authorisations): summarise what accepting means in a few bullets, then ask. A user's "accept" covers
that employer's forms in the current run only.

## Expected salary

When a standing rule lets Claude fill expected salary, suggest a figure that matches what the employer
already pays for the role, not a fixed number. Use the role's pay check: the top of an advertised
range, else the upper end of the employer's Glassdoor (or similar) range for that role and level,
else the upper end of the market range for that role and level. Fall back to the profile's minimum
only when there is no pay data. Record the pay check with `jobs.py paycheck <job> --listed … | --glassdoor LOW-HIGH|none --market LOW-HIGH
--level "<the ad's experience band>" --sources …`, and enter only the figure `jobs.py quote <job>` prints;
it says when the figure is below the profile's minimum, which goes in the queue.

- The market range must be for the **ad's experience level**, not the user's: a "1-3 years" role is
  priced from junior figures even when the user has more experience. A Kenya-wide average that mixes
  all levels is not a market range for the role; find a level-specific one or take the band's figures
  from level-split sources.
- `paycheck` refuses to record without the Glassdoor search (`--glassdoor none` when it found nothing)
  and without `--level`. Quoting far above what an employer pays can end an
application; quoting far below leaves money behind.

## Fields Claude never types

Government ID and passport numbers, passwords, one-time codes and payment details. Fill everything
else, leave these empty, and in the queue tell the user to type them into the open tab before saying
"submit". Check the field is filled (without printing its value) before submitting.
