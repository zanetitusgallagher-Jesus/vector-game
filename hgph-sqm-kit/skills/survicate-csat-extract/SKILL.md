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
3. Run (`today` = the last local day to include):
   ```python
   s = csat_summary(run_composio_tool, today="2026-12-06")
   print(json.dumps(s, separators=(",", ":"))[:4000])
   ```
   The script reads year to date, the last three months (current month partial) and the last 7 days for the ten functions, four requests at a time on the `anchored-survicate` account, waiting out rate limits. Dates get `T00:00:00+08:00` (Survicate needs full timestamps with offset). It takes each survey's last response date from the survey list, so "no ratings since" costs two requests, not a search. These are the same calls as the AnchorEd QM dashboard's `survicate_csat` dataset.
4. Scores use `data.average.score` (1 to 5) and `answered_count`; NPS uses `data.score`.

## Output

```json
{"window": {"from": "2026-01-01", "to": "2026-12-06", "ytd": 4.50, "ytd_n": 1883, "last7_n": 0,
            "last_response": "2026-11-28T…", "last_full_month": "2026-11"},
 "functions": [{"function": "Re-enrollment", "ytd": 4.04, "ytd_n": 276, "last_month": null,
                "last_month_n": 0, "below_target": true, "last_response": "…"}],
 "months": [{"month": "2026-10", "score": 4.52, "n": 277, "partial": false}],
 "nps": {"re-enrollment": {"score": null, "n": 8}},
 "checks": {"status": "WARN", "notes": ["No ratings in the last 7 days (last response 2026-11-28); …"]}}
```

## Definitions

- Overall CSAT = average of the ten function questions, weighted by `answered_count`. It is AnchorEd's own composite and will not match the old deck's figures exactly; say so in notes.
- Below target: under 4.5 (2026 Big Rocks).
- NPS is reported only with 30 or more responses in the period.
- **WARN** when there are no ratings in the last 7 days (collection may be switched off), or a function has fewer than 10 ratings in the period (small base).
