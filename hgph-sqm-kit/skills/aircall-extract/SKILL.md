---
name: aircall-extract
description: "This skill should be used when the user asks to \"pull Aircall data\", \"extract Aircall calls\", \"get last week's admissions calls\", \"refresh the Aircall data for the QM report\", \"export Aircall call logs\", \"land Aircall data in Supabase\", or when the HGPH QM / SQM pipeline or ManCom deck needs call data. It extracts calls on the six HGPH Aircall lines through Composio (read-only), normalizes them to the HGPH data contract, and runs the data quality gate.\n"
metadata:
  version: "0.2.0"
---

# Aircall extractor (HGPH QM pipeline)

Act as the Aircall **extractor** in the HGPH QM pipeline: extract, validate, and land data. Do not analyse or write commentary here; KPI work belongs to the `aircall-qm-metrics` skill. Aircall is read-only: use only list/get/search reads.

## Inputs

| Input | Default |
|---|---|
| Period | Last complete Monday–Sunday week in Asia/Manila time (`previous_week()`) |
| Line scope | All six HGPH lines from `HGPH_LINES` (Main Number, Inquiries, Enrollment, Billing, Records, HG Enrolled), each tagged with its group in `line_group`. Narrow only when the user asks. |
| Prior-period call count | Use when known (enables the volume check) |
| Landing | CSV + quality report via a Composio download link; Supabase only when the user names a project |

State the period and line scope in one line at the top of the reply before extracting. Ask only if the period is ambiguous ("last month" with no year is fine to assume the latest complete month).

## Workflow

1. **Connection.** Confirm the `aircall` toolkit is active in Composio (see `aircall-setup` step 1). Reuse one Composio session id for the whole run. The line map lives in `../aircall-setup/references/line-map.md`.
2. **Load the pipeline.** Read `scripts/aircall_pipeline.py` from this skill's folder and send its full contents, unchanged, as the first `COMPOSIO_REMOTE_WORKBENCH` cell. It defines `HGPH_LINES`, `previous_week`, `window_for`, `fetch_calls`, `normalize`, `quality_gate`, `write_csv`, `hgph_metrics`, `render_hgph_report` and helpers. Never paste it into the conversation.
3. **Window.** In the next cell: `start_date, end_date = previous_week()` (or the requested dates), then `W_START, W_END = window_for(start_date, end_date, "Asia/Manila")`.
4. **Check the response shape** once with a 1-item read: `run_composio_tool("AIRCALL_LIST_CALLS", {"from": W_START, "to": W_END, "per_page": 1})`. Expected (verified Dec 2026): `data.calls`, `data.has_more` and `data.meta.total`. Name the window variables `W_START` / `W_END`: short names like `e` get overwritten in the workbench. If the shape differs, adapt `_find_calls` before continuing.
5. **Fetch** with checkpointing, repeating the cell until `state["complete"]` is True:
   ```python
   ck = f"/mnt/files/aircall/{start_date}_{end_date}/state.json"
   import os; os.makedirs(os.path.dirname(ck), exist_ok=True)
   calls, state = fetch_calls(run_composio_tool, W_START, W_END, checkpoint_path=ck)
   print(len(calls), state["complete"], state.get("last_error"))
   ```
   `fetch_calls` pages by explicit page number with `fetch_call_timeline: true` on every request. Never follow Aircall's `next_cursor`/`next_page_link`: those links drop the timeline flag, and menu timings silently disappear after page 1 (the `ivr_timing_coverage` check catches this). Checkpoints under `/mnt/files` do not always survive a workbench restart; if the file is gone, refetch. HGPH volume is low (about 140 calls a week company-wide in Dec 2026, so 3 pages). Aircall allows about 60 API requests per minute per company; `fetch_calls` throttles to 50/min and stops before the 180-second cell limit. If `last_error` reports a 429, wait a minute and rerun the same cell; it resumes from the checkpoint. Calls are listed for the whole company and filtered to the admissions lines locally, because the search tool's phone-number filter matches the **caller's** number, not the Aircall line.
6. **Normalize and gate:**
   ```python
   rows = normalize(calls, W_START, W_END, "Asia/Manila")   # all HGPH lines, tagged with line_group
   gate = quality_gate(rows, len(calls), W_START, W_END, state["complete"], "Asia/Manila",
                       prior_period_count=PRIOR or None,
                       fetched_number_ids={(c.get("number") or {}).get("id") for c in calls})
   ```
7. **Write outputs** under `/mnt/files/aircall/<period>/`: `aircall_calls_<start>_to_<end>.csv` (via `write_csv`) and `aircall_quality_gate_<start>_to_<end>.json`. Call `upload_local_file` on both and give the user the download link.
8. **Gate outcome.**
   - `FAIL`: stop. Report each failed check in plain words and what to do (usually: rerun to finish pagination, or fix the line scope). Do not hand data to metrics.
   - `WARN`: continue, and list every warning in two lines or fewer each.
   - `PASS`: continue.
9. **Reply** with: period, lines, call count, gate result, warnings, download link. Offer the QM metrics as the next step.

## Landing in Supabase (only when asked)

No dedicated QM/SQM Supabase project existed when this plugin was written. When the user names a project, use the DDL and upsert pattern in `references/data-contract.md`. Show the target project and table and the row count, and get a clear yes before the first write. Batch upserts of at most 500 rows on `call_id`. Never create a new Supabase project from this skill.

## Conversation intelligence (opt-in)

When the user asks for call quality signals (transcripts, summaries, sentiment, topics, predicted CSAT, evaluations), read them per call with `GET` requests to `https://api.aircall.io/v1/calls/{id}/transcription`, `/summary`, `/sentiments`, `/topics`, `/predicted_csat`, `/evaluations` through `proxy_execute`. Use absolute endpoints (`https://api.aircall.io/v1/calls/{id}/summary`); relative paths return 404 through Composio. These cost one request per endpoint per call against the 60/min limit, so propose a sample (for example 30 answered calls stratified by agent) before running the full set. Treat transcripts as personal data: keep them in the workbench output, do not paste them into the reply.

## Data handling

- Caller numbers (`external_number`) are personal data. Keep them in the CSV for callback matching and CRM joins; never show them unmasked in replies (use `mask_number`).
- Recording and voicemail URLs expire within 1–3 hours and are deliberately not stored.
- Field definitions, types and the Supabase DDL: `references/data-contract.md`.
