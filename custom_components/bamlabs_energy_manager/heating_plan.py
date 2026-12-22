"""Read-only 72-hour thermal demand, hypothetical variable costs and residual PV."""
from datetime import datetime
from math import isfinite, sqrt
from statistics import mean
from zoneinfo import ZoneInfo
import re
from .smart_assistant import _step


def number(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v)


def heating_plan(hours,loads,bounds,archive,cfg,now,soc,prices,stale=False):
    first=int(now.timestamp())//3600*3600+3600
    result={'as_of':int(now.timestamp()),'start':first,'end':first+72*3600,'expected':72,'rows':[],'days':[],'windows':[],'mode':'missing','status':'stale' if stale else 'missing'}
    if stale:
        result['reason']='Wetterprognose ist veraltet';return result
    coeff=cfg.get('heat_loss_kw_k',0);balance=cfg.get('heat_balance',17)
    bins={}
    if number(coeff) and coeff>0 and number(balance):result['mode']='manual'
    elif re.search(r'elektro|direkt|infrarot|nachtspeicher',cfg.get('heater_type',''),re.I):
        valid={r['t']:r for r in archive if number(r.get('t')) and r['t']+3600<=now.timestamp() and number(r.get('a')) and r['a']>=0 and number(r.get('temp'))}
        for r in sorted(valid.values(),key=lambda x:x['t']):bins.setdefault(int(r['temp']//5)*5,[]).append(r['a'])
        if any(len(v)>=5 for v in bins.values()):result['mode']='learned'
    if result['mode']=='missing':
        result['reason']='Wärmeverlust einstellen oder direkte Elektroheizung mit ausreichend Messdaten zuordnen'
    cop=cfg.get('heat_plan_cop',3);cop=cop if number(cop) and cop>=1 else None
    pellet_value=cfg.get('pellet_heat_value');pellet_eff=cfg.get('pellet_efficiency');pellet_price=cfg.get('pellet_price_kg')
    pellet_energy=pellet_value*pellet_eff if number(pellet_value) and pellet_value>0 and number(pellet_eff) and 0<pellet_eff<=1 else None
    if not number(pellet_price) or pellet_price<=0:pellet_price=None
    capacities={'electric':cfg.get('heater_kw',0),'pump':cfg.get('heat_plan_pump_kw',0),'pellet':cfg.get('heat_plan_pellet_kw',0)}
    enabled={k:bool(cfg.get('heat_plan_'+k,False)) for k in capacities}
    result.update(cop=cop,pellet_price=pellet_price,capacities=capacities,enabled=enabled)
    cap=cfg.get('capacity',0);reserve=cfg.get('reserve',0);maximum=cfg.get('storage_max_soc',100);limit=cfg.get('battery_power',0);efficiency=cfg.get('battery_efficiency',1)
    pv_valid=cfg.get('heat_plan_pv',True) and number(cap) and cap>=0 and (cap==0 or all(number(v) for v in (soc,reserve,maximum,limit,efficiency)) and 0<=soc<=100 and 0<=reserve<=maximum<=100 and limit>=0 and 0<efficiency<=1)
    if pv_valid:
        energy=cap*soc/100 if cap else 0;low=cap*reserve/100 if cap else 0;high=cap*maximum/100 if cap else 0;eff=sqrt(efficiency) if cap else 1
    tz=ZoneInfo(cfg['timezone']);margin=cfg.get('assistant_margin',25)
    margin=margin if number(margin) and 0<=margin<=80 else 25
    rows=result['rows']
    for begin in range(first,first+72*3600,3600):
        end=begin+3600;h=hours.get(str(end),{}) or {};temp=h.get('temp');day=datetime.fromtimestamp(begin,tz).date().isoformat()
        heat=None
        if number(temp):
            if result['mode']=='manual':heat=max(0,balance-temp)*coeff
            elif result['mode']=='learned':
                group=bins.get(int(temp//5)*5,[])
                if len(group)>=5:heat=mean(group[-200:])
        rate=(prices or {}).get(end) if cfg.get('dynamic_tariff') else cfg.get('price')
        if not number(rate):rate=None
        r={'t':end,'day':day,'temp':temp if number(temp) else None,'heat':heat,'rate':rate,'electric':None,'pump':None,'pellet':None,'electric_cost':None,'pump_cost':None,'pellet_cost':None,'pv_feed':None,'pv_heat_electric':None,'pv_heat_pump':None,'choice':None}
        if heat is not None:
            r.update(electric=heat,pump=heat/cop if cop else None,pellet=heat/pellet_energy if pellet_energy else None)
            for k,price in [('electric',rate),('pump',rate),('pellet',pellet_price)] if cfg.get('heat_plan_costs',True) else []:
                quantity=r[k]
                if quantity is not None:r[k+'_cost']=0.0 if quantity==0 else quantity*price if price is not None else None
            if cfg.get('heat_plan_recommend',True) and cfg.get('heat_plan_costs',True) and heat>0:
                feasible=[k for k in capacities if enabled[k] and number(capacities[k]) and capacities[k]>=heat]
                # Do not recommend a cheapest source while one eligible source has unknown price.
                if feasible and all(r[k+'_cost'] is not None for k in feasible):
                    r['choice']=min(feasible,key=lambda k:r[k+'_cost'])
        if pv_valid:
            pv=h.get('smart',h.get('p'));load=loads.get(str(end))
            if not (number(pv) and pv>=0 and number(load) and load>=0):
                # Do not propagate battery state through a missing hour.
                pv_valid=False
            else:
                b=bounds.get(day,{}) or {};lo,forecast=b.get('low'),b.get('forecast')
                factor=min(1-margin/100,max(0,min(1,lo/forecast))) if number(lo) and number(forecast) and forecast>0 else 1-margin/100
                energy,_,feed=_step(pv*factor,load,energy,cap,low,high,limit,eff)
                r['pv_feed']=feed
                if heat is not None:
                    r['pv_heat_electric']=min(heat,feed,capacities['electric']) if number(capacities['electric']) and capacities['electric']>0 else None
                    r['pv_heat_pump']=min(heat,feed*cop,capacities['pump']) if cop and number(capacities['pump']) and capacities['pump']>0 else None
        rows.append(r)
    result['known']=sum(r['heat'] is not None for r in rows);result['pv_known']=sum(r['pv_feed'] is not None for r in rows)
    result['status']='ready' if result['known']==72 else 'partial' if result['known'] else 'missing'
    if result['status']!='ready' and not result.get('reason'):result['reason']='Wärmeprognose teilweise oder vollständig nicht verfügbar'
    def summarize(group):
        out={'hours':len(group),'known':sum(r['heat'] is not None for r in group),'pv_known':sum(r['pv_feed'] is not None for r in group)}
        for key in ('heat','electric','pump','pellet','electric_cost','pump_cost','pellet_cost','pv_feed','pv_heat_electric','pv_heat_pump'):
            values=[r[key] for r in group if r[key] is not None]
            out[key]=round(sum(values),3) if values else None
            out[key+'_hours']=len(values)
        temps=[r['temp'] for r in group if r['temp'] is not None]
        out.update(temp_min=min(temps) if temps else None,temp_max=max(temps) if temps else None)
        out['choices']={k:sum(r['choice']==k for r in group) for k in capacities}
        return out
    result['totals']=summarize(rows)
    for day in dict.fromkeys(r['day'] for r in rows):
        group=[r for r in rows if r['day']==day]
        result['days'].append({'day':day,'start':group[0]['t']-3600,'end':group[-1]['t'],**summarize(group)})
    # Consecutive opportunities only where demand and residual export both exist.
    threshold=cfg.get('heat_pv_min',1)
    for r in rows:
        feed=r['pv_feed']
        if not number(feed) or feed<threshold or not number(r['heat']) or r['heat']<=0:continue
        begin=r['t']-3600
        if result['windows'] and result['windows'][-1]['end']==begin:
            w=result['windows'][-1];w['end']=r['t'];w['feed']+=feed;w['heat']+=r['heat']
        else:result['windows'].append({'start':begin,'end':r['t'],'feed':feed,'heat':r['heat']})
    for w in result['windows']:w['feed']=round(w['feed'],3);w['heat']=round(w['heat'],3)
    return result
