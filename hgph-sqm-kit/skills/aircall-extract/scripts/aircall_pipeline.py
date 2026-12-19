"""HGPH Aircall pipeline: normalize -> data quality gate -> QM call metrics.

Standard library only (Python 3.9+). Two ways to run it:
  1. Locally:   python3 aircall_pipeline.py raw_calls.json --start 2026-11-30 --end 2026-12-06 --out ./out
  2. Composio workbench: paste the file contents into a cell, then call
     fetch_calls(...), normalize(...), quality_gate(...), compute_metrics(...), render_report(...).

Read-only by design: the only Aircall operations used are list/get reads.
"""
import csv
import json
import math
import statistics
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

CONTRACT_VERSION = "1.2"
DEFAULT_TZ = "Asia/Manila"

# HGPH line map (confirmed against the live Aircall account, Dec 2026).
# Callers reach the Main Number first and choose an IVR option that routes to an option line.
HGPH_LINES = {
    406500: ("HGPH Main Number", "front_door"),
    431056: ("Opt. 1 - Inquiries", "admissions"),
    431062: ("Opt. 2 - Enrollment", "admissions"),
    431055: ("Opt. 3 - Billing", "service"),
    431058: ("Opt. 4 - Records", "service"),
    431061: ("Opt. 5 - HG Enrolled", "service"),
}
# Company lines that are deliberately out of scope for HGPH QM.
EXCLUDED_LINES = {
    431057: "VCIS", 431060: "Learning Plus PH", 431063: "HP Hotline",
    431059: "Testing Line", 608248: "US NUMBER",
}
PRE_ROUTING_REASONS = {"abandoned_in_ivr", "abandoned_in_classic", "short_abandoned", "abandoned"}
# Where on the Main Number a pre-routing caller hung up. Evidence (Dec 2026): every abandoned_in_classic call
# ended before the ~33 s mark at which the IVR menu starts; abandoned_in_ivr calls ended after the menu played.
PRE_ROUTING_STAGE = {"short_abandoned": "within seconds", "abandoned_in_classic": "during welcome message",
                     "abandoned_in_ivr": "at the menu, no option chosen", "abandoned": "other"}

FIELDS = [
    "call_id", "call_uuid", "direction", "status",
    "started_at_utc", "answered_at_utc", "ended_at_utc",
    "started_at_local", "local_date", "local_weekday", "local_hour",
    "answered", "missed", "missed_call_reason", "out_of_hours",
    "ring_wait_sec", "ivr_branch", "ivr_key", "menu_start_sec", "routed_sec", "queue_wait_sec",
    "talk_sec", "total_duration_sec",
    "voicemail_left", "transferred",
    "number_id", "number_name", "number_digits", "line_group",
    "user_id", "user_name", "user_email",
    "assigned_to_user_id", "team_names", "tags", "comment_count",
    "external_number", "contact_id",
    "window_start_utc", "window_end_utc", "extracted_at_utc", "contract_version",
]

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


# ---------------------------------------------------------------- helpers

def _zone(tz):
    if ZoneInfo is None:
        raise RuntimeError("Python 3.9+ with zoneinfo is required")
    return ZoneInfo(tz)


def _ts(value):
    if value in (None, "", 0, "0"):
        return None
    return int(value)


def _iso_utc(epoch):
    if epoch is None:
        return ""
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean_number(raw):
    if not raw or str(raw).strip().lower() == "anonymous":
        return ""
    s = "".join(ch for ch in str(raw) if ch.isdigit() or ch == "+")
    return s


def _iso_epoch(value):
    if not value:
        return None
    try:
        return datetime.strptime(value.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()
    except ValueError:
        return datetime.strptime(value.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z").timestamp()


def _ivr(call, started):
    """Last IVR choice on the call: (branch, key, menu_start_sec, routed_sec), offsets from started_at."""
    sel = call.get("ivr_options_selected") or []
    if not sel or not started:
        return "", "", "", ""
    last = sel[-1]
    ms = _iso_epoch(sel[0].get("transition_started_at"))
    rt = _iso_epoch(last.get("transition_ended_at") or last.get("created_at"))
    return (last.get("branch") or "", last.get("key") or "",
            int(round(ms - started)) if ms else "", int(round(rt - started)) if rt else "")


def mask_number(num):
    if not num:
        return "anonymous"
    return num[:3] + "•" * max(len(num) - 7, 3) + num[-4:]


def window_for(start_date, end_date, tz=DEFAULT_TZ):
    """Inclusive local dates (YYYY-MM-DD) -> (start_epoch, end_epoch) in UTC seconds."""
    z = _zone(tz)
    s = datetime.strptime(start_date, "%Y-%m-%d").replace(tzinfo=z)
    e = datetime.strptime(end_date, "%Y-%m-%d").replace(tzinfo=z) + timedelta(days=1)
    return int(s.timestamp()), int(e.timestamp()) - 1


def previous_week(tz=DEFAULT_TZ, today=None):
    """Last complete Monday-Sunday week in local time, as (start_date, end_date) strings."""
    z = _zone(tz)
    today = today or datetime.now(z).date()
    this_monday = today - timedelta(days=today.weekday())
    last_monday = this_monday - timedelta(days=7)
    return last_monday.isoformat(), (last_monday + timedelta(days=6)).isoformat()


def _pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def _p(values, q):
    if not values:
        return None
    v = sorted(values)
    k = (len(v) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return round(v[f] + (v[c] - v[f]) * (k - f), 1)


def _mean(values):
    return round(statistics.mean(values), 1) if values else None


def _median(values):
    return round(statistics.median(values), 1) if values else None


# ---------------------------------------------------------------- extraction (workbench only)

def _find_calls(payload):
    """Locate the list of call dicts and the next cursor inside a Composio tool result."""
    calls, cursor, has_more = None, None, None
    stack = [payload]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if calls is None and isinstance(node.get("calls"), list):
                calls = node["calls"]
            for key in ("next_cursor", "cursor"):
                if cursor is None and isinstance(node.get(key), str) and node.get(key):
                    cursor = node[key]
            if has_more is None and isinstance(node.get("has_more"), bool):
                has_more = node["has_more"]
            meta = node.get("meta")
            if isinstance(meta, dict) and has_more is None and "next_page_link" in meta:
                has_more = bool(meta.get("next_page_link"))
            stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
        elif isinstance(node, list):
            stack.extend(v for v in node if isinstance(v, (dict, list)))
    return calls or [], cursor, has_more


def fetch_calls(run_tool, start_epoch, end_epoch, per_page=50, max_per_minute=50,
                checkpoint_path=None, max_seconds=160):
    """Page through calls for a UTC window using the read-only list tool.

    Uses explicit page numbers, not the returned next-page link: Aircall's link drops
    fetch_call_timeline, which silently loses IVR timings after page 1 (seen Dec 2026).
    run_tool is the workbench's run_composio_tool. Returns (calls, state); state["complete"]
    is True only when the last page was reached. Resumable via checkpoint_path.
    """
    state = {"calls": [], "page": 1, "complete": False, "pages": 0}
    if checkpoint_path:
        try:
            with open(checkpoint_path) as fh:
                state = json.load(fh)
        except FileNotFoundError:
            pass
    if state.get("complete"):
        return state["calls"], state
    began = time.time()
    gap = 60.0 / max_per_minute
    while time.time() - began < max_seconds:
        args = {"from": start_epoch, "to": end_epoch, "per_page": per_page, "order": "asc",
                "page": state["page"], "fetch_call_timeline": True}
        result, error = run_tool("AIRCALL_LIST_CALLS", args)
        if error:
            state["last_error"] = str(error)[:500]
            break
        calls, _cursor, has_more = _find_calls(result)
        state["calls"].extend(calls)
        state["pages"] += 1
        state["page"] += 1
        if has_more is False or len(calls) < per_page or not calls:
            state["complete"] = True
            break
        if state["page"] > 200:  # Aircall caps a query window at 10,000 calls
            state["last_error"] = "10,000-call cap reached; split the window"
            break
        time.sleep(gap)
    if checkpoint_path:
        with open(checkpoint_path, "w") as fh:
            json.dump(state, fh)
    return state["calls"], state


# ---------------------------------------------------------------- normalize

def normalize(calls, start_epoch, end_epoch, tz=DEFAULT_TZ, scope_number_ids=None, extracted_at=None,
              line_map=None):
    """Raw Aircall call objects -> rows following the HGPH data contract.

    Default scope is every line in HGPH_LINES; pass scope_number_ids to narrow it.
    """
    z = _zone(tz)
    extracted_at = extracted_at or int(time.time())
    line_map = HGPH_LINES if line_map is None else line_map
    scope = set(int(x) for x in scope_number_ids) if scope_number_ids else set(line_map)
    rows = []
    for c in calls:
        num = c.get("number") or {}
        if scope is not None and num.get("id") not in scope:
            continue
        s, a, e = _ts(c.get("started_at")), _ts(c.get("answered_at")), _ts(c.get("ended_at"))
        status = c.get("status") or ""
        direction = c.get("direction") or ""
        user = c.get("user") or {}
        assigned = c.get("assigned_to") or {}
        contact = c.get("contact") or {}
        reason = c.get("missed_call_reason") or ""
        local = datetime.fromtimestamp(s, z) if s else None
        duration = c.get("duration")
        if duration in (None, "") and s and e:
            duration = e - s
        branch, key, menu_start, routed = _ivr(c, s)
        if a and s:
            queue_wait = (a - s - routed) if routed != "" else (a - s)
        else:
            queue_wait = ""
        rows.append({
            "call_id": c.get("id"),
            "call_uuid": c.get("sid") or c.get("call_uuid") or "",
            "direction": direction,
            "status": status,
            "started_at_utc": _iso_utc(s),
            "answered_at_utc": _iso_utc(a),
            "ended_at_utc": _iso_utc(e),
            "started_at_local": local.isoformat() if local else "",
            "local_date": local.date().isoformat() if local else "",
            "local_weekday": WEEKDAYS[local.weekday()] if local else "",
            "local_hour": local.hour if local else "",
            "answered": a is not None,
            "missed": direction == "inbound" and a is None and status == "done",
            "missed_call_reason": reason,
            "out_of_hours": reason == "out_of_opening_hours",
            "ring_wait_sec": (a - s) if (a and s) else "",
            "ivr_branch": branch,
            "ivr_key": key,
            "menu_start_sec": menu_start,
            "routed_sec": routed,
            "queue_wait_sec": max(queue_wait, 0) if queue_wait != "" else "",
            "talk_sec": (e - a) if (e and a) else "",
            "total_duration_sec": duration if duration not in (None, "") else "",
            "voicemail_left": bool(c.get("voicemail") or c.get("voicemail_short_url")),
            "transferred": bool(c.get("transferred_to") or c.get("transferred_by")),
            "number_id": num.get("id"),
            "number_name": num.get("name") or "",
            "number_digits": num.get("digits") or "",
            "line_group": line_map.get(num.get("id"), ("", "other"))[1],
            "user_id": user.get("id") or "",
            "user_name": user.get("name") or "",
            "user_email": user.get("email") or "",
            "assigned_to_user_id": assigned.get("id") or "",
            "team_names": "|".join(sorted(t.get("name", "") for t in (c.get("teams") or []))),
            "tags": "|".join(sorted(t.get("name", "") for t in (c.get("tags") or []))),
            "comment_count": len(c.get("comments") or []),
            "external_number": _clean_number(c.get("raw_digits")),
            "contact_id": contact.get("id") or "",
            "window_start_utc": _iso_utc(start_epoch),
            "window_end_utc": _iso_utc(end_epoch),
            "extracted_at_utc": _iso_utc(extracted_at),
            "contract_version": CONTRACT_VERSION,
            "_s": s, "_a": a, "_e": e,
        })
    rows.sort(key=lambda r: (r["_s"] or 0, r["call_id"] or 0))
    return rows


def write_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def read_csv(path):
    """Load a contract CSV back into rows usable by compute_metrics."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            for k in ("answered", "missed", "out_of_hours", "voicemail_left", "transferred"):
                r[k] = r[k] == "True"
            for k in ("ring_wait_sec", "menu_start_sec", "routed_sec", "queue_wait_sec", "talk_sec",
                      "total_duration_sec", "local_hour", "comment_count"):
                r[k] = int(r[k]) if r[k] not in ("", None) else ""
            for k, src in (("_s", "started_at_utc"), ("_a", "answered_at_utc"), ("_e", "ended_at_utc")):
                r[k] = int(datetime.strptime(r[src], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()) if r[src] else None
            r["call_id"] = int(r["call_id"]) if r["call_id"] else None
            r["number_id"] = int(r["number_id"]) if r["number_id"] else None
            rows.append(r)
    return rows


# ---------------------------------------------------------------- quality gate

def quality_gate(rows, raw_count, start_epoch, end_epoch, pagination_complete,
                 tz=DEFAULT_TZ, prior_period_count=None, fetched_number_ids=None):
    """Deterministic checks between extraction and analysis. Overall: PASS / WARN / FAIL."""
    checks = []

    def add(name, status, detail):
        checks.append({"check": name, "status": status, "detail": detail})

    add("pagination_complete", "PASS" if pagination_complete else "FAIL",
        "All pages fetched" if pagination_complete else "Extraction stopped before the last page; resume before using the data")

    if not rows:
        add("non_empty", "FAIL", f"0 in-scope calls out of {raw_count} fetched; check the line scope")
    else:
        add("non_empty", "PASS", f"{len(rows)} in-scope calls out of {raw_count} fetched")

    ids = [r["call_id"] for r in rows]
    dups = len(ids) - len(set(ids))
    add("unique_call_ids", "PASS" if dups == 0 else "FAIL", f"{dups} duplicate call ids")

    outside = sum(1 for r in rows if r["_s"] is None or r["_s"] < start_epoch or r["_s"] > end_epoch)
    add("inside_window", "PASS" if outside == 0 else "FAIL", f"{outside} calls start outside the window")

    bad_order = sum(1 for r in rows if (r["_a"] and r["_s"] and r["_a"] < r["_s"])
                    or (r["_e"] and r["_s"] and r["_e"] < r["_s"])
                    or (r["_e"] and r["_a"] and r["_e"] < r["_a"]))
    share = bad_order / len(rows) if rows else 0
    add("timestamp_order", "PASS" if bad_order == 0 else ("WARN" if share <= 0.01 else "FAIL"),
        f"{bad_order} calls with started/answered/ended out of order")

    not_done = sum(1 for r in rows if r["status"] != "done")
    add("calls_finished", "PASS" if not_done == 0 else "WARN",
        f"{not_done} calls not in 'done' status (still live at extraction); excluded from metrics")

    no_reason = sum(1 for r in rows if r["missed"] and not r["missed_call_reason"])
    add("missed_reason_present", "PASS" if no_reason == 0 else "WARN",
        f"{no_reason} missed inbound calls have no missed_call_reason")

    no_agent = sum(1 for r in rows if r["direction"] == "inbound" and r["answered"] and not r["user_id"])
    add("answered_has_agent", "PASS" if no_agent == 0 else "WARN",
        f"{no_agent} answered inbound calls have no agent attached")

    z = _zone(tz)
    day = datetime.fromtimestamp(start_epoch, z).date()
    last = datetime.fromtimestamp(end_epoch, z).date()
    seen = {r["local_date"] for r in rows}
    empty_days = []
    while day <= last:
        if day.isoformat() not in seen:
            empty_days.append(day.isoformat())
        day += timedelta(days=1)
    add("no_empty_days", "PASS" if not empty_days else "WARN",
        "Every day has calls" if not empty_days else f"No calls on {', '.join(empty_days)} (closure, outage or extraction gap?)")

    if prior_period_count:
        dev = (len(rows) - prior_period_count) / prior_period_count
        add("volume_vs_prior", "PASS" if abs(dev) <= 0.5 else "WARN",
            f"{len(rows)} vs {prior_period_count} prior period ({dev:+.0%})")

    routed_lines = [r for r in rows if r["line_group"] in ("admissions", "service") and r["direction"] == "inbound"
                    and r["answered"]]
    if routed_lines:
        cov = sum(1 for r in routed_lines if r["routed_sec"] != "") / len(routed_lines)
        add("ivr_timing_coverage", "PASS" if cov >= 0.8 else "WARN",
            f"{cov:.0%} of answered option-line calls carry menu timings (direct dials have none). "
            + ("" if cov >= 0.8 else "Below 80%: check that every page was fetched with fetch_call_timeline."))

    if fetched_number_ids is not None:
        known = set(HGPH_LINES) | set(EXCLUDED_LINES)
        new = sorted(set(fetched_number_ids) - known)
        add("known_lines", "PASS" if not new else "WARN",
            "All Aircall lines are mapped" if not new else
            f"Unmapped Aircall line ids {new}: decide whether they belong to HGPH and update HGPH_LINES")

    statuses = [c["status"] for c in checks]
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    return {"overall": overall, "checks": checks,
            "window_start_utc": _iso_utc(start_epoch), "window_end_utc": _iso_utc(end_epoch),
            "in_scope_calls": len(rows), "fetched_calls": raw_count}


# ---------------------------------------------------------------- metrics

def compute_metrics(rows, end_epoch, sla_seconds=20, callback_hours=24, tz=DEFAULT_TZ, contact_rows=None):
    """QM call KPIs. Definitions: skills/aircall-qm-metrics/references/kpi-definitions.md

    contact_rows: rows searched for callbacks and later contacts (default: rows). Pass all HGPH rows so a
    callback made from another HGPH line still counts.
    """
    done = [r for r in rows if r["status"] == "done"]
    contacts = [r for r in (contact_rows if contact_rows is not None else rows) if r["status"] == "done"]
    inbound = [r for r in done if r["direction"] == "inbound"]
    outbound = [r for r in done if r["direction"] == "outbound"]
    in_hours = [r for r in inbound if not r["out_of_hours"]]
    answered = [r for r in in_hours if r["answered"]]
    missed_in_hours = [r for r in in_hours if r["missed"]]
    short_ab = sum(1 for r in in_hours if r["missed_call_reason"] == "short_abandoned")
    sl_base = len(in_hours) - short_ab
    waits = [r["ring_wait_sec"] for r in answered if r["ring_wait_sec"] != ""]
    queue = [r["queue_wait_sec"] for r in answered if r["queue_wait_sec"] != ""]
    routed_n = sum(1 for r in answered if r["routed_sec"] != "")
    talks = [r["talk_sec"] for r in answered if r["talk_sec"] != ""]

    m = {
        "inbound_offered": len(inbound),
        "inbound_out_of_hours": len(inbound) - len(in_hours),
        "inbound_in_hours": len(in_hours),
        "inbound_answered": len(answered),
        "inbound_missed_in_hours": len(missed_in_hours),
        "short_abandoned": short_ab,
        "answer_rate_pct": _pct(len(answered), len(in_hours)),
        "adjusted_answer_rate_pct": _pct(len(answered), sl_base),
        "service_level_pct": _pct(sum(1 for w in queue if w <= sla_seconds), sl_base),
        "sla_seconds": sla_seconds,
        "queue_wait_mean_sec": _mean(queue),
        "queue_wait_median_sec": _median(queue),
        "queue_wait_p90_sec": _p(queue, 0.9),
        "queue_wait_min_sec": min(queue) if queue else None,
        "time_to_person_mean_sec": _mean(waits),
        "time_to_person_p90_sec": _p(waits, 0.9),
        "routed_via_menu_pct": _pct(routed_n, len(answered)),
        "inbound_talk_mean_sec": _mean(talks),
        "inbound_talk_median_sec": _median(talks),
        "voicemails_left": sum(1 for r in inbound if r["voicemail_left"]),
        "missed_by_reason": dict(Counter(r["missed_call_reason"] or "unknown" for r in inbound if r["missed"]).most_common()),
    }

    o_conn = [r for r in outbound if r["answered"]]
    o_talk = [r["talk_sec"] for r in o_conn if r["talk_sec"] != ""]
    m.update({
        "outbound_attempts": len(outbound),
        "outbound_connected": len(o_conn),
        "outbound_connect_rate_pct": _pct(len(o_conn), len(outbound)),
        "outbound_talk_mean_sec": _mean(o_talk),
    })

    # Callbacks: one episode per unique missed caller, anchored on their first missed in-hours call.
    by_number = defaultdict(list)
    for r in sorted(contacts, key=lambda x: x["_s"] or 0):
        if r["external_number"]:
            by_number[r["external_number"]].append(r)
    first_missed = {}
    anonymous_missed = 0
    for r in missed_in_hours:
        if not r["external_number"]:
            anonymous_missed += 1
            continue
        if r["external_number"] not in first_missed:
            first_missed[r["external_number"]] = r
    limit = callback_hours * 3600
    eligible = attempted = recovered = pending = 0
    lags, unreturned = [], []
    for num, anchor in first_missed.items():
        later = [x for x in by_number[num] if x["_s"] > anchor["_s"]]
        attempt = next((x for x in later if x["direction"] == "outbound"), None)
        contact = next((x for x in later if x["answered"]), None)
        if anchor["_s"] + limit > end_epoch and not contact:
            pending += 1
            continue
        eligible += 1
        if attempt and attempt["_s"] - anchor["_s"] <= limit:
            attempted += 1
            lags.append((attempt["_s"] - anchor["_s"]) / 3600.0)
        if contact and contact["_s"] - anchor["_s"] <= limit:
            recovered += 1
        elif not attempt:
            misses = [x for x in done if x["external_number"] == num and x["missed"]]
            unreturned.append({
                "caller": mask_number(num),
                "missed_calls": len(misses),
                "first_missed_local": anchor["started_at_local"],
                "line": anchor["number_name"],
            })
    m.update({
        "unique_missed_callers": len(first_missed),
        "anonymous_missed_calls": anonymous_missed,
        "callback_hours": callback_hours,
        "callback_eligible_callers": eligible,
        "callback_pending_callers": pending,
        "callback_attempt_rate_pct": _pct(attempted, eligible),
        "recovered_rate_pct": _pct(recovered, eligible),
        "callback_lag_median_hours": _median([round(x, 2) for x in lags]),
        "unreturned_callers": len(unreturned),
        "unreturned_list": sorted(unreturned, key=lambda u: u["first_missed_local"]),
    })

    agents = defaultdict(lambda: {"inbound_answered": 0, "outbound_attempts": 0, "outbound_connected": 0,
                                  "talk_sec": 0, "_waits": []})  # _waits = queue wait after the menu
    for r in done:
        if not r["user_id"]:
            continue
        a = agents[r["user_name"] or str(r["user_id"])]
        if r["direction"] == "inbound" and r["answered"]:
            a["inbound_answered"] += 1
            if r["queue_wait_sec"] != "":
                a["_waits"].append(r["queue_wait_sec"])
        if r["direction"] == "outbound":
            a["outbound_attempts"] += 1
            a["outbound_connected"] += 1 if r["answered"] else 0
        if r["talk_sec"] != "":
            a["talk_sec"] += r["talk_sec"]
    m["by_agent"] = {
        name: {"inbound_answered": v["inbound_answered"], "outbound_attempts": v["outbound_attempts"],
               "outbound_connected": v["outbound_connected"], "talk_minutes": round(v["talk_sec"] / 60, 1),
               "queue_wait_mean_sec": _mean(v["_waits"])}
        for name, v in sorted(agents.items(), key=lambda kv: -kv[1]["inbound_answered"])
    }

    daily = defaultdict(lambda: {"offered": 0, "in_hours": 0, "answered": 0, "missed_in_hours": 0, "outbound": 0})
    for r in done:
        d = daily[r["local_date"]]
        if r["direction"] == "inbound":
            d["offered"] += 1
            if not r["out_of_hours"]:
                d["in_hours"] += 1
                d["answered"] += 1 if r["answered"] else 0
                d["missed_in_hours"] += 1 if r["missed"] else 0
        else:
            d["outbound"] += 1
    for d in daily.values():
        d["answer_rate_pct"] = _pct(d["answered"], d["in_hours"])
    m["daily"] = dict(sorted(daily.items()))

    heat = defaultdict(lambda: {"offered": 0, "missed": 0})
    for r in inbound:
        h = heat[f'{r["local_weekday"]} {int(r["local_hour"]):02d}:00']
        h["offered"] += 1
        h["missed"] += 1 if r["missed"] and not r["out_of_hours"] else 0
    m["hourly_inbound"] = dict(sorted(heat.items(), key=lambda kv: (WEEKDAYS.index(kv[0][:3]), kv[0][4:])))
    return m


def front_door_metrics(front_rows, all_rows, end_epoch, callback_hours=24):
    """Main Number: callers lost before reaching an option line, and whether HGPH later reached them."""
    inbound = [r for r in front_rows if r["status"] == "done" and r["direction"] == "inbound"]
    ooh = [r for r in inbound if r["out_of_hours"]]
    pre = [r for r in inbound if r["missed"] and r["missed_call_reason"] in PRE_ROUTING_REASONS]
    other_missed = [r for r in inbound if r["missed"] and not r["out_of_hours"] and r not in pre]
    contacts = sorted((r for r in all_rows if r["status"] == "done" and r["external_number"]), key=lambda x: x["_s"] or 0)
    first = {}
    anon = 0
    for r in pre:
        if not r["external_number"]:
            anon += 1
        elif r["external_number"] not in first:
            first[r["external_number"]] = r
    limit = callback_hours * 3600
    eligible = recovered = pending = 0
    unreached = []
    for num, anchor in first.items():
        reached = next((x for x in contacts if x["external_number"] == num and x["_s"] > anchor["_s"] and x["answered"]), None)
        if anchor["_s"] + limit > end_epoch and not reached:
            pending += 1
            continue
        eligible += 1
        if reached and reached["_s"] - anchor["_s"] <= limit:
            recovered += 1
        else:
            unreached.append({"caller": mask_number(num), "lost_local": anchor["started_at_local"],
                              "stage": PRE_ROUTING_STAGE.get(anchor["missed_call_reason"], "other")})
    option_in_hours = sum(1 for r in all_rows if r["status"] == "done" and r["direction"] == "inbound"
                          and r["line_group"] in ("admissions", "service") and not r["out_of_hours"])
    stage = defaultdict(list)
    for r in pre:
        if r["total_duration_sec"] != "":
            stage[PRE_ROUTING_STAGE.get(r["missed_call_reason"], "other")].append(r["total_duration_sec"])
    menu_starts = [r["menu_start_sec"] for r in all_rows if r["menu_start_sec"] != ""]
    menu_choice = [r["routed_sec"] for r in all_rows if r["routed_sec"] != ""]
    return {
        "front_door_inbound": len(inbound),
        "front_door_out_of_hours": len(ooh),
        "front_door_answered": sum(1 for r in inbound if r["answered"]),
        "lost_before_routing": len(pre),
        "lost_before_routing_by_reason": dict(Counter(r["missed_call_reason"] for r in pre).most_common()),
        "option_lines_in_hours_inbound": option_in_hours,
        "lost_share_of_hgph_demand_pct": _pct(len(pre), len(pre) + option_in_hours),
        "lost_by_stage": {k: {"calls": len(v), "median_sec_before_hangup": _median(v)} for k, v in stage.items()},
        "welcome_seconds_before_menu_median": _median(menu_starts),
        "seconds_to_choose_option_median": _median(menu_choice),
        "other_missed_in_hours": len(other_missed),
        "lost_unique_callers": len(first),
        "lost_anonymous_calls": anon,
        "lost_callers_eligible": eligible,
        "lost_callers_pending": pending,
        "lost_callers_reached_pct": _pct(recovered, eligible),
        "lost_callers_unreached": len(unreached),
        "unreached_list": sorted(unreached, key=lambda u: u["lost_local"]),
        "callback_hours": callback_hours,
    }


def hgph_metrics(rows, end_epoch, sla_seconds=20, callback_hours=24, tz=DEFAULT_TZ):
    """Layered HGPH view: admissions headline, front door, and one KPI row per line."""
    admissions = [r for r in rows if r["line_group"] == "admissions"]
    front = [r for r in rows if r["line_group"] == "front_door"]
    out = {
        "admissions": compute_metrics(admissions, end_epoch, sla_seconds, callback_hours, tz, contact_rows=rows),
        "front_door": front_door_metrics(front, rows, end_epoch, callback_hours),
        "by_line": {},
    }
    for nid, (name, group) in HGPH_LINES.items():
        if group == "front_door":
            continue
        line_rows = [r for r in rows if r["number_id"] == nid]
        m = compute_metrics(line_rows, end_epoch, sla_seconds, callback_hours, tz, contact_rows=rows)
        out["by_line"][name] = {k: m[k] for k in (
            "inbound_in_hours", "inbound_answered", "answer_rate_pct", "service_level_pct", "queue_wait_mean_sec",
            "queue_wait_min_sec",
            "inbound_missed_in_hours", "inbound_out_of_hours", "callback_attempt_rate_pct",
            "unreturned_callers", "outbound_attempts")}
        out["by_line"][name]["group"] = group
    return out


# ---------------------------------------------------------------- report

def _fmt(v, suffix=""):
    return "n/a" if v is None else f"{v}{suffix}"


def render_report(metrics, gate, period_label, line_names):
    m = metrics
    out = [f"# HGPH Admissions Calls: {period_label}", "",
           f"Lines in scope: {', '.join(line_names) if line_names else 'all'}  ",
           f"Data quality gate: **{gate['overall']}** ({gate['in_scope_calls']} calls)", ""]
    out += ["## Headline KPIs", "", "| KPI | Value |", "|---|---|",
            f"| Inbound offered (in hours) | {m['inbound_in_hours']} |",
            f"| Answer rate | {_fmt(m['answer_rate_pct'], '%')} |",
            f"| Adjusted answer rate (excl. short abandons) | {_fmt(m['adjusted_answer_rate_pct'], '%')} |",
            f"| Service level (answered ≤ {m['sla_seconds']}s after the menu) | {_fmt(m['service_level_pct'], '%')} |",
            f"| Queue wait after the menu | {_fmt(m['queue_wait_mean_sec'], 's')} avg, p90 {_fmt(m['queue_wait_p90_sec'], 's')} |",
            f"| Time to reach a person (incl. recorded messages) | {_fmt(m['time_to_person_mean_sec'], 's')} avg, p90 {_fmt(m['time_to_person_p90_sec'], 's')} |",
            f"| Avg inbound talk time | {_fmt(m['inbound_talk_mean_sec'], 's')} |",
            f"| Missed in hours | {m['inbound_missed_in_hours']} |",
            f"| Out-of-hours inbound | {m['inbound_out_of_hours']} |",
            f"| Callback attempted ≤ {m['callback_hours']}h | {_fmt(m['callback_attempt_rate_pct'], '%')} of {m['callback_eligible_callers']} missed callers |",
            f"| Recovered (any answered contact) ≤ {m['callback_hours']}h | {_fmt(m['recovered_rate_pct'], '%')} |",
            f"| Unreturned missed callers | {m['unreturned_callers']} |",
            f"| Outbound attempts / connect rate | {m['outbound_attempts']} / {_fmt(m['outbound_connect_rate_pct'], '%')} |",
            ""]
    if m["missed_by_reason"]:
        out += ["## Missed calls by reason", "", "| Reason | Calls |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in m["missed_by_reason"].items()] + [""]
    out += ["## Daily", "", "| Date | Offered | In hours | Answered | Missed | Answer rate | Outbound |", "|---|---|---|---|---|---|---|"]
    out += [f"| {d} | {v['offered']} | {v['in_hours']} | {v['answered']} | {v['missed_in_hours']} | {_fmt(v['answer_rate_pct'], '%')} | {v['outbound']} |"
            for d, v in m["daily"].items()] + [""]
    if m["by_agent"]:
        out += ["## By agent", "", "| Agent | Inbound answered | Queue wait | Outbound | Connected | Talk (min) |", "|---|---|---|---|---|---|"]
        out += [f"| {n} | {v['inbound_answered']} | {_fmt(v['queue_wait_mean_sec'], 's')} | {v['outbound_attempts']} | {v['outbound_connected']} | {v['talk_minutes']} |"
                for n, v in m["by_agent"].items()] + [""]
    warns = [c for c in gate["checks"] if c["status"] != "PASS"]
    if warns:
        out += ["## Data quality notes", ""] + [f"- **{c['status']}** {c['check']}: {c['detail']}" for c in warns] + [""]
    if m["callback_pending_callers"]:
        out += [f"_{m['callback_pending_callers']} missed callers fall inside the last {m['callback_hours']}h of the period and are excluded from callback rates._", ""]
    return "\n".join(out)


def render_hgph_report(hm, gate, period_label):
    """Admissions headline + front door + per-line table, for QM reports and ManCom."""
    a, f = hm["admissions"], hm["front_door"]
    out = [render_report(a, gate, period_label, [n for n, g in HGPH_LINES.values() if g == "admissions"])
           .replace("# HGPH Admissions Calls:", "# HGPH Calls (Admissions headline):", 1), ""]
    out += ["## Front door: HGPH Main Number", "", "| Measure | Value |", "|---|---|",
            f"| Inbound to Main Number | {f['front_door_inbound']} |",
            f"| Out of hours | {f['front_door_out_of_hours']} |",
            f"| Hung up before reaching an option line | {f['lost_before_routing']} ({_fmt(f['lost_share_of_hgph_demand_pct'], '%')} of in-hours HGPH callers) |",
            f"| Welcome message before the menu starts | {_fmt(f['welcome_seconds_before_menu_median'], 's')} (option chosen at {_fmt(f['seconds_to_choose_option_median'], 's')}) |",
            f"| Unique callers lost | {f['lost_unique_callers']} (+{f['lost_anonymous_calls']} anonymous) |",
            f"| Lost callers reached by HGPH ≤ {f['callback_hours']}h | {_fmt(f['lost_callers_reached_pct'], '%')} of {f['lost_callers_eligible']} |",
            ""]
    if f["lost_by_stage"]:
        out += ["Where they hung up: " + "; ".join(f"{k}: {v['calls']} (median {_fmt(v['median_sec_before_hangup'], 's')} in)"
                                                   for k, v in f["lost_by_stage"].items()), ""]
    out += ["## All HGPH lines", "",
            "| Line | Group | In-hours offered | Answered | Answer rate | Service level | Queue wait | Fastest answer | Missed | Callback attempted | Unreturned | Outbound |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, m in hm["by_line"].items():
        out.append(f"| {name} | {m['group']} | {m['inbound_in_hours']} | {m['inbound_answered']} | {_fmt(m['answer_rate_pct'], '%')} | "
                   f"{_fmt(m['service_level_pct'], '%')} | {_fmt(m['queue_wait_mean_sec'], 's')} | {_fmt(m['queue_wait_min_sec'], 's')} | {m['inbound_missed_in_hours']} | "
                   f"{_fmt(m['callback_attempt_rate_pct'], '%')} | {m['unreturned_callers']} | {m['outbound_attempts']} |")
    out += ["", "_Queue wait is measured from the moment the caller leaves the Main Number menu. Lines that play their own "
            "recorded welcome after the menu (Opt. 1, Opt. 4, Opt. 5 in Dec 2026) include it in the wait; 'Fastest answer' "
            "approximates that recording's length. Small bases: treat any rate built on fewer than 30 calls as directional._"]
    return "\n".join(out)


# ---------------------------------------------------------------- CLI (local)

def main(argv=None):
    import argparse
    import os
    p = argparse.ArgumentParser(description="Normalize, gate and report on raw Aircall calls JSON.")
    p.add_argument("raw_json", help="File with a JSON list of Aircall call objects (or a tool result containing them)")
    p.add_argument("--start", help="First local date YYYY-MM-DD (default: last full Mon-Sun week)")
    p.add_argument("--end", help="Last local date YYYY-MM-DD")
    p.add_argument("--tz", default=DEFAULT_TZ)
    p.add_argument("--numbers", default="", help="Comma-separated Aircall number ids (default: all HGPH lines)")
    p.add_argument("--sla", type=int, default=20)
    p.add_argument("--callback-hours", type=int, default=24)
    p.add_argument("--prior-count", type=int)
    p.add_argument("--out", default=".")
    a = p.parse_args(argv)
    start, end = (a.start, a.end) if a.start and a.end else previous_week(a.tz)
    s, e = window_for(start, end, a.tz)
    with open(a.raw_json) as fh:
        raw = json.load(fh)
    calls = raw if isinstance(raw, list) else _find_calls(raw)[0]
    scope = [int(x) for x in a.numbers.split(",") if x.strip()] or None
    rows = normalize(calls, s, e, a.tz, scope)
    gate = quality_gate(rows, len(calls), s, e, True, a.tz, a.prior_count,
                        fetched_number_ids={(c.get("number") or {}).get("id") for c in calls})
    metrics = hgph_metrics(rows, e, a.sla, a.callback_hours, a.tz)
    os.makedirs(a.out, exist_ok=True)
    tag = f"{start}_to_{end}"
    write_csv(rows, os.path.join(a.out, f"aircall_calls_{tag}.csv"))
    with open(os.path.join(a.out, f"aircall_quality_gate_{tag}.json"), "w") as fh:
        json.dump(gate, fh, indent=2)
    with open(os.path.join(a.out, f"aircall_metrics_{tag}.json"), "w") as fh:
        json.dump(metrics, fh, indent=2)
    with open(os.path.join(a.out, f"aircall_report_{tag}.md"), "w") as fh:
        fh.write(render_hgph_report(metrics, gate, f"{start} to {end}"))
    print(json.dumps({"gate": gate["overall"], "calls": len(rows), "out": a.out}))
    return 0 if gate["overall"] != "FAIL" else 2


if __name__ == "__main__" and "ipykernel" not in sys.modules and not hasattr(sys, "ps1"):
    sys.exit(main())
