#!/usr/bin/env bash
# Read-only guard for the HGPH SQM kit (extends the hgph-aircall guard).
# Blocks writes to the QM sources: Aircall, Survicate, Dynamics 365, HappyFox
# (through Composio), Zoho CRM (connector) and the Callback Tracker sheet.
# Exit 0 = allow, exit 2 = block (stderr is shown to Claude).

input="$(cat)"
tool="$(printf '%s' "$input" | grep -oE '"tool_name"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed -E 's/.*"([^"]*)"$/\1/')"
violations=""
# Raw write calls inside workbench code (double or single quotes, JSON-escaped or not).
WRITE_RE="proxy_execute\\([[:space:]]*\\\\?[\"'](POST|PUT|PATCH|DELETE)|requests\\.(post|put|patch|delete)|method=.?(POST|PUT|PATCH|DELETE|post|put|patch|delete)"
TRACKER="1uNu_Y2gICq-8h6Ka-zuKG57Gwt32jX0k8Zpk2c1CfAI"

block() {
  echo "Blocked by the hgph-sqm-kit read-only guard (attempted:${violations}). QM sources are read-only: only list, get, search and query are allowed. If a change is genuinely needed, the user should make it in that system's own dashboard." >&2
  exit 2
}

case "$tool" in
  # Zoho CRM connector: allow reads only.
  *Zoho_CRM__*)
    name="${tool##*__}"
    case "$name" in
      get*|search*|execute*Query*|list*) exit 0 ;;
      *) violations=" zoho:$name"; block ;;
    esac
    ;;
  # Google Sheets: never write to the Callback Tracker.
  *Google_Sheets__*)
    name="${tool##*__}"
    case "$name" in
      get*|read*|list*) exit 0 ;;
    esac
    if printf '%s' "$input" | grep -q "$TRACKER"; then
      violations=" sheets:$name on the Callback Tracker"; block
    fi
    exit 0
    ;;
esac

# Composio tools: only act when a QM source is involved.
shopt -s nocasematch
if [[ ! "$input" =~ (aircall|survicate|dynamics|happyfox) ]]; then
  exit 0
fi
shopt -u nocasematch

# 1. Named Composio tools: only read verbs.
for slug in $(printf '%s' "$input" | grep -oE '(AIRCALL|SURVICATE(_MCP)?|DYNAMICS365|DYNAMICS|HAPPYFOX)_[A-Z0-9_]+' | sort -u); do
  verb="$(printf '%s' "$slug" | sed -E 's/^(AIRCALL|SURVICATE_MCP|SURVICATE|DYNAMICS365|DYNAMICS|HAPPYFOX)_//')"
  case "$verb" in
    LIST_*|GET_*|SEARCH_*|RETRIEVE_*|FETCH_*|QUERY_*|READ_*) ;;
    *) violations="$violations $slug" ;;
  esac
done

# 2. Raw HTTP writes to a QM source.
case "$tool" in
  *COMPOSIO_PROXY_EXECUTE)
    if printf '%s' "$input" | grep -qiE '"toolkit_slug"[[:space:]]*:[[:space:]]*"(aircall|survicate|dynamics365|dynamics|happyfox)"' &&
       printf '%s' "$input" | grep -qE '"method"[[:space:]]*:[[:space:]]*"(POST|PUT|PATCH|DELETE)"'; then
      violations="$violations raw-write-request"
    fi
    ;;
  *COMPOSIO_REMOTE_WORKBENCH|*COMPOSIO_REMOTE_BASH_TOOL)
    if printf '%s' "$input" | grep -qE "$WRITE_RE"; then
      violations="$violations raw-write-request"
    fi
    ;;
esac

[ -n "$violations" ] && block
exit 0
