---
name: aircall-setup
description: "This skill should be used when the user asks to \"connect Aircall\", \"set up Aircall\", \"check the Aircall connection\", \"which Aircall lines are HGPH\", \"did the Aircall lines change\", or when any other hgph-aircall skill finds no active Aircall connection. It connects the company Aircall account through Composio (read-only) and checks the HGPH line map against the live account.\n"
metadata:
  version: "0.2.0"
---

# Aircall setup (HGPH, read-only)

Connect AnchorEd's Aircall account (company: Luova Education Group FZ LLC) through Composio and check that the HGPH line map still matches the live account. Aircall is strictly read-only in this plugin: never call any Aircall tool that creates, updates, deletes, tags, comments on, transfers or starts anything. A hook blocks those calls; do not try to route around it.

## 1. Check the connection

1. Call `COMPOSIO_MANAGE_CONNECTIONS` with `{"name": "aircall", "action": "list"}`.
   - An `active` account: continue to step 2.
   - None: call it with `{"name": "aircall", "action": "add", "alias": "anchored-aircall"}`, put the returned link in the reply as a markdown link (it expires in 10 minutes), and ask the user to sign in with an Aircall **admin** account. After they reply, confirm `active` with `action: "list"`.

## 2. Check the line map

The line map is fixed in `references/line-map.md` and in `HGPH_LINES` / `EXCLUDED_LINES` in the extractor script. Do not re-derive scope from line or team names: no HGPH line name contains "admission", and Aircall attaches teams only to answered calls.

1. Read lines with `COMPOSIO_PROXY_EXECUTE`: `toolkit_slug: "aircall"`, `method: "GET"`, endpoint **`https://api.aircall.io/v1/numbers`** (absolute URL; the relative path `/v1/numbers` returns 404 through Composio), query `per_page=50`.
2. Compare the returned ids and names with `references/line-map.md`.
   - Same set: report "Line map current (11 lines)" and stop.
   - New, renamed or removed line: show a short table (id, name, last 4 digits) and ask the user whether a new line belongs to HGPH and in which group (front door, admissions, service). The plugin cannot edit itself; propose the exact change to `HGPH_LINES` for the next plugin version and use it for this conversation.

## 3. Smoke test

Read one call from the last 24 hours (`AIRCALL_LIST_CALLS` with `from`, `to`, `per_page: 1`). Report success and the total count from `meta.total`. Never print caller numbers in full.

## Done when

- Aircall shows `active` in Composio.
- The line map matches the live account, or the user has decided on any new line.
- The test read returned without error.
