# HGPH admissions call KPI definitions

Three layers: **admissions** (Opt. 1 Inquiries + Opt. 2 Enrollment) is the headline; the **front door** (HGPH Main Number) measures callers lost before routing; **by line** gives the same KPIs for each option line, including Billing, Records and HG Enrolled.

All KPIs use finished calls (`status = done`) on in-scope admissions lines, in Asia/Manila time. "In hours" means the call did not hit Aircall's closed-hours rule (`missed_call_reason ≠ out_of_opening_hours`), so opening hours are whatever is configured on each Aircall line.

## Inbound

| KPI | Formula | Notes |
|---|---|---|
| Inbound offered | all inbound calls | Includes out-of-hours. |
| Inbound in hours | offered − out_of_opening_hours | Denominator for answer rate. |
| Answer rate | answered ÷ inbound in hours | |
| Adjusted answer rate | answered ÷ (inbound in hours − short_abandoned) | Removes callers who hung up within Aircall's short-abandon threshold. |
| Queue wait after the menu | mean queue_wait_sec over answered | queue_wait = answered_at − (started_at + routed_sec), i.e. from the moment the caller leaves the Main Number menu. For direct dials (no menu data) it falls back to ring_wait. Also median, p90 and minimum ("fastest answer"). |
| Service level | answered with queue_wait ≤ SLA ÷ (inbound in hours − short_abandoned) | Default SLA 20 s. On lines that play their own recorded welcome after the menu (Opt. 1 Inquiries ≈44 s, Opt. 4 Records ≈31 s, Opt. 5 HG Enrolled ≈29 s, estimated from the fastest answers in Dec 2026), the recording counts as wait, so a 20 s target cannot be met there until the recording is shortened. |
| Time to reach a person | mean ring_wait_sec over answered | ring_wait = answered_at − started_at: the caller's full experience, including the Main Number welcome (~33 s), the menu, any line welcome and the queue. Also p90. |
| Routed via menu | answered calls with menu timings ÷ answered | The rest are direct dials to the option line. |
| Avg inbound talk time | mean talk_sec over answered | No wrap-up time is available from the API, so this is talk time, not full handle time. |
| Missed in hours | inbound in hours, not answered | By reason: `abandoned`, `abandoned_in_classic`, `short_abandoned`, `abandoned_in_ivr`, `no_available_agent`, `agents_did_not_answer`. |
| Voicemails left | inbound with a voicemail | |

## Callbacks

Unit = **unique missed caller**, not missed call: a parent who rings three times and is missed three times is one callback episode, anchored on their first missed in-hours call in the period.

| KPI | Formula |
|---|---|
| Callback eligible callers | unique non-anonymous missed callers whose anchor is at least the callback window before the period end, or who were already reached |
| Callback pending | callers missed inside the final window hours of the period and not yet reached; excluded from rates and carried into the next period's review |
| Callback attempt rate | eligible callers with any outbound call to the same number within the window ÷ eligible |
| Recovered rate | eligible callers with any answered contact (answered outbound, or their own later inbound answered) within the window ÷ eligible |
| Callback lag (median) | hours from anchor to first outbound attempt, for attempted callers |
| Unreturned callers | eligible, not recovered within the window, and no outbound attempt at all in the period |
| Anonymous missed calls | missed in-hours calls with hidden numbers; cannot be called back and are reported separately |

Callbacks and later contacts are searched across **all HGPH lines**, so a callback made from the Main Number or another option line still counts. Matching is on the normalized external number (digits and `+`). A callback placed from a non-admissions line, or from a personal phone, is not visible, so callback rates are a floor.

## Front door (HGPH Main Number)

| Measure | Formula |
|---|---|
| Inbound to Main Number | all inbound on the Main Number. Calls that choose an option are logged on the option line, not here. |
| Lost before routing | missed inbound with reason `abandoned_in_classic`, `abandoned_in_ivr`, `short_abandoned` or `abandoned` |
| Lost share of HGPH demand | lost before routing ÷ (lost before routing + in-hours inbound on all option lines) | A share of all Main Number in-hours calls would always be ~100%, because routed calls are logged on the option lines. |
| Where they hung up | `abandoned_in_classic` → during the welcome message; `abandoned_in_ivr` → at the menu without choosing; `short_abandoned` → within seconds | Mapping checked on Dec 2026 data: every `abandoned_in_classic` call ended before the ~33 s mark at which the menu starts. |
| Welcome length | median menu_start_sec across routed calls | Seconds from pick-up to the start of the menu. |
| Unique callers lost | distinct non-anonymous numbers among lost calls |
| Lost callers reached | unique lost callers with any answered contact on any HGPH line within the callback window ÷ eligible (same eligibility rule as callbacks) |

The front door is not part of the admissions answer rate: a caller lost on the menu never said what they wanted.

## Outbound

| KPI | Formula |
|---|---|
| Outbound attempts | all outbound calls |
| Connect rate | outbound with answered_at ÷ attempts |
| Avg outbound talk | mean talk_sec over connected outbound |

## Breakdowns

- **By agent:** inbound answered, mean queue wait on their answered calls, outbound attempts and connects, total talk minutes. Missed calls have no agent and are not attributed.
- **Daily:** offered, in hours, answered, missed in hours, answer rate, outbound.
- **Hourly (weekday × hour):** inbound offered and missed in hours; use it to find staffing gaps.

## Known limits

- Aircall's list endpoint returns about 6 months of history and at most 10,000 calls per query window; the extractor windows by period to stay inside this.
- Teams are attached only to answered inbound calls, which is why scope is set by line and agents are never inferred for missed calls.
- Internal calls between agents are not returned.
