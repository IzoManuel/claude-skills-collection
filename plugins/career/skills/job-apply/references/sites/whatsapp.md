---
key: whatsapp
name: WhatsApp groups and channels
market: Any (job channels and groups the user follows or joins)
status: active
signed_in: yes
pace: budget=30 daily_cap=60 gap=10-20 cooldown_days=7
---

# WhatsApp adapter

- **Base URL:** https://web.whatsapp.com/
- **Market:** whatever job channels and groups the user follows or has joined; the channel directory
  is filtered to the user's country
- **Mapped:** supervised run on 2026-12-18 (Kenya, Brave, WhatsApp Web)

Runs when the user names WhatsApp, says "all", or has `whatsapp` as a default site. It is a
**discovery source only**: a WhatsApp post leads to an employer page, an email or a job board, and the
normal workflow (fit review, CV, route, confirmation gate) runs from there.

## Account safety (read first)

WhatsApp's Terms of Service forbid automated access, scraping and unofficial clients, and WhatsApp
bans numbers that behave like bots. The account is the user's phone number: losing it costs far more
than any listing.

- WhatsApp Web in the user's own browser only, through the extension. Never whatsapp-web.js, Baileys,
  an API, or any unofficial client.
- **Read-only.** Never send, reply, react, forward, vote in a poll, edit a profile, leave a group, mute,
  archive, delete or report anything. Never message a poster, recruiter or admin, even when the post
  says "inbox me": give the user the contact and let them decide.
- Every chat or channel opened, directory search, scroll-load and follow goes through
  `pace.py next --site whatsapp …` (budget 30 per sweep, 60 per day, 10–20 s apart). No `GO`, no action.
- Opening a group marks its messages read on the user's phone. Open only the job-relevant groups the
  sweep needs, never personal or family chats, and never read 1:1 chats at all.
- Stop at once on "You're temporarily banned", "unusual activity", a logout, or a QR code reappearing:
  `pace.py stop --site whatsapp --reason "<what appeared>"`, close the tab, tell the user.

### Following and joining

| Action | Who sees it | Rule |
|---|---|---|
| Follow a channel | Nobody: channels hide followers' names and numbers | Allowed when the user asked for WhatsApp discovery and the channel is clearly a job channel for their market or field. Record each follow in the sweep notes; the user can unfollow any time. At most 5 new follows per sweep |
| Join a group by invite link | Every member sees the user's phone number and name | **Ask first**, one line per group: name, member count, where the link came from, and why it fits, unless the user's standing rules give permission to join on their behalf (then join and report each one). At most 5 new joins per sweep. Never join groups that charge a fee or ask for personal details |
| Leave, mute, unfollow | — | Never on your own; tell the user how |

## Sign-in

The user links WhatsApp Web by scanning the QR code with their phone in the chosen browser. Claude
never scans, never handles the code, and never links a device. If a QR code shows, ask the user to link
the device and wait.

## Helpers

Paste `scripts/sites/whatsapp.js` with `javascript_tool` once per page load (a full reload wipes it).
Clicking around inside WhatsApp Web does not reload, so the helpers stay.

| Call | Returns |
|---|---|
| `__waList()` | Chat list rows as `index\|name\|last activity\|unread` for whatever filter tab is active (All, Groups, or the Channels list) |
| `__waDirectory()` | Channel directory search results as `index\|name\|followers\|FOLLOWING?` |
| `__waOpen("<exact name>")` | Opens a chat or channel (dispatches mouse events; a plain `.click()` does nothing) |
| `__waReset()`, `await __waScroll('bottom' \| 'up')`, `__waCollect()`, `__waOldest()` | Gather loaded posts into a map while scrolling up; returns the count; `__waOldest()` is the oldest ISO date gathered |
| `__waJobs("<since ISO date>")` | Job-like posts since the date: `index\|date\|chat\|first 260 chars\|links`; `__waMore(n)` for more |
| `await __waSweep("<name>", "<since>", 8)` | Open a chat, gather posts back to `since` (8 scrolls), and add its job-like posts to `window.__waAll` (deduped). Keep each call to 8 scrolls: `javascript_tool` times out after about 45 s. If `oldest` is still after `since`, call `await __waUp(since, 8)` then `__waFinish(since)` |
| `__waShow(from, n)` | Lines from `window.__waAll` across all chats read this sweep |
| `window.__waDateOrder = 'mdy'` | Set when WhatsApp shows US-style dates (default `dmy`) |

Read loop for one chat: one `pace.py next --site whatsapp view` before opening it; the scrolls inside
the open chat run in the same call, about 2 s apart, at most 15 per chat (busy groups cover only a few
days per 8 scrolls, so the window is "since the last WhatsApp sweep", not 14 days, once sweeps are
regular):

```js
const r = __waOpen('<exact chat name>'); await new Promise(x => setTimeout(x, 4000));
__waReset(); await __waScroll('bottom'); __waCollect();
const log = [];
for (let i = 0; i < 15; i++) {
  await __waScroll('up'); log.push(__waCollect() + '@' + __waOldest());
  if (__waOldest() && __waOldest() < '<since>') break;
}
r + ' ' + log.join(' ') + '\n' + __waJobs('<since>')
```

## Discovery

1. **Joined groups:** Chats → **Groups** filter → `__waList()`. Pick the job groups (names with jobs,
   careers, vacancies, ICT/IT jobs) and the user's tech communities, which also post roles. Skip
   personal, family, church, business-promotion and event groups.
2. **Followed channels:** Channels tab → `__waList()`.
3. **New channels:** Channels → *Explore channels* → search box. Queries: `jobs <country>`, `<field>
   jobs <country>` for each target field (tech, ICT, software, data), `remote jobs`, and the job boards
   the user already uses (BrighterMonday, MyJobMag, Fuzu…). `__waDirectory()` reads results. The
   directory's free-text search is weak and country filtering loose: generic queries ("tech jobs",
   "software developer") return mostly Indian or personal channels; `jobs <country>` works best. The
   directory preview shows no posts, so judge by name, follower count and owner, then follow. Right
   after following, the Channels list (`__waList()` on the Channels tab) shows the channel's **last
   post date**, and its recent posts load when opened. Many job channels are dormant (no post for
   months): list any whose last post is over 60 days old in the report as "dormant, consider
   unfollowing" and don't count them as sources.
4. **Groups found on the web:** WebSearch for `"chat.whatsapp.com" <field> jobs <country>` and
   blog lists of job groups. Treat these as candidates for the ask-first join list; prefer groups run by
   known communities or job boards; skip any that ask for payment.
   Check each link before listing or joining it: open `https://web.whatsapp.com/accept?code=<code>`
   (one paced `view`; it reloads WhatsApp Web, so wait about 25 s). The dialog shows the group name,
   creation date, member count, description, and whether it belongs to a community (joining a
   community group also adds the user to its announcement group). "Invite link was reset" means
   dead; no dialog and an open chat means the user is already a member. Press **Cancel** to leave
   without joining, or the dialog's **Join group** / **Request to join** (admin approval) to join.
   Click buttons with a mousedown, mouseup, click sequence. Public `chat.whatsapp.com` pages don't
   show the group name.
5. **Window:** posts since the last WhatsApp sweep (first run: 14 days).

## Reading posts

- **Newly joined groups show nothing from before the join.** They become sources from the next sweep.
- Big channels (Government Jobs Alert Kenya) post 5–10 bulk notices a day ("X has announced N vacancies",
  linking to aggregators such as runinga.com). Filter the gathered posts in the page for ICT and tech
  words before reading, then read the aggregator pages (web fetch) for the ICT roles inside, and check
  each on the employer's own portal. Many bulk notices are promotional public-service posts or have
  already closed by the time they are read.

- `__waJobs` keeps posts matching job words. Skim its lines; drop promotions, courses, "send CV to
  this number for a fee" and pyramid offers.
- Image-only flyers show as `Photo` with no text. When a flyer looks relevant (caption or chat
  context), open it and read it with a screenshot, sparingly.
- For each real role, find the original posting: the link in the post, else a search for the employer
  and title on the employer's site or a job board. Candidates use `site: whatsapp`, `url` = the
  original posting (or `whatsapp:<chat>#<date>` when there is none), `employer`, `title`, `posted` =
  the post date, `snippet` = the post text. Then `jobs.py filter` as usual; most WhatsApp posts are
  reposts of board listings, and filter marks them `seen`.

## Dates

`data-pre-plain-text` holds `[HH:MM, D/M/YYYY] Sender:` (or M/D/YYYY on US locales; set
`__waDateOrder`). `__waIso` converts it to ISO.

## Apply flow

None on WhatsApp. Follow the original posting's route. Email-only posts follow the email route in
routes.md (draft, user confirms the send). "Send your CV on WhatsApp to 07…" posts: give the user the
number and post; never send it yourself.

## Quirks

- Chat list rows open only with a mousedown/mouseup/click sequence (`__waOpen` does this).
- The message pane is virtualised: only a screenful of posts is in the DOM. Collect after every scroll.
- Multi-line posts have nested `data-pre-plain-text` nodes; `__waCollect` keeps only the outer one.
- Groups show channel-style admin posts and member chatter mixed; most chatter is not job-related.

## Never

Send, reply, react, forward, vote, join a group without approval, pay, share the user's number or CV
in a chat, scrape member lists or phone numbers, open 1:1 chats, use any unofficial client or API.
