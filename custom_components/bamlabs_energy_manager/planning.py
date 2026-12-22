"""Conservative advisory planning; never calls device services."""
from datetime import datetime
from zoneinfo import ZoneInfo
from math import ceil

def plan_consumers(rows, consumers, config):
    tz=ZoneInfo(config['timezone']); remaining={r['t']:r['feed'] for r in rows}; result=[]
    for x in sorted(consumers,key=lambda x:x.get('priority',50)):
        item={'name':x['name'],'entity':x['entity']}
        if not x.get('flexible',False) or x['entity']==config.get('heater'):
            result.append(dict(item,reason='Nicht verschiebbar / Heizkomfort')); continue
        kw=x.get('kw',0); n=ceil(x.get('minutes',60)/60)
        if kw<=0: result.append(dict(item,reason='Leistung konfigurieren')); continue
        candidates=[]
        for i in range(len(rows)-n+1):
            block=rows[i:i+n]; start=block[0]['t']-3600
            if any(r['t']!=start+3600*(j+1) for j,r in enumerate(block)): continue
            if any(remaining[r['t']]<kw or (config['capacity'] and (r['soc'] is None or r['soc']<max(config['reserve'],x.get('min_soc',0)))) for r in block): continue
            if any(not x.get('start_hour',0)<=datetime.fromtimestamp(r['t']-3600,tz).hour<x.get('end_hour',24) for r in block): continue
            candidates.append((sum(r.get('price',config['price']) for r in block),start,block))
        if candidates:
            _,start,block=min(candidates,key=lambda v:(v[0],v[1]))
            for r in block: remaining[r['t']]-=kw
            result.append(dict(item,start=start,end=block[-1]['t'],energy=kw*n,reason='PV-Überschuss; bei mehreren Fenstern niedriger Bezugspreis als Risikopuffer'))
        else: result.append(dict(item,reason='Kein ausreichend sicherer Überschuss im verfügbaren Prognosezeitraum'))
    return result


def cautious_rows(rows, bounds, timezone):
    """Same proportional PV safety margin for all advisory consumer plans."""
    tz=ZoneInfo(timezone)
    result=[]
    for r in rows:
        day=datetime.fromtimestamp(r['t']-1,tz).date().isoformat()
        b=bounds.get(day,{})
        # Daily lower range is not an hourly guarantee.
        margin=max(0,1-b['low']/b['forecast']) if b.get('low') is not None and b.get('forecast',0)>0 else .25
        result.append({**r,'feed':max(0,r['feed']-r['pv']*margin)})
    return result
