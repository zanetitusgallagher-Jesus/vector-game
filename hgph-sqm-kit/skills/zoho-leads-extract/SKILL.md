---
name: zoho-leads-extract
description: "This skill should be used when the user asks to \"pull Zoho leads\", \"leads by hub\", \"how many inquiries yesterday\", \"November inquiries\", \"lead conversion\", \"leads with no hub\", \"HS Intro attendance\", or when the HGPH Daily Pulse or ManCom deck needs inquiry data. It reads Zoho CRM Leads (read-only) with COQL and returns counts by day, hub and status, monthly totals, conversion and orientation attendance."
metadata:
  version: "1.0.0"
---

# Zoho CRM leads extractor (HGPH SQM)

Act as the Zoho **extractor**: read, count, validate. No commentary here; the view skills write the story. Zoho is read-only for this kit: use only `executeCOQLQuery`, `getRecords`, `searchRecords`, `getFields`, `getModules`. Never create, update, convert, tag or delete.

## Query rules (learned on this org)

- COQL leaves converted leads out unless asked. Always include `(Converted__s = true or Converted__s = false)`.
- Nest every condition in parentheses: `where ((A) and (B))`. Flat `and`/`or` chains fail.
- Times carry the Manila offset: `'2026-12-10T00:00:00+08:00'`. Use `>=` start and `<` next-day start.
- A 204 "Empty response" means zero rows, not an error.
- COQL returns at most 2,000 rows per query and 200 per page by default; use `group by` and `count(id)` instead of pulling rows.
- Field names: `Hub` (empty = "No hub"), `Lead_Status`, `Created_Time`, `Converted__s`, `VOH_Attendance_Date`, `In_Person_Orientation_Attendance_Date`. If a query fails on a field name, call `getFields` for Leads once and adapt.
- `Lead_Status` values as Zoho stores them (seen December 2026): `Raw Lead`, `Qualified Lead`, `Interested Lead`, `Under Review`, and null. Filter and match on these exact strings (for example `Lead_Status = 'Raw Lead'`); a filter on `'Raw'` or `'Qualified'` matches nothing and silently returns zero. Group by `Lead_Status` rather than filtering wherever you can, so a new or renamed value still shows up.
- For slides and output, shorten the stored value to its label: Raw Lead → Raw, Qualified Lead → Qualified, Interested Lead → Interested, Under Review → Under review, null → No status. Any other value (for example a Decided stage) is kept as Zoho spells it and reported in `checks.notes` as a new status, never dropped or merged.

## Queries

Replace `<S>` and `<E>` with start and end (exclusive) timestamps.

1. **Leads by hub and status** (day, week or month):
   `select Hub, Lead_Status, count(id) from Leads where ((Converted__s = true or Converted__s = false) and (Created_Time >= '<S>' and Created_Time < '<E>')) group by Hub, Lead_Status`
2. **Converted in a period** (monthly conversion): same filter, `group by Converted__s`.
3. **Month to date**: query 1 with `<S>` = first of the month.
4. **Year by month** (ManCom YTD chart): one query 2 per month, January to the last full month.
5. **HS Intro attended**: `select count(id) from Leads where ((VOH_Attendance_Date between '<s>' and '<e>') or (In_Person_Orientation_Attendance_Date between '<s>' and '<e>'))` with dates as `yyyy-MM-dd`.

6. **Breakdowns the QM dashboard already runs** (all time, `group by X, Converted__s limit 200`): `Owner`, `Lead_Source`, `Brands` (a lead can carry several brand tags, so brand totals exceed lead totals). Add the created-time filter when a period is wanted.

## Output

Return one JSON object (keep it in the conversation or the workbench; do not paste raw rows):

```json
{"period": "2026-12-18", "total": 49,
 "by_hub": {"HG Main": {"Raw": 8, "Qualified": 7, "Interested": 1}, "No hub": {"Raw": 24}, "Imus": {"Qualified": 3, "Interested": 1}},
 "no_hub": 24, "no_hub_pct": 49.0,
 "mtd": {"total": 524, "by_group": {"HG Main": 264, "No hub": 195, "Regional": 65}},
 "comparison": {"period": "2026-12-11", "total": 43, "by_hub": {}},
 "checks": {"status": "PASS", "notes": []}}
```

Groups: **HG Main**, **No hub** (Hub empty or null), **Regional** (every other hub: Alabang, Bacolod, Baguio, Cebu, Davao, Gensan, Imus, QC and any new hub).

## Checks

- **FAIL**: a query errored twice. Report the error; the view shows "Data unavailable".
- **WARN**: a status outside the five known values, a new hub name, or a total that moved more than 50% from the comparison period. List each in one line.
- Lags: a month's conversion rises as leads mature. Label the current and last month's conversion as "so far".
