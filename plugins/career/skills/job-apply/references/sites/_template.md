---
key: <short-lowercase-key>
name: <Site display name>
market: <Country, region, or "Any">
status: draft
signed_in: <yes if searching or applying needs the user's account, else no>
pace: budget=40 daily_cap=80 gap=8-15 cooldown_days=3
---

# <Site name> adapter

- **Base URL:**
- **Market:**
- **Mapped:** <date of the supervised first run>

## Account safety

<Only for signed-in sites: the site's rules on automation, what to never click, and which pages mean
"stop" (checkpoint, CAPTCHA, limits). Every load goes through pace.py.>

## Sign-in

<Does reading need an account? Does applying happen on the site? What the user must do personally.>

## Discovery

- Search or listing URL, with every parameter explained (location, date window, level, sort):
- Where search keywords come from (normally the master profile's Target roles):
- Pagination and how far to go:
- Card extraction recipe (JS snippet or `get_page_text` markers):

## Detail page

<Where the posted date, deadline, salary, requirements, employer type and application method appear.>

## Dates

<Formats, missing years, relative dates ("3 days ago"), time zone.>

## Apply flow

<On-site form (steps, final button), redirect to the employer, email, or proposal/bid for freelance
marketplaces. Which step is the final action that needs the user's confirmation.>

## Quirks

## Never
