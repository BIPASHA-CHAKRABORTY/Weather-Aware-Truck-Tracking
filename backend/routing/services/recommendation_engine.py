"""Route metrics and the assignment's lexicographic recommendation.

Priority: fewest Severe miles, fewest High miles, lowest average risk,
shortest travel time. Two safety gates run *before* that ordering (they are
not part of any score):
  1. A route containing No Travel miles cannot legally/safely be driven, so it
     is never recommended.
  2. A route with missing forecast data is ranked after fully-forecast routes,
     so "unknown" is never treated as "safe".
"""
from .risk_engine import Risk

MILE_PRECISION = 1  # differences under 0.1 mi are ties
RISK_PRECISION = 3


def summarize(checkpoints):
    """Risk miles from segment lengths (never from checkpoint counts)."""
    miles = {level.key: 0.0 for level in Risk}
    unknown = weighted = 0.0
    for cp in checkpoints:
        length = cp["segment_miles"]
        level = cp["overall_risk"]
        if level is None:
            unknown += length
            continue
        miles[Risk(level).key] += length
        weighted += level * length
    known = sum(miles.values())
    present = [level for level in Risk if miles[level.key] > 0]
    worst = max(present) if present else None
    if worst == Risk.NO_TRAVEL:
        status = "no_travel"
    elif worst == Risk.SEVERE:
        status = "severe"
    elif worst is None or unknown > 0.05:
        status = "incomplete"
    else:
        status = worst.key
    return {
        "risk_miles": miles,
        "unknown_miles": unknown,
        "average_risk": weighted / known if known else None,
        "safety_status": status,
        "unsafe": status in ("no_travel", "severe"),
    }


def _tier(route):
    if route["risk_miles"]["no_travel"] > 0:
        return 2
    if route["unknown_miles"] > 0.05:
        return 1
    return 0


def _criteria(route):
    avg = route["average_risk"]
    return (
        round(route["risk_miles"]["severe"], MILE_PRECISION),
        round(route["risk_miles"]["high"], MILE_PRECISION),
        round(avg, RISK_PRECISION) if avg is not None else float("inf"),
        round(route["duration_seconds"] / 60),
    )


def _sort_key(route):
    tier = _tier(route)
    gate = 0.0
    if tier == 2:  # all-unsafe fallback ordering: least No Travel first
        gate = round(route["risk_miles"]["no_travel"], MILE_PRECISION)
    return (tier, gate, *_criteria(route))


CRITERIA_TEXT = (
    ("fewest Severe miles", "severe miles", lambda v: f"{v:.1f} mi"),
    ("fewest High miles", "high-risk miles", lambda v: f"{v:.1f} mi"),
    ("lowest average risk", "average risk", lambda v: f"{v:.2f}"),
    ("shortest travel time", "travel time", lambda v: f"{int(v) // 60}h {int(v) % 60:02d}m"),
)


def _versus(winner, other):
    if _tier(winner) < _tier(other):
        if _tier(other) == 2:
            return f"{other['name']} has {other['risk_miles']['no_travel']:.1f} mi of No Travel conditions."
        return f"{other['name']} is missing forecast data for {other['unknown_miles']:.1f} mi."
    if _tier(winner) == 2:
        a, b = (round(r["risk_miles"]["no_travel"], MILE_PRECISION) for r in (winner, other))
        if a != b:
            return f"It has fewer No Travel miles than {other['name']} ({a:.1f} vs {b:.1f})."
    for (priority, noun, fmt), a, b in zip(CRITERIA_TEXT, _criteria(winner), _criteria(other)):
        if a != b:
            return f"Beats {other['name']} on {priority}: {noun} {fmt(a)} vs {fmt(b)}."
    return f"Ties with {other['name']} on all four priorities."


def rank_routes(routes):
    """Returns (ordered routes, recommendation). Each route needs name,
    risk_miles, unknown_miles, average_risk and duration_seconds."""
    ordered = sorted(routes, key=_sort_key)
    if not ordered:
        return ordered, {"route_id": None, "status": "none", "headline": "No routes to compare.", "reasons": []}
    best = ordered[0]
    reasons = [_versus(best, other) for other in ordered[1:]]

    if _tier(best) == 2:
        status, route_id = "do_not_travel", None
        headline = "Do not depart: every route has No Travel conditions. Delay or reschedule."
        reasons.insert(0, f"{best['name']} has the least No Travel exposure, but it is still not safe to drive.")
    elif best["average_risk"] is None:
        status, route_id, reasons = "unavailable", None, []
        headline = "No recommendation: no forecast is available for this departure time."
    else:
        route_id = best.get("id")
        status = "provisional" if _tier(best) == 1 else "recommended"
        headline = f"{best['name']} is the safest option."
        if status == "provisional":
            headline = f"{best['name']} is the best available, but part of its forecast is missing."
    return ordered, {
        "route_id": route_id,
        "status": status,
        "headline": headline,
        "reasons": reasons,
    }
