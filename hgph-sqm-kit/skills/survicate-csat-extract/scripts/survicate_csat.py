"""Survicate CSAT reader for the HGPH SQM kit (read-only).

Runs inside the Composio remote workbench, where `run_composio_tool` is defined.
Same calls as the AnchorEd QM dashboard's `survicate_csat` dataset, which works
in production: named account, rate-limit retry, last response from the survey list.
Stdlib only. Dates are local Asia/Manila; end dates are exclusive.
"""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

ACCOUNT = "anchored-survicate"
TZ_SUFFIX = "T00:00:00+08:00"
TOOL_RESULTS = "SURVICATE_MCP_GET_QUESTION_RESULTS"
TOOL_SURVEYS = "SURVICATE_MCP_LIST_SURVEYS"

# function: (question id, survey id)
QUESTIONS = {
    "Testing consultation": (3340477, "c90f6244459ea5a9"),
    "HS Connect coaching": (3290249, "18fca020540dabbc"),
    "In-person open house": (3310683, "031afdd02c3cdfad"),
    "Virtual open house": (3310664, "40890a6076c99cc2"),
    "Year-end experience": (2856439, "8d0a5a4fba363a47"),
    "Student online class": (2582813, "5cfc02e901046ffa"),
    "Workshops": (3398636, "e991e0bff4370b54"),
    "Orientation": (3310626, "9a4372fd5d4243ee"),
    "Onboarding support": (2830634, "61f0355966397732"),
    "Re-enrollment": (2900878, "34a4eba37d3f1207"),
}
NPS_QUESTIONS = {"re-enrollment": 3541213, "year-end": 3541258}
TARGET = 4.5
NPS_MIN_N = 30
SMALL_BASE = 10


def _unwrap(r):
    d = r.get("data", r) if isinstance(r, dict) else {}
    if isinstance(d, dict) and isinstance(d.get("data"), dict):
        return d["data"]
    return d if isinstance(d, dict) else {}


def _call(run_tool, tool, args):
    """Call a Survicate tool on the named account, waiting out rate limits (up to 3 retries)."""
    for attempt in range(4):
        r, e = run_tool(tool, args, account=ACCOUNT)
        if e and "rate_limited" in str(e) and attempt < 3:
            m = re.search(r"retry_after_seconds\D+(\d+)", str(e))
            time.sleep(min(40, int(m.group(1)) + 1 if m else 20))
            continue
        if e:
            raise RuntimeError(f"Survicate {tool} failed: {str(e)[:200]}")
        return _unwrap(r)


def question_result(run_tool, qid, start, end):
    d = _call(run_tool, TOOL_RESULTS, {"question_id": qid, "date_from": start + TZ_SUFFIX,
                                         "date_to": end + TZ_SUFFIX})
    return {"score": (d.get("average") or {}).get("score"), "n": int(d.get("answered_count") or 0),
            "nps": d.get("score")}


def _pool(by_function):
    rated = [v for v in by_function.values() if v.get("score") and v.get("n")]
    n = sum(v["n"] for v in rated)
    return (round(sum(v["score"] * v["n"] for v in rated) / n, 2) if n else None), n


def scores_for_periods(run_tool, periods):
    """periods: {key: (start, end)} -> {key: {function: {score, n}}}, 4 requests in parallel."""
    jobs = [(name, qid, key) for name, (qid, _) in QUESTIONS.items() for key in periods]
    out = {key: {} for key in periods}
    errors = []

    def one(job):
        name, qid, key = job
        try:
            return name, key, question_result(run_tool, qid, *periods[key]), None
        except Exception as exc:  # keep going; report the gap
            return name, key, {"score": None, "n": 0}, f"{name} {key}: {exc}"

    with ThreadPoolExecutor(4) as ex:
        for name, key, v, err in ex.map(one, jobs):
            if v["score"] is not None and v["n"]:
                v["score"] = round(v["score"], 2)
                v["below_target"] = v["score"] < TARGET
            else:
                v["score"] = None
            out[key][name] = {k: v[k] for k in v if k != "nps"}
            if err:
                errors.append(err)
    return out, errors


def last_responses(run_tool):
    """Survey id -> last_response_at, from the survey list (archived and active)."""
    last = {}
    for status in ("archived", None):
        args = {"limit": 100}
        if status:
            args["status"] = status
        try:
            for s in _call(run_tool, TOOL_SURVEYS, args).get("surveys") or []:
                if s.get("last_response_at"):
                    last[s["id"]] = s["last_response_at"]
        except Exception:
            pass
    return last


def csat_summary(run_tool, today, year_start=None, months_back=3):
    """CSAT for the year to date, each of the last `months_back` months (current month partial)
    and the last 7 days. `today` is the last local day to include (YYYY-MM-DD)."""
    t = datetime.strptime(today, "%Y-%m-%d").date()
    end = (t + timedelta(days=1)).isoformat()
    periods = {"ytd": (year_start or f"{t.year}-01-01", end),
               "last7": ((t - timedelta(days=6)).isoformat(), end)}
    month_keys = []
    y, m = t.year, t.month
    for i in range(months_back - 1, -1, -1):
        mm, yy = m - i, y
        while mm < 1:
            mm += 12
            yy -= 1
        s = f"{yy}-{mm:02d}-01"
        ny, nm = (yy + 1, 1) if mm == 12 else (yy, mm + 1)
        e = min(f"{ny}-{nm:02d}-01", end)
        periods[s[:7]] = (s, e)
        month_keys.append(s[:7])

    res, errors = scores_for_periods(run_tool, periods)
    last = last_responses(run_tool)

    functions = []
    last_full = month_keys[-2] if len(month_keys) > 1 else month_keys[-1]
    for name, (_, sid) in QUESTIONS.items():
        y_ = res["ytd"][name]
        lm = res[last_full][name]
        functions.append({"function": name, "ytd": y_["score"], "ytd_n": y_["n"],
                          "last_month": lm["score"], "last_month_n": lm["n"],
                          "below_target": bool(y_["score"] and y_["score"] < TARGET),
                          "last_response": last.get(sid)})
    months = []
    for k in month_keys:
        sc, n = _pool(res[k])
        months.append({"month": k, "score": sc, "n": n, "partial": k == month_keys[-1]})
    ytd_score, ytd_n = _pool(res["ytd"])
    _, last7_n = _pool(res["last7"])
    if not last7_n:  # _pool ignores functions with no score; count ratings directly
        last7_n = sum(v["n"] for v in res["last7"].values())

    nps = {}
    for name, qid in NPS_QUESTIONS.items():
        try:
            r = question_result(run_tool, qid, periods["ytd"][0], end)
            nps[name] = {"score": r["nps"] if r["n"] >= NPS_MIN_N else None, "n": r["n"]}
        except Exception as exc:
            nps[name] = {"score": None, "n": 0, "error": str(exc)[:200]}

    notes, status = [], "PASS"
    if errors:
        status = "FAIL" if len(errors) >= len(QUESTIONS) * len(periods) // 2 else "WARN"
        notes += errors[:5]
    last_any = max((f["last_response"] for f in functions if f["last_response"]), default=None)
    if not last7_n:
        status = "WARN" if status == "PASS" else status
        notes.append(f"No ratings in the last 7 days (last response {(last_any or 'unknown')[:10]});"
                     " check whether collection was switched off")
    for f in functions:
        if 0 < f["last_month_n"] < SMALL_BASE:
            notes.append(f"{f['function']}: only {f['last_month_n']} ratings in {last_full} (small base)")

    return {"window": {"from": periods["ytd"][0], "to": today, "ytd": ytd_score, "ytd_n": ytd_n,
                       "last7_n": last7_n, "last_response": last_any, "last_full_month": last_full},
            "functions": functions, "months": months, "nps": nps,
            "checks": {"status": status, "notes": notes}}


if __name__ == "__main__":
    print(json.dumps({"questions": QUESTIONS, "nps": NPS_QUESTIONS}, indent=2))
