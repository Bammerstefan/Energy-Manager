"""Read-only, matched-hour tariff comparison and independent advisory windows."""
from datetime import datetime
from math import ceil
from zoneinfo import ZoneInfo
from .smart_assistant import assistant, number, _device_windows

def price_alerts(cfg, price):
    if not cfg.get('dynamic_tariff') or not number(price):
        return {}
    out = {}
    if cfg.get('notify_tariff_low') and price <= cfg.get('notify_tariff_low_limit', .12):
        out['tariff_low'] = f'Aktueller Stromtarif niedrig: {price:.3f} EUR/kWh.'
    if cfg.get('notify_tariff_high') and price >= cfg.get('notify_tariff_high_limit', .35):
        out['tariff_high'] = f'Aktueller Stromtarif hoch: {price:.3f} EUR/kWh.'
    return out

def tariff_manager(hours, loads, bounds, cfg, soc, now, prices, stale=False):
    tz = ZoneInfo(cfg['timezone'])
    current_end = int(now.timestamp())//3600*3600+3600
    start = current_end
    n = 168
    prices = prices or {}
    rows = [{'t': t, 'price': prices.get(t) if number(prices.get(t)) else None,
             'day': datetime.fromtimestamp(t-3600,tz).date().isoformat()}
            for t in range(start+3600,start+(n+1)*3600,3600)]
    available = [r for r in rows if r['price'] is not None]
    duration = cfg.get('tariff_pro_window_hours',3)
    blocks = [rows[i:i+duration] for i in range(len(rows)-duration+1)]
    blocks = [b for b in blocks if all(r['price'] is not None for r in b)]
    best = []
    used = set()
    for b in sorted(blocks,key=lambda b:sum(r['price'] for r in b)):
        if used.intersection(r['t'] for r in b): continue
        best.append({'start':b[0]['t']-3600,'end':b[-1]['t'],'average':sum(r['price'] for r in b)/duration})
        used.update(r['t'] for r in b)
        if len(best)==3:break
    reference=cfg.get('finance_reference_price',-1)
    if not number(reference) or reference<0: reference=cfg.get('price')
    result={'as_of':int(now.timestamp()),'start':start,'end':start+n*3600,'expected':n,
            'priced_hours':len(available),'current':prices.get(current_end) if number(prices.get(current_end)) else None,
            'cheapest':min(available,key=lambda r:r['price']) if available else None,
            'highest':max(available,key=lambda r:r['price']) if available else None,
            'cheap_hours':sum(r['price']<=cfg.get('notify_tariff_low_limit',.12) for r in available),
            'high_hours':sum(r['price']>=cfg.get('notify_tariff_high_limit',.35) for r in available),
            'rows':rows,'windows':best,'reference':reference,'days':[],'devices':[]}
    if not (cfg.get('tariff_pro_costs',True) or cfg.get('tariff_pro_devices',True)):return result
    model=assistant(hours,loads,bounds,{**cfg,'dynamic_tariff':True,'assistant_devices':False,'assistant_alerts':False},soc,now,prices,stale,horizon=n)
    energy=model['rows']
    result['energy_hours']=len(energy)
    result['reason']=model.get('reason')
    lookup={r['t']:r for r in energy}
    def totals(group):
        matched=[lookup[r['t']] for r in group if r['price'] is not None and r['t'] in lookup]
        count=len(matched)
        out={'expected':len(group),'energy_hours':sum(r['t'] in lookup for r in group),'matched':count,
             'priced_hours':sum(r['price'] is not None for r in group),'dynamic':None,'fixed':None,'difference':None,
             'dynamic_net':None,'fixed_net':None}
        if count:
            out['grid']=sum(r['cautious_grid'] for r in matched)
            out['dynamic']=sum(r['cautious_grid']*r['price'] for r in matched)
            if number(reference):
                out['fixed']=out['grid']*reference
                out['difference']=out['fixed']-out['dynamic']
            if number(cfg.get('feed_price')):
                revenue=sum(r['cautious_feed'] for r in matched)*cfg['feed_price']
                out['dynamic_net']=out['dynamic']-revenue
                if out['fixed'] is not None:out['fixed_net']=out['fixed']-revenue
        return out
    if cfg.get('tariff_pro_costs',True):
        result['totals']=totals(rows)
        result['days']=[{'day':d,**totals([r for r in rows if r['day']==d])} for d in dict.fromkeys(r['day'] for r in rows)]
    if cfg.get('tariff_pro_devices',True):
        near=energy[:48]
        pv={r['entity']:r for r in _device_windows(near,cfg.get('consumers',[]),{**cfg,'assistant_costs':False},tz)}
        for x in sorted(cfg.get('consumers',[]),key=lambda x:x.get('priority',50)):
            if not x.get('flexible') or x['entity']==cfg.get('heater'):continue
            item={'name':x['name'],'entity':x['entity'],'pv':pv.get(x['entity']),'grid':None}
            kw=x.get('kw',0);minutes=x.get('minutes',60)
            if number(kw) and kw>0 and number(minutes) and 1<=minutes<=1440:
                h=ceil(minutes/60);options=[]
                for i in range(len(near)-h+1):
                    b=near[i:i+h]
                    if not all(number(r['price']) for r in b):continue
                    if any(not x.get('start_hour',0)<=datetime.fromtimestamp(r['t']-3600,tz).hour<x.get('end_hour',24) for r in b):continue
                    if cfg.get('capacity') and any(min(r['cautious_soc_start'],r['cautious_soc'])<max(cfg['reserve'],x.get('min_soc',0)) for r in b):continue
                    options.append({'start':b[0]['t']-3600,'end':b[-1]['t'],'energy':kw*h,'cost':kw*sum(r['price'] for r in b)})
                if options:
                    cheapest=min(options,key=lambda b:b['cost'])
                    item['grid']={**cheapest,'difference':options[0]['cost']-cheapest['cost']}
            result['devices'].append(item)
    return result
