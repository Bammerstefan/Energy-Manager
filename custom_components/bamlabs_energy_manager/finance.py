"""Read-only energy cost accounting: archived tariffs vs a reference scenario."""
from collections import defaultdict
from datetime import datetime, date, time, timedelta
from math import isfinite
from zoneinfo import ZoneInfo


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)


def _stamp(value):
    try:
        v = value.timestamp() if hasattr(value, "timestamp") else float(value)
        if v > 1e11:
            v /= 1000
        return int(v) if isfinite(v) and v % 3600 == 0 else None
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def counter_rows(stats, sources, start, end):
    """Recorder sums in current sensor units; reject gaps and negative differences."""
    rows = {}
    for key, (entity, unit) in sources.items():
        factor = .001 if unit == "Wh" else 1
        by_time = {}
        for r in stats.get(entity, []):
            t = _stamp(r.get("start"))
            val = r.get("sum")
            if t is not None and start-3600 <= t < end and number(val):
                by_time[t] = val
        for t, val in by_time.items():
            previous = by_time.get(t-3600)
            if t >= start and previous is not None and val >= previous:
                rows.setdefault(t, {})[key] = (val-previous)*factor
    return rows


def _month(d, offset):
    n = d.year * 12 + d.month - 1 + offset
    return date(n//12, n%12+1, 1)


def _midnight(d, tz):
    return int(datetime.combine(d, time.min, tz).timestamp())


def _summary(rows, expected, ref, feed):
    result = {"expected": expected, "counts": {}, "reference_hours": 0, "net_hours": 0, "tariff_pair_hours": 0}
    counts = result["counts"]
    totals = defaultdict(float)
    def add(key, val):
        totals[key] += val
        counts[key] = counts.get(key, 0) + 1
    for r in rows:
        for k in ("pv", "load", "grid", "feed", "cost", "revenue"):
            if k in r:
                add(k, r[k])
        if "cost" in r and "revenue" in r:
            add("net", r["cost"]-r["revenue"])
            result["net_hours"] += 1
        if ref is not None and "grid" in r and "feed" in r:
            add("ref_cost", r["grid"]*ref)
            add("ref_revenue", r["feed"]*feed)
            result["tariff_pair_hours"] += 1
        if ref is not None and all(k in r for k in ("load","grid","feed")):
            avoided = (r["load"]-r["grid"])*ref
            add("avoided", avoided)
            add("benefit", avoided+r["feed"]*feed)
            result["reference_hours"] += 1
    result.update({k:round(v,5) for k,v in totals.items()})
    return result


def finance(pv, load, history, recorder, cfg, now):
    tz = ZoneInfo(cfg["timezone"])
    today = now.astimezone(tz).date()
    cutoff = int(now.timestamp())//3600*3600
    start = _midnight(_month(today,-24),tz)
    ref = cfg.get("finance_reference_price",-1)
    if ref == -1:
        ref = cfg.get("price")
    ref = ref if number(ref) and ref >= 0 else None
    feed = cfg.get("feed_price",0)
    fixed = cfg.get("finance_fixed_monthly",0)
    investment = cfg.get("finance_investment",0)
    running = cfg.get("finance_annual_running",0)
    rows = {}
    def interval(t):
        return number(t) and t%3600 == 0 and start <= t < cutoff
    for t, r in recorder.items():
        if interval(t):
            rows[t] = {k:v for k,v in r.items() if k in ("pv","load","grid","feed") and number(v) and v >= 0}
    for source,key in ((pv,"pv"),(load,"load")):
        for r in source:
            t,v=r.get("t"),r.get("a")
            if interval(t) and number(v) and v>=0:
                rows.setdefault(t,{}).setdefault(key,v)
    for h in history:
        t=h.get("t")
        if not interval(t):
            continue
        r=rows.setdefault(t,{})
        for k,c in (("grid","cost"),("feed","revenue")):
            v=h.get(k)
            if number(v) and v>=0:
                # Archived price estimates stay paired with the original interval measurement.
                r[k]=v
                value=h.get(c)
                if number(value):
                    r[c]=value
        if r.get("grid")==0:
            r["cost"]=0.0
        if r.get("feed")==0:
            r["revenue"]=0.0
    # Zero measured energy has zero variable cost even without a tariff.
    for r in rows.values():
        if r.get("grid")==0:
            r.setdefault("cost",0.0)
        if r.get("feed")==0:
            r.setdefault("revenue",0.0)
    groups=defaultdict(list)
    years=defaultdict(list)
    days=defaultdict(list)
    for t,r in rows.items():
        d=datetime.fromtimestamp(t,tz).date()
        groups[d.strftime("%Y-%m")].append(r)
        years[d.year].append(r)
        if d.month==today.month and d.year==today.year and d<today:
            days[d].append(r)
    months=[]
    for offset in range(-24,1):
        a,b=_month(today,offset),_month(today,offset+1)
        expected=max(0,(min(cutoff,_midnight(b,tz))-_midnight(a,tz))//3600)
        months.append({"label":a.strftime("%Y-%m"),**_summary(groups[a.strftime("%Y-%m")],expected,ref,feed)})
    yearly=[]
    for y in range(today.year-1,today.year+1):
        expected=max(0,(min(cutoff,_midnight(date(y+1,1,1),tz))-_midnight(date(y,1,1),tz))//3600)
        yearly.append({"label":str(y),**_summary(years[y],expected,ref,feed)})
    # Estimate full calendar month from complete past local days only (DST aware).
    complete_actual=[];complete_ref=[]
    for d, rs in days.items():
        n=(_midnight(d+timedelta(days=1),tz)-_midnight(d,tz))//3600
        s=_summary(rs,n,ref,feed)
        if s["net_hours"]==n:
            complete_actual.append((n,s["cost"],s["revenue"]))
        if s["tariff_pair_hours"]==n:
            complete_ref.append((n,s["ref_cost"],s["ref_revenue"]))
    finished=today.day-1
    estimate={"finished_days":finished,"actual_days":len(complete_actual),"reference_days":len(complete_ref)}
    for mode,samples in (("archive",complete_actual),("reference",complete_ref)):
        if len(samples)>=7 and len(samples)>=.8*finished:
            total_hours=(_midnight(_month(today,1),tz)-_midnight(_month(today,0),tz))//3600
            observed=sum(x[0] for x in samples)
            cost=sum(x[1] for x in samples)*total_hours/observed
            revenue=sum(x[2] for x in samples)*total_hours/observed
            estimate.update(mode=mode,days=len(samples),cost=round(cost,2),revenue=round(revenue,2),
                            bill=round(cost+fixed,2),net=round(cost+fixed-revenue,2))
            break
    trailing=months[-13:-1]
    expected=sum(m["expected"] for m in trailing)
    matched=sum(m["reference_hours"] for m in trailing)
    payback={"investment":investment,"annual_running":running,"matched":matched,"expected":expected}
    if matched:
        benefit=sum(m.get("benefit",0) for m in trailing)
        payback.update(observed_benefit=round(benefit,2),
                       coverage=round(100*matched/expected,1) if expected else None)
        # A separate, explicitly non-seasonal sensitivity scenario, never an actual annual result.
        # Require at least 90 days of equivalent hours and 25% of the year.
        if expected and matched<expected and matched>=max(90*24,expected*.25):
            scenario=benefit*expected/matched
            scenario_net=scenario-running
            payback.update(scenario_benefit=round(scenario,2),scenario_net=round(scenario_net,2),
                           scenario_years=round(investment/scenario_net,2) if investment>0 and scenario_net>0 else None)
    if expected and matched==expected:
        net=benefit-running
        payback.update(annual_benefit=round(benefit,2),annual_net=round(net,2),
                       years=round(investment/net,2) if investment>0 and net>0 else None)
    return {"as_of":cutoff,"reference_price":ref,"feed_price":feed,"fixed_monthly":fixed,
            "months":months,"years":yearly,"estimate":estimate,"payback":payback}
