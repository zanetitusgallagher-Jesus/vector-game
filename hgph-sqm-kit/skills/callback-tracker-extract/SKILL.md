---
name: callback-tracker-extract
description: "This skill should be used when the user asks for \"open callbacks\", \"callback backlog\", \"remaining calls for callback\", \"callbacks per agent\", \"read the Callback Tracker\", or when the HGPH Daily Pulse or ManCom deck needs callback data. It reads the SUP 1.0 Callback Tracker Google Sheet (New Mancom Report tab) read-only and returns open callbacks per line and per agent."
metadata:
  version: "1.0.0"
---

# Callback Tracker extractor (HGPH SQM)

Read-only. Use the Google Sheets connector's `get_values` (or `get_spreadsheet` to find the tab); never write to the sheet.

## Read

- Spreadsheet `1uNu_Y2gICq-8h6Ka-zuKG57Gwt32jX0k8Zpk2c1CfAI`, tab `New Mancom Report`, range `B1:I40`.
- The tab holds two pivots: open callbacks **per line** and **per agent**, with a status (normally `New`). Find each block by its header row instead of fixed row numbers; the pivot grows and shrinks.
- If the tab or range is missing, call `get_spreadsheet` once to list tabs, use the one named like "Mancom Report", and say which you used.

## Output

```json
{"read_at": "2026-12-11T07:05:00+08:00", "total_open": 54,
 "by_line": {"Opt 5 · HG Enrolled": 40, "Opt 3 · Billing": 8, "Opt 4 · Records": 5, "VCIS": 1},
 "by_agent": {"JP": 34, "Camille": 7},
 "statuses": {"New": 54},
 "checks": {"status": "PASS", "notes": []}}
```

## Rules

- The tracker keeps **no history**. Comparisons come from the last reading stored by the views: the previous deck's notes or `qm.callback_snapshots` in Supabase when a project is named. Say "no reading for <date>" when none exists.
- VCIS and Learning Plus rows are outside the six HGPH Aircall lines but are on the tracker; keep them, labelled.
- Agent first names only, as the tracker shows them. Name an agent on a slide only for a concrete, fixable pattern (for example one agent holding most of the backlog).
- **WARN** when line and agent totals differ, or a status other than New/Done appears.
