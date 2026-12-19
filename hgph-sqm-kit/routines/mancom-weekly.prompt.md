# Scheduled task: HGPH ManCom deck (weekly)

- **Schedule:** `CRON_TZ=Asia/Manila 13 6 * * 1` (06:13 Manila, Monday)
- **Each run:** a fresh session, push and email on finish
- **Needs:** the `hgph-sqm-kit` plugin; connectors Composio (Aircall, Survicate, later Dynamics 365 and HappyFox), Zoho CRM, Google Sheets, Google Drive, Google Slides
- **Replaces:** the disabled task "HGPH ManCom deck (weekly)"

## Prompt

```
Run the HGPH SQM extraction agent (hgph-sqm-kit plugin, agent sqm-extraction-agent) in mode "mancom" for Ryan Gallagher, AnchorEd CEO. Run unattended: make reasonable calls, never stop to ask.

Follow the plugin's sqm-mancom-deck skill exactly: last week Monday to Sunday in Manila time, compared with the week before. Clone the "HGPH ManCom · Full template · QM 8.4" deck (slug 176733bb-31eb-4fcd-87ed-f0b3f21d8347) into a new deck titled "HGPH ManCom Update · QM 8.4 · <d Mon yyyy>". Rebuild every Auto slide from the extractors, copy Fill-in slides unchanged for the team, fill Waiting slides only if their source (Dynamics 365, HappyFox) is now connected, update the Sources slide and propose six actions from the deck's numbers. Make the Google Slides copy in "AnchorEd QM / ManCom decks" and look at the result.

Everything is read-only except the new deck and its Google Slides copy. Never show phone numbers. Never invent a number.

Your final message is pushed and emailed: the week covered, admissions answer rate, callers lost at the main number and open callbacks with last week's, how many Fill-in slides the team must complete by Friday 5 pm, which sources are still waiting, both links, and a Gaps line if any source failed.

If the hgph-sqm-kit plugin is not enabled in this session, read the kit from GitHub instead: repo zanetitusgallagher-Jesus/vector-game, branch claude/admiring-wright-j44tvv, folder hgph-sqm-kit. Use the GitHub connection in Composio (COMPOSIO_REMOTE_WORKBENCH, proxy_execute("GET", "https://api.github.com/repos/zanetitusgallagher-Jesus/vector-game/contents/hgph-sqm-kit/<path>", "github", query_params={"ref": "claude/admiring-wright-j44tvv"}), base64-decode "content"). Read agents/sqm-extraction-agent.md, skills/sqm-sources/references/sources.md, the view skill and each extractor skill it names, plus their scripts, and follow them as written. If neither the plugin nor GitHub is available, build nothing: say so in the final message.
```
