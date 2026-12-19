---
name: sqm-sources
description: "This skill should be used when any HGPH SQM / QM skill needs the source registry: which connector reads which system, the fixed IDs (Aircall lines, Survicate questions, Callback Tracker sheet, template and reference artifacts), the Manila time rules, and which sources are live or waiting. Also use it when the user asks \"which QM sources are connected\", \"check the SQM sources\" or \"run a source health check\"."
metadata:
  version: "1.0.0"
---

# SQM source registry and health check

Single place for every fixed ID the SQM kit uses. Other skills read `references/sources.md` instead of repeating IDs.

## Rules that apply to every SQM skill

- **Read-only everywhere.** Extractors only list, get, search and query. The `hooks/` guard blocks writes to Aircall, Survicate, Dynamics, HappyFox and Zoho CRM. The only writes the kit makes are its own outputs: new Slides artifacts, the Google Slides copy in the QM Drive folder, and (only when the user names a project) the Supabase landing tables.
- **Time.** All periods are in Asia/Manila (UTC+8). Day = 00:00 to 23:59 local. Week = Monday to Sunday. The old ManCom used Friday to Thursday; say so in the notes when comparing with it.
- **Personal data.** Never show a caller phone number, email or parent name on a slide or in chat. Mask with `mask_number()` from the Aircall pipeline.
- **No invented numbers.** If a source fails, keep its slide or card and write "Data unavailable" with the reason in the speaker notes and in the run summary.
- **Secrets.** No API key is stored in this kit or in the repository. Every system is reached through a connector (Composio, Zoho CRM, Google Sheets); credentials live in those connections.

## Health check

When asked to check sources, or at the start of an unattended run:

1. `COMPOSIO_MANAGE_CONNECTIONS` with `action: "list"` for `aircall`, `survicate`, `dynamics365` and `happyfox`. Note each as `active` or missing.
2. Zoho CRM: one `executeCOQLQuery` counting today's leads (see `zoho-leads-extract`). 204 = connected, zero rows.
3. Callback Tracker: `get_values` on the tracker range (see `callback-tracker-extract`).
4. Report one line per source as **Live**, **Needs IT setup** (connector exists but not authorised) or **Not connected**. The ManCom "Sources in this report" slide uses these three labels.

Never start an OAuth flow during an unattended run; list what is missing in the summary instead.
