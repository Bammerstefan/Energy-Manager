"""Informational battery forecast, independent of tariffs and device control."""
from datetime import datetime, timedelta, time
from math import isfinite, ceil, sqrt
from zoneinfo import ZoneInfo


def _num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def _hour(end, hours, loads, bounds, tz, cautious=False):
    key = str(end)
    h = hours.get(key)
    load = loads.get(key)
    if not isinstance(h, dict):
        return None
    pv = h.get("smart", h.get("p"))
    if not (_num(pv) and pv >= 0 and _num(load) and load >= 0):
        return None
    if cautious:
        b = bounds.get(datetime.fromtimestamp(end - 1, tz).date().isoformat(), {})
        low, forecast = b.get("low"), b.get("forecast")
        factor = max(0, min(1, low / forecast)) if _num(low) and _num(forecast) and forecast > 0 else .75
        pv *= factor
    return pv, load


def _step(energy, pv, load, dt, low, high, limit, eff):
    # pv and load are whole-hour kWh, dt is fraction of an hour remaining.
    charge_rate = min(max(0, pv - load), limit)
    discharge_rate = min(max(0, load - pv), limit)
    charge = min(charge_rate * dt, max(0, high - energy) / eff)
    discharge = min(discharge_rate * dt, max(0, energy - low) * eff)
    new = energy + charge * eff - discharge / eff
    return new, max(0, (load - pv) * dt - discharge), charge_rate, discharge_rate


def outlook(hours, loads, bounds, cfg, soc, now, stale=False, forecast_enabled=True, reserve_enabled=True):
    """Use only contiguous hourly energy forecasts; never invent missing values."""
    cap, low_pct, high_pct = cfg.get("capacity"), cfg.get("reserve"), cfg.get("storage_max_soc", 100)
    limit, efficiency = cfg.get("battery_power"), cfg.get("battery_efficiency")
    result = {"rows": [], "as_of": int(now.timestamp()), "reason": None}
    if not _num(cap) or cap <= 0:
        return {**result, "reason": "Kein Speicher konfiguriert"}
    if not all(_num(v) for v in (low_pct, high_pct, limit, efficiency)) or not (0 <= low_pct < high_pct <= 100 and limit > 0 and 0 < efficiency <= 1):
        return {**result, "reason": "Speichergrenzen, Leistung oder Wirkungsgrad prüfen"}
    if stale:
        return {**result, "reason": "Wetterprognose ist veraltet"}
    if not hours or not loads:
        return {**result, "reason": "Solar- oder Verbrauchsprognose fehlt"}
    tz = ZoneInfo(cfg["timezone"])
    low, high, eff = cap * low_pct / 100, cap * high_pct / 100, sqrt(efficiency)
    start = now.timestamp()
    end_first = int(start) // 3600 * 3600 + 3600
    tomorrow = now.astimezone(tz).date() + timedelta(days=1)
    midnight = int(datetime.combine(tomorrow, time.min, tz).timestamp())
    next_midnight = int(datetime.combine(tomorrow + timedelta(days=1), time.min, tz).timestamp())
    result.update(low=low_pct, high=high_pct, tomorrow=tomorrow.isoformat())
    valid_soc = _num(soc) and 0 <= soc <= 100
    if forecast_enabled and valid_soc:
        normal = cautious = cap * soc / 100
        events = {"reserve": start if normal <= low else None,
                  "full": start if normal >= high else None, "grid": None,
                  "cautious_reserve": start if normal <= low else None}
        result["rows"].append({"t": start, "soc": soc, "cautious_soc": soc, "grid": 0.0})
        until = max(end_first + 47 * 3600, next_midnight)
        for end in range(end_first, until + 1, 3600):
            nominal = _hour(end, hours, loads, bounds, tz)
            lower = _hour(end, hours, loads, bounds, tz, True)
            if nominal is None or lower is None:
                result["reason"] = "Prognoselücke: Ausblick endet vor der fehlenden Stunde"
                break
            begin = max(start, end - 3600)
            dt = (end - begin) / 3600
            old, old_c = normal, cautious
            normal, grid, charge, discharge = _step(normal, *nominal, dt, low, high, limit, eff)
            cautious, grid_c, _, discharge_c = _step(cautious, *lower, dt, low, high, limit, eff)
            if events["full"] is None and old < high and normal >= high - 1e-8 and charge > 0:
                events["full"] = min(end, begin + (high - old) / (charge * eff) * 3600)
            if events["reserve"] is None and old > low and normal <= low + 1e-8 and discharge > 0:
                events["reserve"] = min(end, begin + (old - low) / (discharge / eff) * 3600)
            if events["cautious_reserve"] is None and old_c > low and cautious <= low + 1e-8 and discharge_c > 0:
                events["cautious_reserve"] = min(end, begin + (old_c - low) / (discharge_c / eff) * 3600)
            if events["grid"] is None and grid > 1e-8:
                # A power bottleneck implies immediate grid import, otherwise at reserve.
                deficit = max(0, nominal[1] - nominal[0])
                events["grid"] = begin if deficit > limit or old <= low else min(end, begin + (old - low) / (discharge / eff) * 3600)
            result["rows"].append({"t": end, "soc": round(normal / cap * 100, 2),
                                   "cautious_soc": round(cautious / cap * 100, 2), "grid": round(grid, 4),
                                   "cautious_grid": round(grid_c, 4)})
        result["events"] = {k: round(v) if v is not None else None for k, v in events.items()}
        result["covered_until"] = result["rows"][-1]["t"]
        result["soc"] = soc
    elif forecast_enabled:
        result["reason"] = "Aktueller Akku-Ladestand fehlt oder ist ungültig"

    if reserve_enabled:
        # Minimum starting SOC for the complete next local day under cautious PV.
        # Backwards reachability with bounded charge/discharge rates and losses.
        slots = [_hour(t, hours, loads, bounds, tz, True) for t in range(midnight + 3600, next_midnight + 1, 3600)]
        if not slots or any(s is None for s in slots):
            result["target"] = {"reason": "Für morgen fehlen vollständige Stundenwerte"}
        else:
            required = low
            power_limited = capacity_limited = False
            for pv, load in reversed(slots):
                if load > pv:
                    deficit = load - pv
                    power_limited |= deficit > limit + 1e-8
                    required += min(deficit, limit) / eff
                    capacity_limited |= required > high + 1e-8
                    required = min(high, required)
                else:
                    required = max(low, required - min(pv - load, limit) * eff)
            target = min(high_pct, max(low_pct, ceil(required / cap * 100 - 1e-9)))
            projected = next((r["cautious_soc"] for r in result["rows"] if r["t"] == midnight), None)
            result["target"] = {"soc": target, "projected": projected,
                                "pv": round(sum(pv for pv, _ in slots), 2),
                                "load": round(sum(load for _, load in slots), 2),
                                "hours": len(slots), "capacity_limited": capacity_limited,
                                "power_limited": power_limited}
    return result
