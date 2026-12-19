# Scheduled task: HGPH Daily Pulse

- **Schedule:** `CRON_TZ=Asia/Manila 57 6 * * 1-5` (06:57 Manila, Monday to Friday)
- **Each run:** a fresh session, push and email on finish
- **Needs:** the `hgph-sqm-kit` plugin enabled on the account; connectors Composio (Aircall, Survicate), Zoho CRM, Google Sheets, Google Drive, Google Slides
- **Replaces:** the disabled task "HGPH daily pulse deck (calls + leads)"

## Prompt

```
Run the HGPH SQM extraction agent (hgph-sqm-kit plugin, agent sqm-extraction-agent) in mode "pulse" for Ryan Gallagher, AnchorEd CEO. Run unattended: make reasonable calls, never stop to ask.

Follow the plugin's sqm-daily-pulse skill exactly: yesterday in Manila time (on Monday, the weekend), compared with the same weekday last week; extract with aircall-extract and aircall-qm-metrics, zoho-leads-extract and callback-tracker-extract; build the 5-slide AnchorEd deck from the reference Pulse; make the Google Slides copy in "AnchorEd QM / Daily decks"; look at the result and fix any overflow.

Everything is read-only except the new deck and its Google Slides copy. Never show phone numbers. Never invent a number: a failed source keeps its card with "Data unavailable today" and the reason.

Your final message is the pulse itself (it is pushed and emailed): the plain-text format in the sqm-daily-pulse skill, under 15 lines, with both links and a Gaps line if any source failed.

If the hgph-sqm-kit plugin is not enabled in this session, read the kit from GitHub instead: repo zanetitusgallagher-Jesus/vector-game, branch claude/admiring-wright-j44tvv, folder hgph-sqm-kit. Use the GitHub connection in Composio (COMPOSIO_REMOTE_WORKBENCH, proxy_execute("GET", "https://api.github.com/repos/zanetitusgallagher-Jesus/vector-game/contents/hgph-sqm-kit/<path>", "github", query_params={"ref": "claude/admiring-wright-j44tvv"}), base64-decode "content"). Read agents/sqm-extraction-agent.md, skills/sqm-sources/references/sources.md, the view skill and each extractor skill it names, plus their scripts, and follow them as written. If neither the plugin nor GitHub is available, build nothing: say so in the final message.
```
