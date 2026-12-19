---
name: happyfox-extract
description: "This skill should be used when the user asks for \"HappyFox SLA\", \"ticket productivity\", \"unresolved tickets\", \"Records aging\", \"helpdesk CSAT\", or when the HGPH ManCom deck reaches a slide tagged \"Waiting · HappyFox\". It checks whether HappyFox is connected and, when it is, reads ticket volumes, SLA and aging per team read-only."
metadata:
  version: "1.0.0"
---

# HappyFox extractor (HGPH SQM) · waiting source

Status Dec 2026: **Not connected**. The template's `hf-*` (one per team) and `rec-*` (Records) slides are grey frames until this extractor returns data.

## 1. Connection gate

`COMPOSIO_MANAGE_CONNECTIONS` with `{"name": "happyfox", "action": "list"}`. Not active: return `{"status": "NOT_CONNECTED"}` and stop. If Composio has no HappyFox toolkit, the alternative is a HappyFox API key saved as a network secret for the HappyFox host (never in this repository or in chat); say so in the run summary as the setup step.

## 2. Read (GET only)

- Tickets created and resolved per team per week, year to date (template: "Tabular View" report).
- SLA met share per team (template: "SLA Performance" report).
- Unresolved tickets by age band: 0-2, 3-6, 7-14, 15-30, 31-60, 61-90 days.
- Records team: tickets by type (admission requirements, transcript, VCS, TMA, VCIS, WCFS) and by status group, with the same age bands.

## 3. Slide map

Each `hf-<team>` slide in the template carries its team filter in the aside ("AGENT: Filter team = Billing"). Read the filter from the slide, not from a list here, so new teams in the template work without a kit change. Return `{"<slide-id>": {"received": n, "resolved": n, "sla_met_pct": x, "weekly": [...]}, ...}` with a `checks` block.
