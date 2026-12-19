---
name: sqm-mancom-deck
description: "This skill should be used when the user asks for \"the ManCom deck\", \"this week's ManCom\", \"build the QM 8.4 deck\", \"weekly SQM report\", \"fill the ManCom template\", or when the scheduled weekly SQM run fires on Monday. It clones the HGPH ManCom full template (QM 8.4), fills every Auto slide from the extractors, keeps Fill-in slides for the team, fills Waiting slides whose source is now connected, and makes a Google Slides copy."
metadata:
  version: "1.0.0"
---

# HGPH ManCom deck (view 2 of 2)

The weekly ManCom update, built from the **full template** `HGPH ManCom · Full template · QM 8.4` (slug `176733bb-31eb-4fcd-87ed-f0b3f21d8347`, 115 slides). Runs Monday 06:13 Manila for the week just ended.

## Period

- **Week:** the previous Monday to Sunday, Manila time (`previous_week()`). Comparison: the week before.
- The old ManCom used Friday to Thursday; say so in the cover notes.
- Month figures use the last full month and month to date; YTD runs from 1 January.

## The template's three slide kinds

Every slide carries `data-qm-kind` on its `<section>`, and its tag box says the same:

| Kind | Tag | What the agent does |
|---|---|---|
| `auto` | "Auto · <source>" | Rebuild from the extractors every week. Nobody edits these by hand. |
| `fill` | "Fill in" | Copy as is. The team replaces every [bracketed] item by Friday 5 pm. Never invent their content. |
| `wait` | "Waiting · <source>" (with `data-qm-source`) | If the source's extractor returns data, rebuild the slide as a chart and change it to `auto` with an "Auto · <source>" tag, keeping the Manager's comments box. If not, copy the grey frame unchanged. |
| `guide` | "How to use this deck" | Copy unchanged. |

Each slide's `<aside>` holds an `AGENT:` note with the exact filter or measure (for example "Filter team = Billing; weekly received/resolved and SLA met share, YTD"). Follow it; it overrides any default here.

## 1. Extract

Run once for the week, in this order, and keep each result:

| Section in the template | Skill |
|---|---|
| Glance, Aircall section (`calls-week`, `calls-trend`, `callbacks`, `aircall-tags`) | `aircall-extract` then `aircall-qm-metrics` for the week and the week before; 4 weeks for `calls-trend` |
| Callbacks | `callback-tracker-extract` |
| Inquiries (`zoho-leads`, `pipeline`, `ytd-*`, `engagement`, `growth`) | `zoho-leads-extract`: last full month by hub and status, MTD, year by month with conversion, HS Intro |
| CSAT (`csat-overall`, `csat-<function>`, `nps`) | `survicate-csat-extract` |
| Enrollment, CRM, internal (`weekly-enrol`, `crm-*`, `int-*`, `retention-cycle`, `reenrol-cycle`) | `dynamics-crm-extract` (often NOT_CONNECTED) |
| HappyFox and Records (`hf-*`, `rec-*`) | `happyfox-extract` (often NOT_CONNECTED) |
| Sources slide (`coverage`) | `sqm-sources` health check |

Check `aircall-tags` and `hg-assistant` slide notes for their source; if no extractor covers it, keep the slide as the template has it.

## 2. Build

1. `create_from_type` with the Slides type (slug `3e9dc3d6-8a10-4143-ac0b-5af4f2b03a61`), title `HGPH ManCom Update · QM 8.4 · <d Mon yyyy>` (the Monday of the run). A new deck every week.
2. `list_files` on the template, then `copy_file` from it: `project/deck.css`, `project/ds/anchored/tokens.json`, and every slide file (`more_files`, in batches). Copy its pictures with `copy_asset` (the `/_blob/` ids in its slides).
3. Write `project/deck.json` from the template's: same `order` and `sections`, new `title`, `createdOnFiles.at` = now.
4. Rewrite only what changes: every `auto` slide with this week's numbers and takeaway subtitle; `wait` slides whose source returned data; footers' date and source line ("Source: Aircall, 8 to 14 Dec 2026"); the cover date; `glance`; `coverage`; `actions`; `close` (next update date). Reuse the reference markup: the template's `glance`, `calls-week`, `zoho-leads` and `csat-overall` show the exact bar, card and side-card classes.
5. `actions-review`: copy last week's `actions` slide content from the previous ManCom deck (find it with `list_artifacts` query "HGPH ManCom Update") as the list to review, if it exists.
6. Publish with `publish_files` (mode `patch`), batches of 15 files at most, `project/deck.json` first.
7. Look at the result before reporting: check `glance`, `calls-week`, `zoho-leads`, `csat-overall`, `coverage` and `actions` for overflow, text under 24 px and overlaps.

## 3. Content rules

- **Glance:** five stat cards: admissions answer rate, callers lost at the main number, open callbacks, last month's (or MTD) inquiries, and conversion or CSAT; each with last week's comparison.
- **Calls:** option lines handled vs missed ("x of y", %), routed-handled and outbound cards, the main-number card with the stacked IVR / outside hours / under 10 s bar and the lost share. `calls-trend`: 4 weeks, with the weakest hours from the hourly data.
- **Leads:** Main and No hub on one scale, regional hubs on a larger stated scale; status summary; MTD callout.
- **CSAT:** bars by function, YTD, on a 3.5 to 5.0 scale (say so in the key) with the 4.5 target line; navy/sage at or above, coral below; last month beside each; side cards for YTD, last month vs the month before, and month-to-date ratings. Coral flag when no ratings in the last 7 days. NPS only with 30+ responses.
- **Coverage ("Sources in this report"):** one status card per source: Live, Needs IT setup, Not connected.
- **Actions:** six numbered proposals drawn only from this deck's numbers, labelled as proposals for ManCom to assign.
- Same visual rules as the Pulse: AnchorEd look, **no tables or grids of numbers on any slide**, bars to scale with value labels and a key, speaker notes on every content slide with week-on-week comparisons, definitions and caveats.
- Never show phone numbers. Never invent a number: a failed source keeps its slide with "Data unavailable this week" and the reason in the notes.

## 4. Google Slides copy and report

With the google-workspace skill, copy the deck to Drive folder `AnchorEd QM / ManCom decks` (create if missing), bars as shapes. The run's final message (pushed and emailed): the week covered, the three headline numbers (admissions answer rate, lost at main, open callbacks) with last week's, the count of Fill-in slides the team must complete by Friday 5 pm, which Waiting sources are still waiting, both links, and a "Gaps:" line if any source failed.
