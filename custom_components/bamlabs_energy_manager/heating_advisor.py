"""Read-only heating estimates; no device commands or tariff optimization."""
from datetime import datetime, timedelta, time
from math import isfinite
from statistics import mean
from zoneinfo import ZoneInfo
import re


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)


def heating_advice(hours, loads, bounds, rows, cfg, now, stale=False):
    hidden = cfg.get('hidden_sections', [])
    tz = ZoneInfo(cfg['timezone'])
    start = now.timestamp()
    today = now.astimezone(tz).date()
    result = {'as_of': int(start)}
    if 'Heizkostenvergleich' not in hidden:
        heat = cfg['heat_comparison_kwh']
        rate = cfg['finance_reference_price'] if cfg['finance_reference_price'] >= 0 else cfg['price']
        cop = cfg['heat_cop']
        kg = heat / (cfg['pellet_heat_value'] * cfg['pellet_efficiency'])
        pellet = cfg['pellet_price_kg']
        result['costs'] = {'heat': heat, 'rate': rate, 'cop': cop, 'electric': heat,
                           'pump': heat/cop, 'pellets': kg, 'electric_cost': heat*rate,
                           'pump_cost': heat/cop*rate, 'pellet_cost': kg*pellet if pellet > 0 else None}
    if 'Wärmebedarfsprognose' not in hidden:
        coeff = cfg['heat_loss_kw_k']
        bins = {}
        if coeff <= 0 and re.search(r'elektro|direkt|infrarot|nachtspeicher', cfg.get('heater_type',''), re.I):
            unique = {r['t']: r for r in rows if number(r.get('t')) and r['t']+3600 <= start
                      and number(r.get('a')) and r['a'] >= 0 and number(r.get('temp'))}
            for r in sorted(unique.values(), key=lambda r:r['t']):
                bins.setdefault(int(r['temp']//5)*5, []).append(r['a'])
        mode = 'manual' if coeff > 0 else 'learned' if any(len(v)>=5 for v in bins.values()) else 'missing'
        dates = []
        for offset in range(3):
            day = today + timedelta(days=offset)
            begin = max(start, datetime.combine(day, time.min, tz).timestamp())
            stop = int(datetime.combine(day+timedelta(days=1), time.min, tz).timestamp())
            covered = total = 0.0
            for end in range(int(begin)//3600*3600+3600, stop+1, 3600):
                temp = hours.get(str(end), {}).get('temp')
                if stale or not number(temp): continue
                group = bins.get(int(temp//5)*5, [])
                estimate = max(0, cfg['heat_balance']-temp)*coeff if mode=='manual' else mean(group[-200:]) if len(group)>=5 else None
                if estimate is None: continue
                dt = (end-max(begin,end-3600))/3600
                covered += dt
                total += estimate*dt
            expected = (stop-begin)/3600
            dates.append({'date':day.isoformat(), 'hours':round(covered,2), 'expected':round(expected,2),
                          'heat':round(total,2) if covered else None, 'complete':abs(covered-expected)<1e-6})
        result['demand'] = {'mode':mode, 'days':dates, 'stale':stale}
    if 'PV-Heizfenster' not in hidden:
        windows = []
        known = 0
        threshold = cfg['heat_pv_min']
        first = int(start//3600)*3600 + (3600 if start%3600 else 0)
        for begin in range(first, first+48*3600, 3600):
            end = begin+3600
            hour = hours.get(str(end), {})
            pv, load = hour.get('smart',hour.get('p')), loads.get(str(end))
            if stale or not (number(pv) and pv>=0 and number(load) and load>=0): continue
            known += 1
            b = bounds.get(datetime.fromtimestamp(end-1,tz).date().isoformat(), {})
            low, forecast = b.get('low'), b.get('forecast')
            factor = max(0,min(1,low/forecast)) if number(low) and number(forecast) and forecast>0 else .75
            surplus = max(0,pv*factor-load)
            if surplus < threshold: continue
            if windows and windows[-1]['end']==begin:
                w=windows[-1]; w['end']=end; w['energy']+=surplus; w['min_kw']=min(w['min_kw'],surplus)
            else:
                windows.append({'start':begin,'end':end,'energy':surplus,'min_kw':surplus})
        for w in windows:
            w['energy']=round(w['energy'],2); w['min_kw']=round(w['min_kw'],2)
        result['pv']={'windows':sorted(windows,key=lambda w:(-w['energy'],w['start']))[:8],
                      'known':known,'threshold':threshold,'stale':stale}
    return result
