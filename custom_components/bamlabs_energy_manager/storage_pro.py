"""72-hour storage scenarios, night reserve and measured throughput. Read-only."""
from datetime import datetime, timedelta, time
from math import ceil, isfinite, sqrt
from zoneinfo import ZoneInfo


def num(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v)


def _flow(pv,load,energy,low,high,limit,eff):
    surplus=max(0,pv-load);deficit=max(0,load-pv)
    charge=min(surplus,limit,max(0,high-energy)/eff)
    discharge=min(deficit,limit,max(0,energy-low)*eff)
    return energy+charge*eff-discharge/eff,charge,discharge,deficit-discharge,surplus-charge


def _season(cfg,now,tz):
    mode=cfg.get('storage_pro_season','auto')
    if mode=='auto':
        month=now.astimezone(tz).month
        if num(cfg.get('latitude')) and cfg['latitude']<0:month=(month+5)%12+1
        mode='winter' if month in (12,1,2) else 'summer' if month in (6,7,8) else 'transition'
    extra=cfg.get('storage_pro_'+mode+'_buffer',0)
    extra=extra if num(extra) and 0<=extra<=100 else 0
    return mode,min(cfg.get('storage_max_soc',100),cfg['reserve']+extra)


def _target(slots,low,high,limit,eff,cap,projected,start,end):
    required=low;capacity_limited=power_limited=False
    for r in reversed(slots):
        balance=r['cautious_pv']-r['load']
        if balance<0:
            power_limited |= -balance>limit+1e-8
            required+=min(-balance,limit)/eff
            capacity_limited |= required>high+1e-8
            required=min(high,required)
        else:required=max(low,required-min(balance,limit)*eff)
    return {'start':start,'end':end,'hours':len(slots),'target_soc':min(high/cap*100,ceil(required/cap*100-1e-9)),
            'projected_soc':projected,'capacity_limited':capacity_limited,'power_limited':power_limited,
            'pv':round(sum(r['cautious_pv'] for r in slots),3),'load':round(sum(r['load'] for r in slots),3)}


def cycles(history,cap,cutoff):
    result=[]
    for days in (7,30):
        start=cutoff-days*86400
        rows={r['t']:r for r in history if num(r.get('t')) and r['t']%3600==0 and start<=r['t']<cutoff}
        def valid(r,k):return num(r.get(k)) and r[k]>=0
        charge=[r['charge'] for r in rows.values() if valid(r,'charge')]
        discharge=[r['discharge'] for r in rows.values() if valid(r,'discharge')]
        both=[r['charge']+r['discharge'] for r in rows.values() if valid(r,'charge') and valid(r,'discharge')]
        result.append({'days':days,'expected':days*24,'charge_hours':len(charge),'discharge_hours':len(discharge),'matched':len(both),
                       'charge':round(sum(charge),3) if charge else None,'discharge':round(sum(discharge),3) if discharge else None,
                       'discharge_cycles':round(sum(discharge)/cap,3) if discharge and cap>0 else None,
                       'throughput_cycles':round(sum(both)/(2*cap),3) if both and cap>0 else None})
    return result


def _tariff(rows,initial,low,high,limit,eff,cap,feed_price,wear):
    # Explicit, contiguous priced prefix. Keep the forecast independent of missing tariffs.
    prefix=[]
    for r in rows:
        if not num(r['price']):break
        prefix.append(r)
    if len(prefix)<2:return {'reason':'Mindestens zwei lückenlose Stundenpreise ab Planbeginn nötig'}
    target=prefix[-1]['cautious_energy']
    # Preserve the exact feasible PV-only path and terminal energy in the discrete grid.
    levels=sorted(set([initial,low,high,target]+[r['cautious_energy'] for r in prefix]+[low+(high-low)*i/20 for i in range(21)]))
    states={levels.index(initial):0.0};backs=[];base_cost=base_wear=0.0
    for r in prefix:
        pv=r['cautious_pv'];load=r['load'];price=r['price']
        surplus=max(0,pv-load);deficit=max(0,load-pv)
        base_cost+=r['cautious_grid']*price-r['cautious_feed']*feed_price
        base_wear+=(r['cautious_charge']+r['cautious_discharge'])*wear/2
        nxt={};back={}
        for i,previous in states.items():
            energy=levels[i]
            for j,new in enumerate(levels):
                delta=new-energy
                if delta>1e-8 and new>high+1e-8 or delta< -1e-8 and new<low-1e-8:continue
                charge=max(0,delta)/eff;discharge=max(0,-delta)*eff
                if charge>limit+1e-8 or discharge>min(limit,deficit)+1e-8:continue
                pv_charge=min(surplus,charge);gridcharge=max(0,charge-pv_charge)
                grid=deficit-discharge+gridcharge;feed=surplus-pv_charge
                cost=grid*price-feed*feed_price;wearcost=(charge+discharge)*wear/2
                value=previous+cost+wearcost
                if value<nxt.get(j,float('inf'))-1e-9:
                    nxt[j]=value;back[j]=(i,{'t':r['t'],'soc':new/cap*100,'charge':gridcharge,'price':price,'cost':cost,'wear':wearcost})
        if not nxt:return {'reason':'Kein zulässiger Tarifplan'}
        states=nxt;backs.append(back)
    j=levels.index(target)
    if j not in states:return {'reason':'Gleicher Endladestand nicht erreichbar'}
    plan=[]
    for back in reversed(backs):
        j,r=back[j];plan.append(r)
    plan.reverse()
    cost=sum(r['cost'] for r in plan);wearcost=sum(r['wear'] for r in plan)
    return {'hours':len(prefix),'start':prefix[0]['t']-3600,'end':prefix[-1]['t'],'initial_soc':initial/cap*100,'end_soc':target/cap*100,
            'baseline_cost':round(base_cost,3),'baseline_wear':round(base_wear,3),'cost':round(cost,3),'wear':round(wearcost,3),
            'difference':round(max(0,base_cost+base_wear-cost-wearcost),3),'gridcharge':round(sum(r['charge'] for r in plan),3),
            'windows':[{'start':r['t']-3600,'end':r['t'],'charge':round(r['charge'],3),'price':r['price']} for r in plan if r['charge']>1e-6]}


def storage_pro(hours,loads,bounds,history,cfg,soc,now,prices=None,stale=False):
    first=int(now.timestamp())//3600*3600+3600
    result={'as_of':int(now.timestamp()),'start':first,'end':first+72*3600,'hours':0,'expected':72,'rows':[],'status':'missing'}
    cap=cfg.get('capacity',0);reserve=cfg.get('reserve',0);maximum=cfg.get('storage_max_soc',100);limit=cfg.get('battery_power',0);efficiency=cfg.get('battery_efficiency',1)
    if cfg.get('storage_pro_cycles',True):
        result['cycles']=cycles(history,cap if num(cap) else 0,first-3600)
    if not num(cap) or cap<=0:return {**result,'reason':'Kein Speicher konfiguriert'}
    if stale:return {**result,'status':'stale','reason':'Wetterprognose ist veraltet'}
    if not all(num(v) for v in (reserve,maximum,limit,efficiency,soc)) or not (0<=reserve<=maximum<=100 and limit>=0 and 0<efficiency<=1 and 0<=soc<=100):
        return {**result,'reason':'Akkuladestand oder Speicherparameter fehlen / sind ungültig'}
    tz=ZoneInfo(cfg['timezone']);mode,planning=_season(cfg,now,tz)
    low=cap*reserve/100;floor=cap*planning/100;high=cap*maximum/100;eff=sqrt(efficiency)
    initial=cap*soc/100;energy=lower=initial;rows=result['rows']
    result.update(season=mode,reserve=reserve,planning_reserve=planning,maximum=maximum,initial_soc=soc)
    margin=cfg.get('assistant_margin',25);margin=margin if num(margin) and 0<=margin<=80 else 25
    for t in range(first+3600,first+73*3600,3600):
        h=hours.get(str(t));load=loads.get(str(t));pv=h.get('smart',h.get('p')) if isinstance(h,dict) else None
        if not num(pv) or not num(load) or pv<0 or load<0:
            result['reason']='Prognoselücke: Ausblick endet vor der fehlenden Stunde';break
        day=datetime.fromtimestamp(t-3600,tz).date().isoformat()
        b=bounds.get(day,{}) or {};lo,forecast=b.get('low'),b.get('forecast')
        factor=min(1-margin/100,max(0,min(1,lo/forecast))) if num(lo) and num(forecast) and forecast>0 else 1-margin/100
        lower_pv=pv*factor;before=lower
        energy,charge,discharge,grid,feed=_flow(pv,load,energy,low,high,limit,eff)
        lower,cc,cd,cgrid,cfeed=_flow(lower_pv,load,lower,floor,high,limit,eff)
        price=(prices or {}).get(t) if cfg.get('dynamic_tariff') else cfg.get('price')
        rows.append({'t':t,'pv':pv,'load':load,'soc':energy/cap*100,'grid':grid,'charge':charge,'discharge':discharge,'feed':feed,
                     'cautious_pv':lower_pv,'cautious_soc':lower/cap*100,'cautious_start_soc':before/cap*100,'cautious_energy':lower,
                     'cautious_grid':cgrid,'cautious_feed':cfeed,'cautious_charge':cc,'cautious_discharge':cd,'price':price if num(price) else None})
    result['hours']=len(rows)
    if not rows:return result
    result.update(status='ready' if len(rows)==72 else 'partial',covered_until=rows[-1]['t'],
                  totals={k:round(sum(r[k] for r in rows),3) for k in ('pv','load','grid','feed','charge','discharge','cautious_grid','cautious_feed','cautious_charge','cautious_discharge')},
                  end_soc=rows[-1]['soc'],cautious_end_soc=rows[-1]['cautious_soc'])
    if cfg.get('storage_pro_targets',True):
        if len(rows)>=24:
            result['target24']=_target(rows[:24],floor,high,limit,eff,cap,soc,first,first+24*3600)
        else:result['target24']={'reason':'Für die nächsten 24 Stunden fehlt die vollständige Prognose'}
        local=datetime.fromtimestamp(first,tz);day=local.date()
        ns=datetime.combine(day,time(18),tz);ne=datetime.combine(day+timedelta(days=1),time(6),tz)
        if local.hour<6:ns=datetime.combine(day-timedelta(days=1),time(18),tz);ne=datetime.combine(day,time(6),tz)
        begin=max(first,int(ns.timestamp()));end=int(ne.timestamp())
        group=[r for r in rows if begin<r['t']<=end]
        if group and group[0]['t']==begin+3600 and group[-1]['t']==end and len(group)==(end-begin)//3600:
            result['night']=_target(group,floor,high,limit,eff,cap,group[0]['cautious_start_soc'],begin,end)
        else:result['night']={'reason':'Für die kommende Nacht fehlt die vollständige Prognose'}
    if cfg.get('storage_pro_tariff'):
        if not cfg.get('dynamic_tariff'):result['tariff']={'reason':'Dynamischen Stundentarif konfigurieren'}
        elif not num(cfg.get('feed_price')) or not num(cfg.get('storage_wear')) or cfg['storage_wear']<0:result['tariff']={'reason':'Einspeisevergütung und Verschleißkosten prüfen'}
        else:result['tariff']=_tariff(rows,initial,floor,high,limit,eff,cap,cfg['feed_price'],cfg['storage_wear'])
    return result
