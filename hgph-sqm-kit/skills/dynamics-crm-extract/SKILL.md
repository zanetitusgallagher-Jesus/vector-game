---
name: dynamics-crm-extract
description: "This skill should be used when the user asks for \"weekly enrollment count\", \"CRM compliance\", \"payment status\", \"retention\", \"Dynamics 365 data\", or when the HGPH ManCom deck reaches a slide tagged \"Waiting · Dynamics 365\". It checks whether Dynamics 365 is connected through Composio and, when it is, reads enrollment, compliance, payment and retention data read-only."
metadata:
  version: "1.0.0"
---

# Dynamics 365 extractor (HGPH SQM) · waiting source

Status Dec 2026: **Needs IT setup**. The ManCom template has grey frames for these slides (`weekly-enrol`, `crm-ce`, `crm-retention`, `crm-pay-2627`, `crm-pay-2526`, `int-*`). They fill on their own once this extractor returns data.

## 1. Connection gate

`COMPOSIO_MANAGE_CONNECTIONS` with `{"name": "dynamics365", "action": "list"}`, looking for alias `anchored-dynamics` (org `luovaeducation`, region `crm5`).

- Not active: return `{"status": "NOT_CONNECTED"}`. The view keeps the grey frame and lists "Dynamics 365 · Needs IT setup" on the Sources slide. Never start OAuth in an unattended run.
- Active: continue.

## 2. Discover before reading (first run only)

Dynamics entity names differ per org. On the first connected run, list entities through `COMPOSIO_SEARCH_TOOLS` / the toolkit's list-entities tool and record the ones that hold enrollment records, payment plans and contact compliance in `references/entities.md` (create it) as a proposal for the next kit version. Read with OData `GET` only (`$select`, `$filter`, `$apply=groupby`), never `POST`, `PATCH` or `DELETE`.

## 3. Measures (as the template's AGENT notes define them)

| Slide | Measure |
|---|---|
| weekly-enrol | Enrollment records counted by Date Enrolled week (template note says Friday to Thursday; state which week you used), cycle to date, against target |
| crm-ce | CRM compliance: share of active family records with the required fields complete |
| crm-retention | Re-enrolled this cycle ÷ eligible last cycle |
| crm-pay-2627 / crm-pay-2526 | Payment status by plan for SY 2026-27 and 2025-26: paid, partial, overdue |

Return one JSON object per slide id with the numbers and a `checks` block (PASS / WARN / FAIL). If a measure cannot be mapped to a field with confidence, leave it null and say why; do not guess.
