# Tracker

The tracker (`files.tracker` in the config, normally `application-tracker.md` in the workspace) is the human record. Keep one row per role. Update the
existing row rather than adding another. The file defines its own statuses and record-keeping rules:
read them before editing and follow them.

## Statuses

`Discovered` · `Reviewing` · `Prepared` · `Awaiting user confirmation` · `Submitted` · `Follow-up` ·
`Interview` · `Offer` · `Rejected` · `Withdrawn` · `Closed/Expired` · `No-go` ·
`Skipped—extensive setup` · `Blocked—<short reason>`

## Row format

`| Employer | Role | Employer type | Status | Posted | Deadline | Date submitted | Job link | Application destination | Fit summary | Documents / review | Next action |`

- Employer type: `Direct` (the hiring company itself), `Recruiter` (an agency hiring for a named or
  unnamed client: wording like "our client seeks"), or `Offshore staffing` (an agency that employs or
  places the user to work for an overseas client, usually from its own office hub). Name the end client
  in the fit summary when the listing reveals it.
- Dates `YYYY-MM-DD` in the config's timezone.
- Keep both the listing link and the real application destination.
- Fit summary: class + the one or two decisive strengths and gaps.
- Documents: relative links to the review, CV markdown and email draft.
- Next action: concrete ("waiting at Submit in the open tab", "user to sign in to Workday").
- `Submitted` only after a confirmed, verified submission; put the evidence in Next action
  ("SuccessFactors showed 'Your application has been sent'").
- Never put passwords, OTPs, ID numbers or other secrets in the tracker. If a credentials section
  exists, don't add to it and tell the user it should be removed.

## Final-action queue (end of a sweep or prepare/fill run)

```markdown
## Ready for your go-ahead

### 1. <Employer> — <Role>  (strong fit · <employer type> · closes YYYY-MM-DD)
- **Destination:** <email address / ATS URL> · tab open: yes/no
- **CV:** <cv_dir>/<cv filename>.pdf (2 pages) · link the .md so the user can check it
- **Email / answers:** <full email text, or each question → answer>
- **Pay check:** <listed / Glassdoor figure with link / proxy> → meets · below · unknown vs the configured minimum
- **Gaps to know:** <one line>
- **Open questions:** <fields you need from the user, or "none">
- Say **"submit <Employer>"** to send this one.

## Blocked
- <Employer> — <Role>: <blocker in one line>

## Not pursued
- <Employer> — <Role>: no-go, <reason>

N listings scanned · N in scope · N ready · N blocked · N no-go
```
