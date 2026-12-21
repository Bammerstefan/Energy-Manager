"""Read-only, matched-hour evaluation of archived forecasts and load profiles."""
from collections import defaultdict
from datetime import datetime, timedelta
from math import isfinite
from statistics import median
from zoneinfo import ZoneInfo


def _number(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and isfinite(value)


def _records(rows, boundary):
    """Deduplicate completed hours; do not treat missing readings as zero."""
    result = {}
    for row in rows:
        t, a = row.get("t"), row.get("a")
        if not (_number(t) and t >= 0 and t % 3600 == 0 and t <= boundary - 3600
                and _number(a) and a >= 0):
            continue
        result[int(t)] = row
    return sorted(result.values(), key=lambda row: row["t"])


def _metrics(rows):
    n = len(rows)
    actual = sum(r["a"] for r in rows)
    raw = sum(abs(r["p"] - r["a"]) for r in rows)
    learned = sum(abs(r["smart"] - r["a"]) for r in rows)
    def pct(error):
        return round(100 * error / actual, 2) if actual > 0 else None
    return {
        "hours": n,
        "raw_mae": round(raw / n, 3) if n else None,
        "learned_mae": round(learned / n, 3) if n else None,
        "raw_wape": pct(raw),
        "learned_wape": pct(learned),
        # Bounded descriptive score, NOT probability or guaranteed accuracy.
        "raw_score": round(max(0, 100 - 100 * raw / actual), 2) if actual > 0 else None,
        "learned_score": round(max(0, 100 - 100 * learned / actual), 2) if actual > 0 else None,
        "improvement": round(100 * (raw - learned) / raw, 2) if raw > 0 else None,
    }


def _profile(rows, tz, is_weekend):
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        d = datetime.fromtimestamp(row["t"], tz)
        if (d.weekday() >= 5) == is_weekend:
            groups[d.hour][d.date()].append(row["a"])
    output = []
    for hour in range(24):
        # Repeated DST hour counts as one local day, using its mean hourly energy.
        days = [sum(v) / len(v) for v in groups[hour].values()]
        output.append({"hour": hour, "days": len(days),
                       "mean": round(sum(days) / len(days), 3) if len(days) >= 3 else None,
                       "median": round(median(days), 3) if len(days) >= 3 else None})
    eligible = [r for r in output if r["median"] is not None]
    return {"hours": output, "peak": max(eligible, key=lambda x: x["median"]) if eligible else None,
            "quiet": min(eligible, key=lambda x: x["median"]) if eligible else None}


def analyze(pv_rows, load_rows, timezone, now, pv_enabled=True, load_enabled=True):
    tz = ZoneInfo(timezone)
    today = now.astimezone(tz).date()
    boundary = int(now.timestamp()) // 3600 * 3600
    day = lambda r: datetime.fromtimestamp(r["t"], tz).date()
    result = {"periods": {}}
    if pv_enabled:
        pv = _records(pv_rows, boundary)
        trained = [r for r in pv if _number(r.get("p")) and r["p"] >= .2]
        matched = [r for r in trained if _number(r.get("smart")) and r["smart"] >= 0]
        training_days = sorted({day(r) for r in trained})
        result["pv"] = {"learning_days": len(training_days), "training_hours": len(trained),
                        "comparison_days": len({day(r) for r in matched}),
                        "first_day": training_days[0].isoformat() if training_days else None,
                        "last_day": training_days[-1].isoformat() if training_days else None}
    if load_enabled:
        load = _records(load_rows, boundary)
        result["load"] = {"days": len({day(r) for r in load}), "hours": len(load)}
    for duration in (7, 30, 90):
        first = today - timedelta(days=duration - 1)
        period = {}
        if pv_enabled:
            comparisons = [r for r in matched if first <= day(r) <= today]
            groups = defaultdict(list)
            for row in comparisons:
                groups[day(row).isoformat()].append(row)
            period["pv"] = {**_metrics(comparisons), "days": len(groups),
                            "daily": []}
            for offset in range(duration):
                key = (first + timedelta(days=offset)).isoformat()
                v = groups.get(key, [])
                period["pv"]["daily"].append({
                    "day": key, **_metrics(v),
                    "raw": round(sum(r["p"] for r in v), 3) if v else None,
                    "learned": round(sum(r["smart"] for r in v), 3) if v else None,
                    "actual": round(sum(r["a"] for r in v), 3) if v else None})
        if load_enabled:
            recent = [r for r in load if first <= day(r) <= today]
            period["load"] = {"days": len({day(r) for r in recent}), "hours": len(recent),
                              "weekday": _profile(recent, tz, False), "weekend": _profile(recent, tz, True)}
        result["periods"][str(duration)] = period
    return result
