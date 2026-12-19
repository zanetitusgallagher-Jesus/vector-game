---
name: sqm-daily-pulse
description: "This skill should be used when the user asks for \"the daily pulse\", \"HGPH pulse\", \"yesterday's calls and leads\", \"send the pulse\", \"run the daily SQM\", or when the scheduled daily SQM run fires. It builds the HGPH Daily Pulse: a 5-slide AnchorEd deck on yesterday's Aircall calls, Zoho leads and open callbacks, a Google Slides copy, and a short pushed summary."
metadata:
  version: "1.0.0"
---

# HGPH Daily Pulse (view 1 of 2)

A short morning read for Ryan and ManCom: what happened yesterday on the phones and in the pipeline, against the same weekday last week, and what to act on today. It runs unattended at 06:57 Manila, Monday to Friday.

## Period

- **Day covered:** yesterday, 00:00 to 23:59 Manila time.
- **Monday:** cover Saturday and Sunday together as "the weekend", compared with the weekend before.
- **Comparison:** the same weekday last week. Month to date runs from the 1st to the day covered.

## 1. Extract (run the extractors; do not query sources directly here)

| Data | Skill | Call |
|---|---|---|
| Calls by line, main-number losses, outbound | `aircall-extract`, then `aircall-qm-metrics` | `window_for(day, day)` and the comparison day; `hgph_metrics()` per window |
| Leads by hub and status, month to date | `zoho-leads-extract` | queries 1 and 3, for the day and the comparison day |
| Open callbacks by line and agent | `callback-tracker-extract` | this morning's reading |

Run the Aircall day and comparison day in one workbench session. A FAIL from any extractor: keep going, mark that card and slide "Data unavailable today" and put the reason in the notes.

Keep this morning's callback reading in the deck's notes ("Callbacks read <date time>: total N; per line …"). Tomorrow's run reads it from yesterday's Pulse to make the comparison, because the tracker keeps no history.

## 2. Flags (at most three, most serious first)

Use the thresholds in `sqm-sources/references/sources.md`. Typical flags: an admissions line under 80% answered; lost share at the main number over 15% or rising; over a quarter of leads with no hub; one line or one agent holding over half the open callbacks; a backlog unchanged since the last reading. Each flag is one heading and one sentence with the numbers. No praise, no filler; if nothing crosses a threshold, say "No flags today".

## 3. Build the deck

Structure (keep the ids; they match the reference deck):

| id | Slide | Content |
|---|---|---|
| `cover` | Hero cover | "HGPH Daily Pulse", day covered, comparison day, sources |
| `glance` | Navy, 4 stat cards | Admissions answer rate (Opt 1+2, in hours), callers lost at the main number, new Zoho leads, open callbacks; each with the comparison |
| `calls` | Calls by line | Option-line handled vs missed bars ("x of y", %), routed-handled and outbound cards, main-number card with a stacked bar: IVR hang-ups / outside hours / under 10 s, and the lost share |
| `leads` | New leads | Stacked bars by hub and status for the day and the comparison day, month-to-date side card with the no-hub share |
| `callbacks` | Navy, callbacks and flags | Open callbacks per line bar list, total and top agent, then the flags |

How:

1. `create_from_type` with the Slides type (slug `3e9dc3d6-8a10-4143-ac0b-5af4f2b03a61`) and title `HGPH Daily Pulse · <d Mon yyyy>` (the run date). A new deck every day.
2. Copy the frame from the reference Pulse (slug `1137ec89-026f-41c7-a6ea-885b20d8d08f`) with `copy_file`: `project/deck.css`, `project/ds/anchored/tokens.json`, and the five slide files. Copy its pictures with `copy_asset` (the `/_blob/` ids in its cover and footers).
3. Write `project/deck.json` (title, `order`, `sections`, `designSystems` record for AnchorEd, `"v":5`, `lists`, `format`) and rewrite each slide file with today's numbers, keeping the markup and classes. Bars are drawn to scale: state the scale in the notes (for example "26 px per lead").
4. Publish with `publish_files` (mode `patch`), three slides per call, `project/deck.json` with the first call.
5. Look at the result before reporting: nothing past the footer, no text under 24 px, no overlaps.

Visual rules (AnchorEd): ivory `#F3F2EE` and navy `#1A2744` slides, gold `#C8944A` rule at top, Georgia Bold uppercase titles with one plain subtitle that states the takeaway, Arial body at 24 px or more, sage/coral/teal accents, square corners, logo bottom-right. **Never a table or grid of numbers on a slide**: every data slide is bars, stat cards or bar lists. Every content slide has speaker notes with the definitions, the comparison and caveats (small bases, quiet comparison days).

## 4. Google Slides copy

With the google-workspace skill, build the same five slides in Drive folder `AnchorEd QM / Daily decks` (create it if missing). Draw bars as rectangles sized to scale in the same colours; never embed a Sheets table.

## 5. Send the pulse

The run's final message is the pulse itself (pushed to the phone and emailed). Plain text, under 15 lines:

```
HGPH Pulse · Thu 10 Dec · Amber
Admissions answered 63.6% (7 of 11) · last Thu 100% (4 of 4)
Lost at main number 5 (16.7% of demand) · last Thu 2
New leads 42 (23 no hub) · MTD 299
Open callbacks 54 (Opt 5: 40; JP holds 34) · Mon 60
Flags:
1 Opt 2 Enrollment answered 1 of 3
2 55% of yesterday's leads have no hub
3 Opt 5 backlog unchanged since Monday
Deck: <Claude link>  ·  Google Slides: <link>
Gaps: <source and error, only if any>
```

Status word: **Red** if admissions answer rate is under 70% or lost share over 25%; **Amber** if any flag; else **Green**.
