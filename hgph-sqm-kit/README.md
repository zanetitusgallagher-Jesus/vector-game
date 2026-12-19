# hgph-sqm-kit

The HGPH Quality Management (SQM) extraction agent kit. One plugin that reads every QM source read-only, checks the data, and builds two views:

1. **Daily Pulse**: every weekday morning, a 5-slide deck on yesterday's calls, leads and open callbacks, plus a short summary pushed to your phone and email.
2. **ManCom deck**: every Monday, the full QM 8.4 ManCom deck built from the template, with Auto slides refreshed, Fill-in slides left for the team, and Waiting slides filled once their source is connected.

It extends the `hgph-aircall` plugin (0.2.0): its three Aircall skills are included unchanged.

## What is in the kit

| Kind | Name | Status | Purpose |
|---|---|---|---|
| Agent | `sqm-extraction-agent` | new | Runs the pipeline end to end in mode `pulse`, `mancom` or `extract` |
| Skill | `sqm-sources` | new | Source registry (all fixed ids), shared rules, source health check |
| Skill | `aircall-setup` | from hgph-aircall | Connect Aircall, check the HGPH line map |
| Skill | `aircall-extract` | from hgph-aircall | Extract calls, data contract, quality gate (`aircall_pipeline.py`) |
| Skill | `aircall-qm-metrics` | from hgph-aircall | Admissions, front door and per-line KPIs |
| Skill | `zoho-leads-extract` | new | Leads by day, hub, status; monthly, conversion, HS Intro |
| Skill | `callback-tracker-extract` | new | Open callbacks per line and agent from the SUP 1.0 tracker |
| Skill | `survicate-csat-extract` | new | CSAT QM 5.0 by function, NPS (`survicate_csat.py`) |
| Skill | `dynamics-crm-extract` | new, waiting | Enrollment, CRM compliance, payments, once Dynamics 365 is connected |
| Skill | `happyfox-extract` | new, waiting | Ticket SLA, productivity and Records aging, once HappyFox is connected |
| Skill | `sqm-daily-pulse` | new | View 1: the Daily Pulse |
| Skill | `sqm-mancom-deck` | new | View 2: the ManCom deck from the QM 8.4 template |
| Hook | `sqm_read_only.sh` | extended | Blocks writes to Aircall, Survicate, Dynamics, HappyFox, Zoho CRM and the Callback Tracker |
| Routines | `routines/*.prompt.md` | new | Prompts and schedules for the two scheduled tasks |

## Sources

| Source | Through | Status (Dec 2026) |
|---|---|---|
| Aircall | Composio | Live |
| Zoho CRM | Zoho CRM connector | Live |
| Callback Tracker (Google Sheet) | Google Sheets connector | Live |
| Survicate | Composio | Live |
| Dynamics 365 | Composio | Needs IT setup |
| HappyFox | Composio or HappyFox API | Not connected |

The extractors use the same queries as the **AnchorEd QM · Leads, calls & CSAT** dashboard, so the dashboard, the Pulse and ManCom agree. The full registry, with every id, is in `skills/sqm-sources/references/sources.md`.

## No API keys in this repository

Every system is reached through a connector, and credentials live in those connections, never in this kit, in chat or in GitHub. To add Dynamics 365 or HappyFox, connect it in Composio (ask Claude "connect Dynamics 365 in Composio" and sign in with the link). The `wait` slides fill on their own from the next run.

## Install and schedule

1. Upload the `hgph-sqm-kit` folder as a plugin in claude.ai (as `hgph-aircall` was) and turn off the old `hgph-aircall` plugin, which this kit replaces.
2. Check the connectors: Composio (with `aircall` and `survicate` active), Zoho CRM, Google Sheets, Google Drive, Google Slides.
3. Create or update the two scheduled tasks with the prompts in `routines/`: Daily Pulse at 06:57 Manila on weekdays, ManCom at 06:13 Manila on Mondays.

## Use it by hand

- "Send the pulse" / "Daily pulse for yesterday"
- "Build this week's ManCom deck"
- "Run the SQM agent in extract mode for last week"
- "Which QM sources are connected?"

## Rules the kit keeps

- Read-only on every source; the only writes are the new decks and their Google Slides copies.
- Manila time; weeks run Monday to Sunday.
- No phone numbers or parent names in any output; agents by first name only, for a fixable pattern.
- No tables on slides: bars, stat cards and bar lists in the AnchorEd look.
- No invented numbers: a failed source shows "Data unavailable" with the reason.

## Tests

```bash
bash tests/test_read_only_guard.sh
```

Checks that reads pass, writes to each QM source are blocked, and the kit's workbench scripts load.

## Changelog

- 1.0.0: kit created from hgph-aircall 0.2.0. Added the agent, the source registry, Zoho, Callback Tracker, Survicate, Dynamics 365 and HappyFox extractors, the Daily Pulse and ManCom views, the extended read-only guard and the routine prompts.
- 1.0.1: Zoho skill uses the lead statuses as Zoho stores them (Raw Lead, Qualified Lead, Interested Lead, Under Review, null) and flags any new status instead of dropping it.
