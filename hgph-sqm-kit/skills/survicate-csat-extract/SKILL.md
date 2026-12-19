---
name: survicate-csat-extract
description: "This skill should be used when the user asks for \"CSAT\", \"Survicate results\", \"QM 5.0\", \"NPS\", \"customer satisfaction by function\", \"re-enrollment CSAT\", or when the HGPH ManCom deck needs satisfaction data. It reads Survicate (read-only, through Composio) and returns CSAT per function for the year, last month and month to date, the overall weighted score and NPS."
metadata:
  version: "1.0.0"
---

# Survicate CSAT extractor (HGPH SQM)

Read-only. Survicate is reached through Composio (connection alias `anchored-survicate`). Use only `SURVICATE_*GET*` / `LIST` tools.

## Workflow

1. Confirm the `survicate` connection is active (`COMPOSIO_MANAGE_CONNECTIONS`, `action: "list"`). If not, return FAIL with "Survicate not connected"; do not start OAuth in an unattended run.
2. Send `scripts/survicate_csat.py` unchanged as the first `COMPOSIO_REMOTE_WORKBENCH` cell. It defines `QUESTIONS`, `NPS_QUESTIONS`, `period_scores()` and `csat_summary()`.
3. Run:
   ```python
   s = csat_summary(run_composio_tool, year_start="2026-01-01", last_month=("2026-11-01","2026-12-01"),
                    prior_month=("2026-10-01","2026-11-01"), mtd_start="2026-12-01", today="2026-12-07")
   print(json.dumps(s)[:3000])
   ```
   Dates are local; the script adds `T00:00:00+08:00` (Survicate needs full timestamps with offset). The end date is exclusive.
4. The script uses `data.average.score` (1 to 5) and `answered_count` per question; NPS uses `data.score`.

## Output

`csat_summary` returns:

```json
{"ytd": {"overall": 4.50, "ratings": 1883, "by_function": {"Re-enrollment": {"score": 4.04, "n": 276}}},
 "last_month": {"overall": 4.54, "ratings": 206, "by_function": {}},
 "prior_month": {"overall": 4.52, "ratings": 277},
 "mtd": {"ratings": 0}, "last_rating_date": "2026-11-28",
 "nps": {"re-enrollment": {"score": null, "n": 8}},
 "checks": {"status": "WARN", "notes": ["No ratings in the last 7 days"]}}
```

## Definitions

- Overall CSAT = average of the ten function questions, weighted by `answered_count`. It is AnchorEd's own composite and will not match the old deck's figures exactly; say so in notes.
- Below target: under 4.5 (2026 Big Rocks).
- NPS is reported only with 30 or more responses in the period.
- **WARN** when there are no ratings in the last 7 days (collection may be switched off), or a function has fewer than 10 ratings in the period (small base).
