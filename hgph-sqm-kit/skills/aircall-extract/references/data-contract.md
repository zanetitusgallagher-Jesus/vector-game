# HGPH Aircall data contract (v1.2)

One row per Aircall call on an HGPH line (see `../../aircall-setup/references/line-map.md`). Produced by `normalize()` in `scripts/aircall_pipeline.py`. Internal agent-to-agent calls are not returned by Aircall and never appear.

## Fields

| Field | Type | Definition |
|---|---|---|
| call_id | bigint | Aircall call id. Primary key. |
| call_uuid | text | Provider call id (`sid`). |
| direction | text | `inbound` or `outbound`. |
| status | text | `initial`, `answered` or `done`. Only `done` rows feed metrics. |
| started_at_utc / answered_at_utc / ended_at_utc | timestamptz | From Aircall UNIX timestamps. `answered_at` is empty for missed inbound and unanswered outbound calls. |
| started_at_local, local_date, local_weekday, local_hour | text / date / text / int | Asia/Manila (UTC+8) unless another tz is passed. |
| answered | bool | `answered_at` present. |
| missed | bool | Inbound, finished, never answered. Includes out-of-hours calls. |
| missed_call_reason | text | `out_of_opening_hours`, `short_abandoned`, `abandoned_in_ivr`, `abandoned_in_classic`, `abandoned`, `no_available_agent`, `agents_did_not_answer`. `abandoned_in_classic` is live on this account but missing from Aircall's documented list. |
| out_of_hours | bool | `missed_call_reason = out_of_opening_hours`. |
| ring_wait_sec | int | answered_at − started_at: time to reach a person, including every recorded message and the menu. |
| ivr_branch, ivr_key | text | Last Main Number menu choice (e.g. `Inquiries`, `1`). Empty for direct dials and for callers lost before choosing. |
| menu_start_sec | int | Seconds from pick-up to the start of the menu (length of the Main Number welcome). |
| routed_sec | int | Seconds from pick-up to leaving the menu for the option line. |
| queue_wait_sec | int | answered_at − (started_at + routed_sec); falls back to ring_wait_sec when there is no menu data. Includes any recorded welcome the option line plays. |
| talk_sec | int | ended_at − answered_at. No wrap-up time exists in the API. |
| total_duration_sec | int | Aircall `duration` = ended_at − started_at (includes ringing). |
| voicemail_left | bool | A voicemail exists (inbound only). |
| transferred | bool | `transferred_by` or `transferred_to` present. |
| number_id, number_name, number_digits | bigint / text / text | The Aircall line. Scope is applied on `number_id`. |
| line_group | text | `front_door` (Main Number), `admissions` (Opt. 1, Opt. 2) or `service` (Opt. 3–5). |
| user_id, user_name, user_email | bigint / text / text | Agent who took or made the call. |
| assigned_to_user_id | bigint | Assigned user, when set. |
| team_names | text | Pipe-separated. Aircall fills teams **only for answered inbound calls**; never filter on it. |
| tags | text | Pipe-separated tag names. |
| comment_count | int | Notes on the call (content not extracted). |
| external_number | text | Caller/callee number, digits and `+` only; empty when anonymous. **Personal data.** |
| contact_id | bigint | Aircall contact id when fetched. |
| window_start_utc, window_end_utc | timestamptz | Extraction window. |
| extracted_at_utc | timestamptz | Extraction time. |
| contract_version | text | `1.2` (1.1 added `line_group`; 1.2 added menu timings and `queue_wait_sec`). |

## Quality gate checks

| Check | FAIL when | WARN when |
|---|---|---|
| pagination_complete | last page not reached | |
| non_empty | 0 in-scope calls | |
| unique_call_ids | any duplicate | |
| inside_window | any call starts outside the window | |
| timestamp_order | >1% of calls out of order | ≤1% out of order |
| calls_finished | | any call not `done` (excluded from metrics) |
| missed_reason_present | | missed inbound with no reason |
| answered_has_agent | | answered inbound with no agent |
| no_empty_days | | a local day with zero calls |
| volume_vs_prior | | volume moved more than ±50% vs the prior period (only when a prior count is given) |
| ivr_timing_coverage | | fewer than 80% of answered option-line calls carry menu timings (usually means a page was fetched without `fetch_call_timeline`) |
| known_lines | | a call arrived on an Aircall line that is in neither the HGPH map nor the excluded list |

## Supabase landing

```sql
create schema if not exists qm;

create table if not exists qm.aircall_calls (
  call_id              bigint primary key,
  call_uuid            text,
  direction            text not null check (direction in ('inbound','outbound')),
  status               text,
  started_at_utc       timestamptz not null,
  answered_at_utc      timestamptz,
  ended_at_utc         timestamptz,
  started_at_local     timestamptz,
  local_date           date not null,
  local_weekday        text,
  local_hour           smallint,
  answered             boolean not null,
  missed               boolean not null,
  missed_call_reason   text,
  out_of_hours         boolean not null,
  ring_wait_sec        integer,
  ivr_branch           text,
  ivr_key              text,
  menu_start_sec       integer,
  routed_sec           integer,
  queue_wait_sec       integer,
  talk_sec             integer,
  total_duration_sec   integer,
  voicemail_left       boolean,
  transferred          boolean,
  number_id            bigint not null,
  number_name          text,
  number_digits        text,
  line_group           text not null check (line_group in ('front_door','admissions','service')),
  user_id              bigint,
  user_name            text,
  user_email           text,
  assigned_to_user_id  bigint,
  team_names           text,
  tags                 text,
  comment_count        integer,
  external_number      text,
  contact_id           bigint,
  window_start_utc     timestamptz,
  window_end_utc       timestamptz,
  extracted_at_utc     timestamptz not null,
  contract_version     text not null
);

create index if not exists aircall_calls_local_date_idx on qm.aircall_calls (local_date);
create index if not exists aircall_calls_group_idx on qm.aircall_calls (line_group, local_date);
create index if not exists aircall_calls_number_idx on qm.aircall_calls (number_id, local_date);
create index if not exists aircall_calls_external_idx on qm.aircall_calls (external_number);

alter table qm.aircall_calls enable row level security;
-- No policies: only the service role (pipeline) reads and writes. Caller numbers are personal data.

create table if not exists qm.extraction_runs (
  run_id          bigint generated always as identity primary key,
  source          text not null,
  window_start    timestamptz not null,
  window_end      timestamptz not null,
  fetched_rows    integer,
  in_scope_rows   integer,
  gate_overall    text not null,
  gate_detail     jsonb,
  created_at      timestamptz not null default now()
);
alter table qm.extraction_runs enable row level security;
```

Upsert pattern (batches of ≤500 rows, after the user confirms project and table):

```sql
insert into qm.aircall_calls (<all contract columns>) values (...), (...)
on conflict (call_id) do update set
  status = excluded.status, answered_at_utc = excluded.answered_at_utc, ended_at_utc = excluded.ended_at_utc,
  answered = excluded.answered, missed = excluded.missed, missed_call_reason = excluded.missed_call_reason,
  ring_wait_sec = excluded.ring_wait_sec, queue_wait_sec = excluded.queue_wait_sec, routed_sec = excluded.routed_sec, talk_sec = excluded.talk_sec, total_duration_sec = excluded.total_duration_sec,
  user_id = excluded.user_id, user_name = excluded.user_name, team_names = excluded.team_names, tags = excluded.tags,
  comment_count = excluded.comment_count, extracted_at_utc = excluded.extracted_at_utc;
```

Then insert one `qm.extraction_runs` row with `source = 'aircall'` and the gate JSON. Re-extracting an overlapping window is safe: rows upsert on `call_id`.
