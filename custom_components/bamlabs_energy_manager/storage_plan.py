"""Read-only heuristic battery planning. Hourly energy in kWh, prices EUR/kWh."""
from math import isfinite

def storage_plan(rows,c,soc,allow_grid=False):
    cap=c['capacity']; limit=c['battery_power']; eff=c['battery_efficiency']**.5
    if not rows or cap<=0 or soc is None or not isfinite(soc) or not 0<=soc<=100:
        return {'rows':[], 'reason':'Speicher oder vollständige Prognose fehlt'}
    low=cap*c['reserve']/100; high=cap*c['storage_max_soc']/100
    energy=cap*soc/100; wear=c['storage_wear']; out=[]
    for i,r in enumerate(rows):
        future=rows[i+1:i+25]; price=r['price']; pv=r['pv']; load=r['load']
        deficit=max(0,load-pv); surplus=max(0,pv-load)
        net_need=max(0,sum(x['load']-x['pv'] for x in future))
        target=min(high,low+min(cap*c['storage_weather_reserve']/100,net_need/eff))
        charge=min(surplus,limit,max(0,high-energy)/eff); energy+=charge*eff
        gridcharge=0; discharge=0; reason='PV laden' if charge else 'Keine Speicheraktion'
        expensive=[x for x in future if x['load']>x['pv'] and x['price']>price/(eff*eff)+wear]
        # Only buy for forecast expensive deficits; reserve room for expected PV surplus.
        demand=sum(x['load']-x['pv'] for x in expensive)
        room_for_pv=sum(max(0,x['pv']-x['load']) for x in future[:6])*eff
        if allow_grid and expensive and price>=0 and c['dynamic_tariff'] and not surplus:
            desired=min(high,max(target,low+demand/eff),max(low,high-room_for_pv))
            gridcharge=min(limit,max(0,desired-energy)/eff)
        if gridcharge>1e-8:
            energy+=gridcharge*eff; reason='Günstiger Tarif vor teureren Bedarfsstunden'
        elif deficit:
            floor=target if expensive else low
            discharge=min(deficit,limit,max(0,energy-floor)*eff); energy-=discharge/eff
            reason='Hausbedarf aus Speicher' if discharge else 'Reserve halten'
        imp=deficit-discharge+gridcharge; exp=surplus-charge
        cost=imp*price-exp*c['feed_price']; wear_cost=(charge+gridcharge+discharge)*wear/2
        out.append(dict(t=r['t'],soc=energy/cap*100,reserve=target/cap*100,charge=charge,gridcharge=gridcharge,discharge=discharge,grid=imp,feed=exp,cost=cost,wear=wear_cost,reason=reason))
    return {'rows':out,'cost':sum(r['cost'] for r in out),'wear':sum(r['wear'] for r in out),'gridcharge':sum(r['gridcharge'] for r in out),'end_soc':out[-1]['soc']}
