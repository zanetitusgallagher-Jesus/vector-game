---
name: aircall-qm-metrics
description: "This skill should be used when the user asks for \"Aircall KPIs\", \"call metrics for the QM report\", \"admissions answer rate\", \"missed calls last week\", \"callback rate\", \"speed of answer\", \"queue wait\", \"call stats for the ManCom deck\", \"unreturned missed calls\", \"IVR drop-offs\", \"main number hang-ups\", or \"agent call performance\" for HGPH. It computes the HGPH QM call KPIs (admissions headline, Main Number front door, one row per line) from data that passed the Aircall quality gate.\n"
metadata:
  version: "0.2.0"
---

# HGPH admissions call KPIs

Act as the **analyst** step for Aircall data in the HGPH QM pipeline. Compute KPIs only from data that passed the quality gate (`PASS` or `WARN`). Never compute them from a `FAIL` extraction.

## Inputs

- Rows from `aircall-extract` in the same Composio workbench session (preferred), or a contract CSV the user attaches, or rows in the QM Supabase table when one exists.
- Parameters, with defaults: service-level threshold 20 s, callback window 24 h, timezone Asia/Manila. Use the user's values when they give them and state the values used in the output.

If no extraction exists yet for the period, run `aircall-extract` first.

## Workflow

1. **Compute** with the pipeline functions already loaded in the workbench:
   ```python
   hm = hgph_metrics(rows, W_END, sla_seconds=20, callback_hours=24, tz="Asia/Manila")
   report = render_hgph_report(hm, gate, f"{start_date} to {end_date}")
   ```
   `hm["admissions"]` is the headline (Opt. 1 + Opt. 2, with callbacks counted from any HGPH line), `hm["front_door"]` covers callers who hung up on the Main Number before reaching an option line, and `hm["by_line"]` has one KPI row per option line. For an attached CSV, run the script locally instead: `python3 <extract-skill>/scripts/aircall_pipeline.py` accepts raw call JSON; for a contract CSV, import the module and use `read_csv()` then `hgph_metrics()`. The script lives in the `aircall-extract` skill's `scripts/` folder.
2. **Save** `aircall_metrics_<period>.json` and `aircall_report_<period>.md` next to the extraction outputs and upload both with `upload_local_file`.
3. **Reply** in this order, briefly:
   - Headline line for admissions: offered in hours, answer rate, service level, callback attempt rate, unreturned callers; then one line for the front door: callers lost before routing and the share later reached.
   - The headline KPI table from the report.
   - Up to three findings that need action, each tied to a number (for example the worst day or hour block for missed calls, an agent whose queue wait is far above the team, a line whose recorded welcome adds most of the wait, the share of missed calls that are out-of-hours). Only state what the numbers show; flag a small base (<30 calls) instead of drawing conclusions from it.
   - Data quality notes from the gate, when any.
   - The download link.
4. **Comparisons.** When the user asks for week-on-week, compute the prior period the same way (same lines, same parameters) and show deltas in percentage points for rates and in % for volumes.
5. **ManCom deck.** When the numbers are for the ManCom deck, keep to the headline table, the daily trend and the top finding; one slide's worth. Build slides only when asked, using the session's Slides type.

## Unreturned missed callers

`hm["admissions"]["unreturned_list"]` holds missed callers with no callback attempt in the period (numbers masked). Share it only with the count and line, and only when the user asks for follow-up lists. Never unmask numbers in the reply; the full numbers are in the extraction CSV for the admissions team.

## Definitions

Exact formulas, denominators and edge cases: `references/kpi-definitions.md`. Use those definitions verbatim when the user asks how a number was calculated, and do not substitute other industry definitions.
