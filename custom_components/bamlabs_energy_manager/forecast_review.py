"""Read-only comparison of issued daily forecasts with verified full-day meter totals."""
from datetime import date, timedelta
from math import isfinite
from zoneinfo import ZoneInfo


def _value(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) and value >= 0


def _key(row, first, today):
    if not isinstance(row, dict):
        return None
    h = row.get("horizon")
    if type(h) is not int or h not in (0, 1, 2):
        return None
    try:
        d = date.fromisoformat(row["day"])
    except (KeyError, TypeError, ValueError):
        return None
    if not first <= d < today or not _value(row.get("forecast")):
        return None
    return d.isoformat(), h


def review(verified, issued, timezone, now, days=30):
    """Only completed local calendar days. Never turn incomplete meter rows into zero."""
    if days not in (7, 30, 90):
        raise ValueError("invalid review period")
    today = now.astimezone(ZoneInfo(timezone)).date()
    first = today - timedelta(days=days)
    matched = {}
    for row in verified:
        key = _key(row, first, today)
        if key is not None and _value(row.get("actual")):
            # One original issued forecast per date/horizon, even after duplicate imports.
            matched.setdefault(key, {"day": key[0], "forecast": row["forecast"], "actual": row["actual"]})
    pending = set()
    for row in issued:
        key = _key(row, first, today)
        if key is not None and key not in matched:
            pending.add(key)
    horizons = {}
    for h in range(3):
        records = sorted((r for k, r in matched.items() if k[1] == h), key=lambda r: r["day"])
        n = len(records)
        forecast = sum(r["forecast"] for r in records)
        actual = sum(r["actual"] for r in records)
        absolute = sum(abs(r["forecast"] - r["actual"]) for r in records)
        waiting = sum(k[1] == h for k in pending)
        horizons[str(h)] = {
            "count": n, "pending": waiting, "other": days - n - waiting,
            "forecast": round(forecast, 3) if n else None,
            "actual": round(actual, 3) if n else None,
            "mae": round(absolute / n, 3) if n else None,
            "bias": round((forecast - actual) / n, 3) if n else None,
            "wape": round(100 * absolute / actual, 2) if actual > 0 else None,
            "rows": [{**r, "error": round(r["forecast"] - r["actual"], 3)} for r in records],
        }
    return {"days": days, "from": first.isoformat(), "to": (today-timedelta(days=1)).isoformat(), "horizons": horizons}
