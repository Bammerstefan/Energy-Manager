"""Read-only hourly self-consumption simulation, no device services."""
from datetime import datetime
from math import isfinite
from zoneinfo import ZoneInfo

def simulate(hours, loads, factors, config, soc, now, prices=None):
    cap=config['capacity']; reserve=cap*config['reserve']/100
    if cap and (soc is None or not isfinite(soc) or not 0<=soc<=100): return {'reason':'Batterieladestand fehlt'}
    if not hours: return {'reason':'Wetterprognose fehlt'}
    energy=cap*(soc or 0)/100; eff=config['battery_efficiency']**0.5
    limit=config['battery_power']; rows=[]; days={}; tz=ZoneInfo(config['timezone']); end=int(now.timestamp())//3600*3600+7200
    reason=None
    for ts,h in sorted(hours.items(),key=lambda x:int(x[0])):
        t=int(ts)
        if t<end: continue
        if ts not in loads:
            reason="Verbrauchsprognose unvollständig"; break
        if prices is not None and t not in prices:
            reason="Dynamischer Stundenpreis fehlt"; break
        price=config["price"] if prices is None else prices[t]
        raw=h['p']; load=loads[ts]; f,n=factors.get(h['class'],[1,0]); pv=h.get('smart',raw*f if n>=5 else raw)
        if not all(isfinite(x) and x>=0 for x in (pv,load)): break
        surplus=max(0,pv-load); deficit=max(0,load-pv)
        charge=min(surplus,limit,max(0,cap-energy)/eff); discharge=min(deficit,limit,max(0,energy-reserve)*eff)
        energy+=charge*eff-discharge/eff
        imp=deficit-discharge; exp=surplus-charge
        cost=imp*price-exp*config['feed_price']; baseline=deficit*price-surplus*config['feed_price']
        d=datetime.fromtimestamp(t-3600,tz).date().isoformat(); r=days.setdefault(d,dict(hours=0,pv=0,load=0,grid=0,feed=0,cost=0,baseline=0))
        for k,v in dict(hours=1,pv=pv,load=load,grid=imp,feed=exp,cost=cost,baseline=baseline).items(): r[k]+=v
        rows.append(dict(t=t,pv=pv,load=load,grid=imp,feed=exp,soc=energy/cap*100 if cap else None,cost=cost,price=price))
    return {'days':days,'rows':rows,'reason':reason or (None if rows else 'Noch keine lückenlose Verbrauchsprognose ab nächster voller Stunde')}
