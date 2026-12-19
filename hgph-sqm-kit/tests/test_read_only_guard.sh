#!/usr/bin/env bash
# Checks the SQM read-only guard: reads pass, writes to QM sources are blocked,
# and the kit's own workbench scripts load. Run: bash tests/test_read_only_guard.sh
cd "$(dirname "$0")/.." || exit 1
H=hooks/scripts/sqm_read_only.sh
fail=0
check() { # expected-code label json
  printf '%s' "$3" | bash "$H" >/dev/null 2>&1; rc=$?
  if [ "$rc" = "$1" ]; then echo "ok   $2"; else echo "FAIL $2 (got $rc, want $1)"; fail=1; fi
}
W='mcp__Composio__COMPOSIO_REMOTE_WORKBENCH'
check 0 "aircall list" '{"tool_name":"mcp__Composio__COMPOSIO_MULTI_EXECUTE_TOOL","tool_input":{"tools":[{"tool_slug":"AIRCALL_LIST_CALLS"}]}}'
check 2 "aircall tag" '{"tool_name":"mcp__Composio__COMPOSIO_MULTI_EXECUTE_TOOL","tool_input":{"tools":[{"tool_slug":"AIRCALL_TAG_CALL"}]}}'
check 0 "survicate results" '{"tool_name":"'$W'","tool_input":{"code_to_execute":"run_composio_tool(\"SURVICATE_MCP_GET_QUESTION_RESULTS\", {})"}}'
check 2 "survicate delete" '{"tool_name":"'$W'","tool_input":{"code_to_execute":"run_composio_tool(\"SURVICATE_MCP_DELETE_SURVEY\", {})"}}'
check 0 "aircall raw GET" '{"tool_name":"mcp__Composio__COMPOSIO_PROXY_EXECUTE","tool_input":{"toolkit_slug":"aircall","method":"GET"}}'
check 2 "aircall raw POST" '{"tool_name":"mcp__Composio__COMPOSIO_PROXY_EXECUTE","tool_input":{"toolkit_slug":"aircall","method":"POST"}}'
check 2 "dynamics raw PATCH" '{"tool_name":"mcp__Composio__COMPOSIO_PROXY_EXECUTE","tool_input":{"toolkit_slug":"dynamics365","method":"PATCH"}}'
check 0 "workbench GET" '{"tool_name":"'$W'","tool_input":{"code_to_execute":"proxy_execute(\"GET\", \"https://api.aircall.io/v1/calls\", \"aircall\")"}}'
check 2 "workbench POST" '{"tool_name":"'$W'","tool_input":{"code_to_execute":"proxy_execute(\"POST\", \"https://api.aircall.io/v1/calls/1/tags\", \"aircall\")"}}'
check 0 "zoho COQL" '{"tool_name":"mcp__Zoho_CRM__executeCOQLQuery","tool_input":{}}'
check 2 "zoho update" '{"tool_name":"mcp__Zoho_CRM__updateRecord","tool_input":{}}'
check 0 "tracker read" '{"tool_name":"mcp__Google_Sheets__get_values","tool_input":{"spreadsheetId":"1uNu_Y2gICq-8h6Ka-zuKG57Gwt32jX0k8Zpk2c1CfAI"}}'
check 2 "tracker write" '{"tool_name":"mcp__Google_Sheets__update_values","tool_input":{"spreadsheetId":"1uNu_Y2gICq-8h6Ka-zuKG57Gwt32jX0k8Zpk2c1CfAI"}}'
check 0 "non-QM composio" '{"tool_name":"mcp__Composio__COMPOSIO_MULTI_EXECUTE_TOOL","tool_input":{"tools":[{"tool_slug":"GITHUB_GET_REPO"}]}}'
for f in skills/aircall-extract/scripts/aircall_pipeline.py skills/survicate-csat-extract/scripts/survicate_csat.py; do
  j=$(python3 -c "import json,sys;print(json.dumps({'tool_name':'$W','tool_input':{'code_to_execute':open(sys.argv[1]).read()}}))" "$f")
  check 0 "load $(basename "$f")" "$j"
done
exit $fail
