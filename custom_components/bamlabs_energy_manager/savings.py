"""Read-only energy-saving analysis, no services or additional persistence."""
from collections import defaultdict
from datetime import datetime, timedelta, time
from math import isfinite
from statistics import median
from zoneinfo import ZoneInfo

FIELDS=('pv','load','grid','feed')
SECTIONS=('Sparempfehlungen','Stand-by-Kosten','Solar-Tagesplanung','Verbrauchsauffälligkeiten','Energie-Wochenbericht','Wöchentliche Sparziele')


def valid(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) and v>=0


def window(now,zone):
    tz=ZoneInfo(zone)
    today=now.astimezone(tz).date()
    def midnight(n): return int(datetime.combine(today-timedelta(days=n),time.min,tz).timestamp())
    return midnight(35),midnight(14),midnight(7),midnight(0)


def savings(pv,load,history,recorder,cfg,now,available):
    tz=ZoneInfo(cfg['timezone'])
    start,previous,current,end=window(now,cfg['timezone'])
    allowed=set(available);rows={}
    def add(t,k,v):
        if k in allowed and valid(t) and t%3600==0 and start<=t<end and valid(v):
            rows.setdefault(int(t),{})[k]=v
    for source,k in ((pv,'pv'),(load,'load')):
        for r in source: add(r.get('t'),k,r.get('a'))
    for r in history:
        for k in ('grid','feed'): add(r.get('t'),k,r.get(k))
    for t,r in recorder.items():
        for k,v in r.items():
            if k in FIELDS: add(t,k,v)
    price=cfg.get('finance_reference_price',-1)
    if price==-1: price=cfg.get('price')
    if not valid(price): price=None
    def weekly(a,b):
        n=(b-a)//3600
        counts={k:0 for k in FIELDS};tot={k:0. for k in FIELDS};l=g=0.;matched=0
        for t in range(a,b,3600):
            r=rows.get(t,{})
            for k,v in r.items(): counts[k]+=1;tot[k]+=v
            if 'load' in r and 'grid' in r:
                matched+=1;l+=r['load'];g+=r['grid']
        result={k:round(tot[k],3) if counts[k] else None for k in FIELDS}
        result.update(expected=n,counts=counts,matched=matched,
                      autarky=round(100*(1-g/l),1) if l>0 and 0<=g<=l else None,
                      reference_cost=round(tot['grid']*price,2) if counts['grid'] and price is not None else None,
                      start=datetime.fromtimestamp(a,tz).date().isoformat(),
                      end=datetime.fromtimestamp(b-1,tz).date().isoformat())
        return result
    hidden=cfg.get('hidden_sections',[])
    result={'as_of':int(now.timestamp()),'price':price}
    if SECTIONS[4] not in hidden or SECTIONS[5] not in hidden:
        recent,prior=weekly(current,end),weekly(previous,current)
        if SECTIONS[4] not in hidden:
            comparison={}
            for k in FIELDS:
                if recent['counts'][k]==recent['expected'] and prior['counts'][k]==prior['expected'] and prior[k]>0:
                    comparison[k]=round(100*(recent[k]/prior[k]-1),1)
            result['week']={'recent':recent,'prior':prior,'comparison':comparison}
        if SECTIONS[5] not in hidden:
            goals=[]
            for key,actual,target,complete,unit,direction in (
                ('Verbrauch',recent['load'],cfg.get('saving_week_load',0),recent['counts']['load']==recent['expected'],'kWh','max'),
                ('Netzbezugskosten (Referenz)',recent['reference_cost'],cfg.get('saving_week_cost',0),recent['counts']['grid']==recent['expected'],'€','max'),
                ('Bilanzielle Autarkie',recent['autarky'],cfg.get('saving_week_autarky',0),recent['matched']==recent['expected'],'%','min')):
                if valid(target) and target>0:
                    known=complete and actual is not None
                    goals.append(dict(name=key,actual=actual,target=target,unit=unit,complete=known,
                                      reached=(actual<=target if direction=='max' else actual>=target) if known else None,
                                      progress=round(100*actual/target,1) if known else None,direction=direction))
            result['goals']=goals
    if SECTIONS[3] not in hidden or SECTIONS[0] not in hidden:
        # Learn reference distribution from 28 completed days before last week.
        groups=defaultdict(list)
        for t in range(start,current,3600):
            r=rows.get(t,{})
            if 'load' in r:
                dt=datetime.fromtimestamp(t,tz)
                groups[(dt.hour,dt.weekday()>=5)].append(r['load'])
        alerts=[];eligible=0;night=0
        for t in range(current,end,3600):
            r=rows.get(t,{})
            dt=datetime.fromtimestamp(t,tz)
            baseline=groups[(dt.hour,dt.weekday()>=5)]
            if 'load' not in r or len(baseline)<5: continue
            eligible+=1;ref=median(baseline);v=r['load']
            if v-ref>=.5 and v>=1.5*ref:
                is_night=dt.hour>=22 or dt.hour<6
                night+=int(is_night)
                alerts.append({'t':t,'actual':round(v,3),'baseline':round(ref,3),'extra':round(v-ref,3),'samples':len(baseline),'night':is_night})
        alerts.sort(key=lambda x:(-x['extra'],x['t']))
        if SECTIONS[3] not in hidden:
            result['anomalies']={'eligible':eligible,'expected':(end-current)//3600,'count':len(alerts),'night':night,'rows':alerts[:10]}
        if SECTIONS[0] not in hidden:
            result['recommendations']={'night':night,'count':len(alerts),'eligible':eligible}
    return result
