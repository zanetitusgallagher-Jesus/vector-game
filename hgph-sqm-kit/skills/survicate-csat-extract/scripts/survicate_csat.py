"""Survicate CSAT reader for the HGPH SQM kit (read-only).

Runs inside the Composio remote workbench, where `run_composio_tool` is defined.
Stdlib only. Dates are local Asia/Manila; end dates are exclusive.
"""
import json
from datetime import date, datetime, timedelta

TZ_SUFFIX = "T00:00:00+08:00"
TOOL = "SURVICATE_MCP_GET_QUESTION_RESULTS"

QUESTIONS = {
    "Testing consultation": 3340477,
    "HS Connect coaching": 3290249,
    "In-person open house": 3310683,
    "Virtual open house": 3310664,
    "Year-end experience": 2856439,
    "Student online class": 2582813,
    "Workshops": 3398636,
    "Orientation": 3310626,
    "Onboarding support": 2830634,
    "Re-enrollment": 2900878,
}
NPS_QUESTIONS = {"re-enrollment": 3541213, "year-end": 3541258}
TARGET = 4.5
NPS_MIN_N = 30


def _data(resp):
    """Unwrap the Composio response to Survicate's data object."""
    if isinstance(resp, tuple):
        resp = resp[0]
    if isinstance(resp, dict):
        for key in ("data", "response_data"):
            if isinstance(resp.get(key), dict):
                inner = resp[key]
                return inner.get("data", inner) if isinstance(inner.get("data"), dict) else inner
    return resp or {}


def question_result(run_tool, qid, start, end):
    resp = run_tool(TOOL, {"question_id": qid, "date_from": start + TZ_SUFFIX, "date_to": end + TZ_SUFFIX})
    d = _data(resp)
    avg = d.get("average") or {}
    score = avg.get("score") if isinstance(avg, dict) else None
    n = d.get("answered_count") or d.get("answers_count") or 0
    return {"score": score, "n": int(n or 0), "nps": d.get("score")}


def period_scores(run_tool, start, end):
    by_function, errors = {}, []
    for name, qid in QUESTIONS.items():
        try:
            by_function[name] = question_result(run_tool, qid, start, end)
        except Exception as exc:  # keep going; report the gap
            by_function[name] = {"score": None, "n": 0}
            errors.append(f"{name}: {exc}")
    rated = [v for v in by_function.values() if v["score"] is not None and v["n"]]
    total_n = sum(v["n"] for v in rated)
    overall = round(sum(v["score"] * v["n"] for v in rated) / total_n, 2) if total_n else None
    for v in by_function.values():
        if v["score"] is not None:
            v["score"] = round(v["score"], 2)
            v["below_target"] = v["score"] < TARGET
    return {"period": [start, end], "overall": overall, "ratings": total_n,
            "by_function": by_function, "errors": errors}


def last_rating_date(run_tool, today, weeks=8):
    """Find the latest day with a rating: step back a week at a time, then day by day
    inside the first week that has ratings. At most weeks + 7 periods (10 calls each)."""
    t = datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=1)
    for w in range(1, weeks + 1):
        ws, we = t - timedelta(days=7 * w), t - timedelta(days=7 * (w - 1))
        if period_scores(run_tool, ws.isoformat(), we.isoformat())["ratings"]:
            for i in range(1, 8):
                d = we - timedelta(days=i)
                if period_scores(run_tool, d.isoformat(), (d + timedelta(days=1)).isoformat())["ratings"]:
                    return d.isoformat()
    return None


def csat_summary(run_tool, year_start, last_month, prior_month, mtd_start, today, find_last_date=True):
    end = (datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=1)).isoformat()
    out = {
        "ytd": period_scores(run_tool, year_start, end),
        "last_month": period_scores(run_tool, *last_month),
        "prior_month": period_scores(run_tool, *prior_month),
        "mtd": period_scores(run_tool, mtd_start, end),
    }
    week_ago = (datetime.strptime(today, "%Y-%m-%d").date() - timedelta(days=6)).isoformat()
    last7 = period_scores(run_tool, week_ago, end)
    out["last7_ratings"] = last7["ratings"]
    # A week with ratings needs no search. Otherwise look back (costs extra requests; pass
    # find_last_date=False when the rate limit is tight).
    out["last_rating_date"] = None if last7["ratings"] or not find_last_date else last_rating_date(run_tool, today)
    nps = {}
    for name, qid in NPS_QUESTIONS.items():
        try:
            r = question_result(run_tool, qid, year_start, end)
            nps[name] = {"score": r["nps"] if r["n"] >= NPS_MIN_N else None, "n": r["n"]}
        except Exception as exc:
            nps[name] = {"score": None, "n": 0, "error": str(exc)}
    out["nps"] = nps
    notes, status = [], "PASS"
    errors = [e for k in ("ytd", "last_month", "prior_month", "mtd") for e in out[k]["errors"]]
    if errors:
        status = "FAIL" if len(errors) >= len(QUESTIONS) else "WARN"
        notes += errors[:5]
    if not last7["ratings"]:
        status = "WARN" if status == "PASS" else status
        notes.append("No ratings in the last 7 days; check whether collection was switched off")
    for name, v in out["last_month"]["by_function"].items():
        if 0 < v["n"] < 10:
            notes.append(f"{name}: only {v['n']} ratings last month (small base)")
    out["checks"] = {"status": status, "notes": notes}
    return out


if __name__ == "__main__":
    print(json.dumps({"questions": QUESTIONS, "nps": NPS_QUESTIONS}, indent=2))
