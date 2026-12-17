# Application routes

Job sites are often only a discovery layer. Always follow the employer's stated method of application.

## Setup cost

| Cost | Looks like | Default |
|---|---|---|
| light | Email with CV; guest form with CV upload; existing signed-in account with job-specific fields only | Prepare and fill |
| moderate | New account with email verification, then a short form | Ask the user once in the queue, before creating the account; the user sets the password |
| heavy | Long multi-section profile before the job form: National ID, date of birth, address history, religion, marital status, multiple references, full education transcripts | `Skipped—extensive setup`; record what it asked for |

Deadline within 24 h: light routes only.

## Email

1. Recipient and subject exactly as the listing asks (include any reference code it specifies).
2. Write the body to `application-drafts/`.
3. In the user's browser, open their webmail compose screen in a new tab (Gmail, Outlook, …), fill
   To / Subject / body, and attach the tailored PDF with `file_upload`. Leave it as an unsent draft and
   don't click Send.
4. In the queue, show the recipient, subject, full body and attachment name.
5. On confirmation: click Send, then verify it's in Sent.

Never send from an address other than the user's own, as recorded in the master profile.

## Employer site or ATS

1. Check the destination domain belongs to the employer or a known ATS (SuccessFactors, Workday,
   Zoho Recruit, PeoplesHR, Greenhouse, Lever, BambooHR, applytojob/JazzHR, CSOD, Recruitee, SmartRecruiters).
2. Confirm the role is listed there and open. If the ATS no longer lists it, record `Closed/Expired`.
3. Signed in already → continue. Login required → ask the user to sign in in the tab, then continue.
   No account → apply the setup-cost table above.
4. Fill each page, upload the PDF, re-read the page after every Next, and stop at the final button.
5. Record the exact answers given to non-trivial questions in the review file so the queue can show them.

## Guest form

Same as ATS, minus the account. Watch for a consent checkbox: it's a pause-and-ask field unless it's
a plain privacy acknowledgment required to submit, in which case show it in the queue and let the
submission confirmation cover it.

## ATS notes (seen in practice)

- **Phenom / Workday career sites** (e.g. large insurers): uploading a CV opens a "resume uploaded"
  popup that swallows typing until dismissed; its parser fills fields and can duplicate the phone
  country code. Re-uploading a CV later resets degree and skills fields: check every step again.
  Some text fields only register real keystrokes; if a value doesn't stick, type a space and
  backspace, then Tab out.
- **Workday (candidate account)**: the user creates the account and signs in; email verification
  may be needed first. Its CV parser can merge one job's text into another's description and append
  CV sections (projects, links) to the last job: compare every experience against the CV. Edit My
  Experience in one pass before moving forward: going Back and saving again can silently drop
  entries that already existed. If that happens, delete all rows and re-add every job as new rows in
  a single visit, then continue straight to Review and verify there. Skills are a search picker:
  type, Enter, then click the result label (not its checkbox).
- **Jobvite** guest forms: a data-consent step comes first (pause-and-ask), then two pages; "Send
  Application" is the final action. The optional salary field is numeric with no currency: leave it
  blank rather than risk the number being read in the wrong currency.
- **HubSpot forms** used by recruiters: the final Submit may trigger an image reCAPTCHA. Ask the user
  to solve it, then verify the success message.

- **Cornerstone (`*.csod.com`):** often a guest application (no account): contact, CV, source question,
  consents, Submit. The CV file name must be 50 characters or fewer (upload a short-named copy, e.g.
  `<Name>-<Employer>-<Role>.pdf` shortened). The `resumeFileUpload` input is hidden; if `file_upload`
  shows no file, remove its `hidden` class and give it a visible size, then upload again. Success page:
  "You have successfully applied to <role>".

## Stop conditions

CAPTCHA or bot check, payment or "processing fee" requests, notarisation/assessment fees (a known
scam pattern), redirects to a domain unrelated to the employer, account recovery prompts, or a form
that keeps rejecting valid input. Record the blocker with what you saw and move on.
