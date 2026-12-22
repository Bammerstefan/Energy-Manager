"""48-hour advisory energy balance. No service calls, no changes to control."""
from datetime import datetime
from math import ceil, isfinite, sqrt
from zoneinfo import ZoneInfo


def number(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v)


def _step(pv,load,energy,cap,reserve,maximum,limit,eff):
    surplus=max(0,pv-load);deficit=max(0,load-pv)
    charge=min(surplus,limit,max(0,maximum-energy)/eff) if cap else 0
    discharge=min(deficit,limit,max(0,energy-reserve)*eff) if cap else 0
    return energy+charge*eff-discharge/eff,deficit-discharge,surplus-charge


def _device_windows(rows,devices,cfg,tz):
    remaining={r['t']:r['cautious_feed'] for r in rows}
    result=[]
    for x in sorted(devices,key=lambda x:x.get('priority',50)):
        if not x.get('flexible') or x['entity']==cfg.get('heater'):continue
        item={'name':x['name'],'entity':x['entity'],'priority':x.get('priority',50)}
        kw=x.get('kw',0);minutes=x.get('minutes',60)
        if not number(kw) or kw<=0 or not number(minutes) or not 1<=minutes<=1440:
            result.append({**item,'reason':'Leistung und Laufzeit konfigurieren'});continue
        n=ceil(minutes/60);allowed=[]
        for i in range(len(rows)-n+1):
            block=rows[i:i+n];start=block[0]['t']-3600
            if any(r['t']!=start+3600*(j+1) for j,r in enumerate(block)):continue
            if any(not x.get('start_hour',0)<=datetime.fromtimestamp(r['t']-3600,tz).hour<x.get('end_hour',24) for r in block):continue
            if cfg['capacity'] and any(min(r['cautious_soc_start'],r['cautious_soc'])<max(cfg['reserve'],x.get('min_soc',0)) for r in block):continue
            allowed.append(block)
        pv=[block for block in allowed if all(remaining[r['t']]+1e-8>=kw for r in block)]
        def priced(block):return all(number(r['price']) for r in block)
        def grid_cost(block):return kw*sum(r['price'] for r in block)
        if pv:
            # At equal solar availability, prefer lower purchase-price risk if every candidate is priced.
            block=min(pv,key=grid_cost) if cfg.get('assistant_costs',True) and all(priced(b) for b in pv) else pv[0]
            for r in block:remaining[r['t']]-=kw
            item.update(start=block[0]['t']-3600,end=block[-1]['t'],energy=kw*n,mode='pv',reason='Vorsichtig modellierter PV-Überschuss reserviert')
            if cfg.get('assistant_costs',True) and priced(block) and number(cfg.get('feed_price')):
                item['pv_difference']=round(grid_cost(block)-cfg['feed_price']*kw*n,3)
        elif cfg.get('assistant_costs',True) and cfg.get('dynamic_tariff') and len(allowed)>1 and all(priced(b) for b in allowed):
            block=min(allowed,key=grid_cost);difference=grid_cost(allowed[0])-grid_cost(block)
            if difference>0.005:
                item.update(start=block[0]['t']-3600,end=block[-1]['t'],energy=kw*n,mode='tariff',grid_cost=round(grid_cost(block),3),difference=round(difference,3),reason='Günstigere Tarifzeit als frühestes zulässiges Fenster; keine PV-Reservierung')
            else:item['reason']='Kein ausreichend sicherer PV-Überschuss oder günstigeres Tarifzeitfenster'
        else:item['reason']='Kein ausreichend sicherer PV-Überschuss im verfügbaren Zeitraum'
        result.append(item)
    return result


def assistant(hours,loads,bounds,cfg,soc,now,prices=None,stale=False,horizon=48):
    """Next 48 complete UTC hours, grouped by local date. Gaps stop the model."""
    start=int(now.timestamp())//3600*3600+3600;end=start+horizon*3600
    result={'status':'missing','as_of':int(now.timestamp()),'start':start,'end':end,'hours':0,'expected':horizon,'rows':[],'days':[],'devices':[],'alerts':[],'reason':None}
    if stale:return {**result,'status':'stale','reason':'Wetterprognose ist veraltet'}
    cap=cfg.get('capacity',0);reserve=cfg.get('reserve',0);maximum=cfg.get('storage_max_soc',100);limit=cfg.get('battery_power',0);efficiency=cfg.get('battery_efficiency',1)
    if not number(cap) or cap<0:return {**result,'reason':'Speicherkapazität ungültig'}
    if cap and (not all(number(v) for v in (reserve,maximum,limit,efficiency,soc)) or not (0<=reserve<=maximum<=100 and 0<=soc<=100 and limit>=0 and 0<efficiency<=1)):
        return {**result,'reason':'Akkuladestand oder Speicherparameter fehlen / sind ungültig'}
    low=cap*reserve/100 if cap else 0;high=cap*maximum/100 if cap else 0;eff=sqrt(efficiency) if cap else 1
    energy=lower=cap*soc/100 if cap else 0;tz=ZoneInfo(cfg['timezone'])
    margin=cfg.get('assistant_margin',25);margin=margin if number(margin) and 0<=margin<=80 else 25
    rows=result['rows']
    for t in range(start+3600,end+1,3600):
        h=hours.get(str(t));load=loads.get(str(t));pv=h.get('smart',h.get('p')) if isinstance(h,dict) else None
        if not number(pv) or not number(load) or pv<0 or load<0:
            result['reason']='Prognoselücke: Ausblick endet vor der fehlenden Stunde';break
        d=datetime.fromtimestamp(t-3600,tz).date().isoformat()
        b=bounds.get(d,{}) or {};lo,forecast=b.get('low'),b.get('forecast')
        factor=min(1-margin/100,max(0,min(1,lo/forecast))) if number(lo) and number(forecast) and forecast>0 else 1-margin/100
        cautious_pv=pv*factor;before=lower
        energy,grid,feed=_step(pv,load,energy,cap,low,high,limit,eff)
        lower,cgrid,cfeed=_step(cautious_pv,load,lower,cap,low,high,limit,eff)
        price=(prices or {}).get(t) if cfg.get('dynamic_tariff') else cfg.get('price')
        if not number(price):price=None
        row={'t':t,'day':d,'pv':pv,'load':load,'grid':grid,'feed':feed,'soc':energy/cap*100 if cap else None,
             'cautious_pv':cautious_pv,'cautious_grid':cgrid,'cautious_feed':cfeed,'cautious_soc':lower/cap*100 if cap else None,'cautious_soc_start':before/cap*100 if cap else None,'price':price}
        if cfg.get('assistant_costs',True) and price is not None and number(cfg.get('feed_price')):
            row['cost']=grid*price-feed*cfg['feed_price'];row['cautious_cost']=cgrid*price-cfeed*cfg['feed_price']
        rows.append(row)
    result['hours']=len(rows)
    if not rows:return result
    result['status']='ready' if len(rows)==horizon else 'partial';result['covered_until']=rows[-1]['t']
    def sum_rows(group):
        totals={k:round(sum(r[k] for r in group),3) for k in ('pv','load','grid','feed','cautious_pv','cautious_grid','cautious_feed')}
        totals['hours']=len(group);totals['priced_hours']=sum(r.get('cost') is not None for r in group)
        for k in ('cost','cautious_cost'):
            totals[k]=round(sum(r[k] for r in group),3) if totals['priced_hours']==len(group) else None
        totals['soc']=group[-1]['soc'];totals['cautious_soc']=group[-1]['cautious_soc']
        return totals
    result['totals']=sum_rows(rows)
    for day in dict.fromkeys(r['day'] for r in rows):
        group=[r for r in rows if r['day']==day];result['days'].append({'day':day,'start':group[0]['t']-3600,'end':group[-1]['t'],**sum_rows(group)})
    if cfg.get('assistant_alerts',True):
        alerts=result['alerts']
        grid=next((r for r in rows if r['cautious_grid']>1e-6),None)
        if grid:alerts.append({'kind':'grid','start':grid['t']-3600,'end':grid['t'],'value':result['totals']['cautious_grid']})
        reserve_hit=next((r for r in rows if cap and min(r['cautious_soc_start'],r['cautious_soc'])<=reserve+1e-7),None)
        if reserve_hit:alerts.append({'kind':'reserve','start':reserve_hit['t']-3600,'end':reserve_hit['t'],'value':reserve})
        if result['totals']['cautious_pv']<result['totals']['load']:
            alerts.append({'kind':'deficit','value':round(result['totals']['load']-result['totals']['cautious_pv'],3)})
    if cfg.get('assistant_devices',True):result['devices']=_device_windows(rows,cfg.get('consumers',[]),cfg,tz)
    return result
