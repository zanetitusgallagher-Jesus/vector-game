# HGPH Aircall line map

Confirmed against the live Aircall account (Luova Education Group FZ LLC, 11 lines, 26 users) on 7 Dec 2026. Line time zone in Aircall: Asia/Singapore (UTC+8, same offset as Manila).

## How HGPH calls flow

Callers dial the **HGPH Main Number** and hear an IVR menu. Each option routes to its own Aircall line, and the call is logged on that option line. Calls that hang up before choosing an option stay on the Main Number with a reason such as `abandoned_in_classic` or `abandoned_in_ivr`; which option they wanted is unknown.

Recorded messages a caller hears (Dec 2026 data): the Main Number welcome runs about 33 s before the menu starts, and callers choose an option at about 50 s. Opt. 1 Inquiries, Opt. 4 Records and Opt. 5 HG Enrolled then play their own welcome recording (fastest answers about 44 s, 31 s and 29 s after the menu); Opt. 2 Enrollment and Opt. 3 Billing do not (fastest answers 9–17 s).

Agents cover each other's lines (Records staff answer Inquiries; admissions officers answer HG Enrolled), so scope is always set by **line**, never by team or agent.

## In scope (HGPH)

| Number id | Line | Group | Used for |
|---|---|---|---|
| 406500 | HGPH Main Number | front_door | Callers lost before routing |
| 431056 | Opt. 1 - Inquiries | admissions | Admissions headline KPIs |
| 431062 | Opt. 2 - Enrollment | admissions | Admissions headline KPIs |
| 431055 | Opt. 3 - Billing | service | Per-line row |
| 431058 | Opt. 4 - Records | service | Per-line row |
| 431061 | Opt. 5 - HG Enrolled | service | Per-line row |

## Out of scope

| Number id | Line | Reason |
|---|---|---|
| 431057 | VCIS | Separate school |
| 431060 | Learning Plus PH | Separate business |
| 431063 | HP Hotline | Not an HGPH admissions or service line |
| 431059 | Testing Line | Internal testing |
| 608248 | US NUMBER | Not HGPH |

## Teams (for reference only)

| Team id | Team | Note |
|---|---|---|
| 78228 | Opt. 1 and 2 - Inquiries and Enrollment | Admissions officers |
| 78227 | Opt. 4 - Records | Records staff |
| 83265 | Learning Plus | Out of scope |

Baseline, week of 30 Nov–6 Dec 2026: 141 calls company-wide; HGPH Main Number 20 inbound, 0 answered, 15 lost before routing.
