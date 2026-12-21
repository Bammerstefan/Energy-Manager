"""Read-only, hourly EV charging scenarios, independent of charger controls."""
from datetime import datetime, timedelta, time
from math import isfinite, sqrt
from zoneinfo import ZoneInfo

SECTIONS=('Wallbox-Livestatus','E-Auto-Ladeplanung','Wallbox-Verbrauch')


def num(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v)


def departure(now, zone, clock):
    tz=ZoneInfo(zone)
    h,m=map(int,clock.split(':'))
    # For ambiguous local times use the first occurrence; non-existent local
    # times use the earlier of the two UTC interpretations (conservative).
    for offset in range(3):
        day=now.astimezone(tz).date()+timedelta(days=offset)
        naive=datetime.combine(day,time(h,m))
        ts=min(naive.replace(tzinfo=tz,fold=i).timestamp() for i in (0,1))
        if ts>now.timestamp(): return int(ts)
    raise ValueError('Kein Abfahrtszeitpunkt')


def history_window(now,zone):
    tz=ZoneInfo(zone)
    today=now.astimezone(tz).date()
    return int(datetime.combine(today-timedelta(days=30),time.min,tz).timestamp()),int(datetime.combine(today,time.min,tz).timestamp())


def ev_history(rows,now,zone,reference):
    tz=ZoneInfo(zone)
    a,b=history_window(now,zone)
    days={}
    for t in range(a,b,3600):
        label=datetime.fromtimestamp(t,tz).date().isoformat()
        d=days.setdefault(label,{'date':label,'expected':0,'hours':0,'kwh':None})
        d['expected']+=1
        v=rows.get(t,{}).get('ev')
        if num(v) and v>=0:
            d['hours']+=1;d['kwh']=(d['kwh'] or 0)+v
    for d in days.values():
        if d['kwh'] is not None:d['kwh']=round(d['kwh'],4)
    def summary(data):
        known=[d for d in data if d['kwh'] is not None]
        total=sum(d['kwh'] for d in known) if known else None
        return {'energy':round(total,3) if total is not None else None,
                'hours':sum(d['hours'] for d in data),'expected':sum(d['expected'] for d in data),
                'reference_cost':round(total*reference,2) if total is not None and num(reference) and reference>=0 else None}
    daily=list(days.values())
    return {'days':daily,'week':summary(daily[-7:]),'month':summary(daily),'reference':reference}


def plan_ev(hours,loads,bounds,cfg,now,soc,home_soc,prices,stale=False):
    tz=ZoneInfo(cfg['timezone'])
    deadline=departure(now,cfg['timezone'],cfg['ev_departure'])
    power=cfg['ev_power_kw'];cap=cfg['ev_capacity'];target=cfg['ev_target_soc'];eff=cfg['ev_efficiency']
    result={'deadline':deadline,'soc':soc,'target':target,'slots':0,'known':0,'priced':0}
    if not num(soc) or not 0<=soc<=100:
        return {**result,'reason':'Fahrzeug-Ladestand fehlt'}
    if not all(num(v) for v in (power,cap,target,eff)) or not (power>0 and cap>0 and 0<=target<=100 and 0<eff<=1):
        return {**result,'reason':'Fahrzeugkapazität, Ladeleistung und Wirkungsgrad konfigurieren'}
    need=max(0,(target-soc)*cap/100/eff)
    result.update(required=round(need,3),duration=round(need/power,2))
    if need<=1e-8: return {**result,'reason':'Ladeziel bereits erreicht'}
    if stale:return {**result,'reason':'Wetterprognose veraltet'}
    hc=cfg.get('capacity',0)
    if hc>0 and (not num(home_soc) or not 0<=home_soc<=100):
        return {**result,'reason':'Ladestand des Hausspeichers fehlt'}
    low=hc*cfg.get('reserve',0)/100;high=hc*cfg.get('storage_max_soc',100)/100
    limit=cfg.get('battery_power',0);beff=sqrt(cfg.get('battery_efficiency',1))
    stored=hc*(home_soc or 0)/100
    start=now.timestamp()
    first=int(start//3600)*3600+(3600 if start%3600 else 0)
    full=list(range(first+3600,deadline+1,3600))
    result['slots']=len(full)
    if not full:return {**result,'reason':'Keine volle Ladestunde bis zur nächsten Abfahrt'}
    candidates=[];feed_price=cfg.get('feed_price')
    for t in range(int(start//3600)*3600+3600,full[-1]+1,3600):
        h=hours.get(str(t),{});pv=h.get('smart',h.get('p'));load=loads.get(str(t))
        if not (num(pv) and pv>=0 and num(load) and load>=0):
            result['reason']='Solar- oder Verbrauchsprognose endet vor der Abfahrt'
            break
        d=datetime.fromtimestamp(t-1,tz).date().isoformat();b=bounds.get(d,{})
        lo,forecast=b.get('low'),b.get('forecast')
        factor=max(0,min(1,lo/forecast)) if num(lo) and num(forecast) and forecast>0 else .75
        surplus=max(0,pv*factor-load);deficit=max(0,load-pv*factor)
        dt=min(1,(t-start)/3600)
        charge=min(surplus,max(0,limit),max(0,high-stored)/beff/dt)
        discharge=min(deficit,max(0,limit),max(0,stored-low)*beff/dt)
        stored+=(charge*beff-discharge/beff)*dt
        if t not in full:continue
        solar=min(power,max(0,surplus-charge))
        price=cfg.get('price') if prices is None else prices.get(t)
        cost=(solar*feed_price+(power-solar)*price)/power if num(feed_price) and num(price) else None
        candidates.append({'t':t,'solar':solar,'unit_cost':cost,'grid_price':price if num(price) else None})
    result['known']=len(candidates);result['priced']=sum(r['unit_cost'] is not None for r in candidates)
    def choose(rows,solar_only=False):
        remaining=need;slots=[]
        for r in rows:
            if remaining<=1e-8:break
            amount=min(power,remaining);fraction=amount/power
            pv=amount if solar_only else r['solar']*fraction
            grid=max(0,amount-pv)
            cost=pv*feed_price+(grid*r['grid_price'] if grid>0 else 0) if num(feed_price) and (grid<=0 or num(r['grid_price'])) else None
            slots.append({'start':r['t']-3600,'end':r['t'],'energy':amount,'pv':pv,'grid':grid,'cost':cost,'minutes':fraction*60})
            remaining-=amount
        def total(k):return round(sum(r[k] for r in slots),4) if all(r[k] is not None for r in slots) else None
        return {'rows':sorted(slots,key=lambda r:r['start']),'energy':total('energy'),'pv':total('pv'),'grid':total('grid'),
                'cost':total('cost'),'missing':round(max(0,remaining),3),'complete':remaining<=1e-8}
    result['solar']=choose([r for r in candidates if r['solar']>=power-1e-8],True)
    result['mixed']=choose(sorted((r for r in candidates if r['unit_cost'] is not None),key=lambda r:(r['unit_cost'],r['t'])))
    return result
