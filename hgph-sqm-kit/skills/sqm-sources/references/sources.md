# HGPH SQM source registry (v1.0, Dec 2026)

## Systems

| Source | Reached through | Account / id | Status Dec 2026 | Feeds |
|---|---|---|---|---|
| Aircall | Composio `aircall` toolkit, `COMPOSIO_REMOTE_WORKBENCH` | company Luova Education Group FZ LLC | Live | Pulse calls, ManCom calls, callbacks, answer rate |
| Zoho CRM | Zoho CRM connector, `executeCOQLQuery` | AnchorEd org | Live | Leads by hub and status, YTD inquiries, conversion, HS Intro |
| Callback Tracker | Google Sheets connector, `get_values` | Sheet `1uNu_Y2gICq-8h6Ka-zuKG57Gwt32jX0k8Zpk2c1CfAI`, tab `New Mancom Report`, range `B1:I40` | Live (no history kept) | Open callbacks per line and agent |
| Survicate | Composio `survicate` toolkit (alias `anchored-survicate`) | | Live | CSAT QM 5.0, NPS |
| Dynamics 365 | Composio `dynamics365` (alias `anchored-dynamics`), org `luovaeducation`, region `crm5` | | Needs IT setup | Weekly enrollment, CRM compliance, payment status, retention |
| HappyFox | Composio `happyfox` (when added) | | Not connected | HappyFox SLA and productivity, Records aging |

## Aircall lines

The source of truth is `skills/aircall-setup/references/line-map.md`. In short: Main Number 406500 (front door, IVR); Opt 1 Inquiries 431056 and Opt 2 Enrollment 431062 (admissions); Opt 3 Billing 431055, Opt 4 Records 431058, Opt 5 HG Enrolled 431061 (service). Excluded: VCIS 431057, Learning Plus 431060, HP Hotline 431063, Testing 431059, US 608248.

## Survicate questions (overall rating, 1 to 5)

| Function | Question id |
|---|---|
| Testing consultation | 3340477 |
| HS Connect coaching | 3290249 |
| In-person open house | 3310683 |
| Virtual open house | 3310664 |
| Year-end experience | 2856439 |
| Student online class | 2582813 |
| Workshops | 3398636 |
| Orientation | 3310626 |
| Onboarding support | 2830634 |
| Re-enrollment | 2900878 |
| NPS · re-enrollment | 3541213 |
| NPS · year-end | 3541258 |

The surveys show `archived` in Survicate but may still collect. If new survey ids appear for these functions, use them and say so in the notes.

## Artifacts

| What | Slug | Link |
|---|---|---|
| ManCom full template (QM 8.4) | 176733bb-31eb-4fcd-87ed-f0b3f21d8347 | https://claude.ai/artifact/3tcgoq8ayZKZBJ5k6dUid4 |
| ManCom reference deck, 7 Dec 2026 | f34637ef-6d07-4e63-997a-851f6cfb74cc | https://claude.ai/artifact/X3MQ8HvEXBM18Hcph838yZ |
| Daily Pulse reference, 11 Dec 2026 | 1137ec89-026f-41c7-a6ea-885b20d8d08f | https://claude.ai/artifact/38KZh7pqvopRv2Gfj17oNe |
| AnchorEd design system | | https://claude.ai/artifact/R4oYRdqVEW9KPTu6aDspFn |
| AnchorEd QM dashboard (Data) | d9c7d9d7-a006-41fa-bd50-f486554e6e3a | https://claude.ai/artifact/TtmKbNU5nTVSEWef85famF |

Assets in the reference ManCom deck (copy with `copy_asset` from f34637ef-…): hero `1e086679dfc416d2d7bf225d40130503`, logo `7279649714ac2cd48b83c96a7bd74527`, reversed logo `5a2b42ff536fcd98b306af48adc29685`. Prefer the template's own `/_blob/` references when cloning the template.

## Drive folders

- `AnchorEd QM / Daily decks`: Google Slides copy of each Daily Pulse
- `AnchorEd QM / ManCom decks`: Google Slides copy of each ManCom deck

Create a folder only if it is missing.

## Thresholds used in flags

| Measure | Flag when |
|---|---|
| Admissions answer rate (Opt 1+2, in hours) | under 80% |
| Any option line answer rate | under 80% with 5 or more in-hours calls |
| Lost share at the main number | over 15%, or up more than 5 points on the comparison period |
| Leads with no hub | over 25% of the day's or month's leads |
| Open callbacks on one line | over 50% of all open callbacks |
| One agent's open callbacks | over 50% of all open callbacks |
| CSAT by function | under 4.5 (2026 Big Rocks target) |
| CSAT ratings | none in the last 7 days |
| NPS | show only with 30 or more responses |
| Small base | under 30 calls or 10 ratings: say so instead of drawing a conclusion |

## AnchorEd QM dashboard datasets (live queries to reuse)

The Data artifact `d9c7d9d7-…` (AnchorEd QM · Leads, calls & CSAT) already runs these queries successfully. Read one with `db_get datasets/<id>` when an extractor needs the exact working query.

| Dataset id | Source | What |
|---|---|---|
| `aircall_calls` | Aircall via Composio workbench | Last 4 Monday–Sunday weeks: weekly admissions answer rate, waits, lost at main, callback rate, outbound; per-line totals; misses by hour |
| `leads_status`, `leads_hub`, `leads_owner`, `leads_source`, `leads_brand` | Zoho CRM COQL | All leads grouped by status, hub, owner, source, brand tag, each by `Converted__s` |
| `leads_monthly` | Zoho CRM COQL | New leads per month, last 12 months, converted or not |
| `deals_count`, `tasks_status` | Zoho CRM COQL | Deals logged; tasks by status |
| `survicate_csat` | Survicate via Composio workbench | Ten functions, YTD and last 3 months, last response per survey |

The kit's extractors use the same calls, so the dashboard, the Pulse and the ManCom deck agree. The dashboard refreshes when opened; the kit does not write to it.
