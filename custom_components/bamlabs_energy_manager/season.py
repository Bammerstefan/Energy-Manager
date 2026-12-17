"""Optional calendar analytics; no device control or extrapolated billing."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from math import isfinite
from calendar import monthrange
from .reports import report

def season(month):
    return 'winter' if month in (12,1,2) else 'summer' if month in (6,7,8) else 'transition'

def analytics(pv,load,history,c,now=None):
    if not any(c.get(k) for k in ('season_enabled','comparison_enabled','goals_enabled')): return {}
    tz=ZoneInfo(c['timezone']); now=(now or datetime.now(timezone.utc)).astimezone(tz)
    result={}
    if c.get('season_enabled'):
        mode=c['season_mode']; mode=season(now.month) if mode=='auto' else mode
        groups={}
        for r in load:
            if r['t']+3600>now.timestamp() or not isinstance(r.get('a'),(int,float)) or not isfinite(r['a']) or r['a']<0: continue
            k=season(datetime.fromtimestamp(r['t'],tz).month); b=groups.setdefault(k,{'hours':0,'energy':0}); b['hours']+=1;b['energy']+=r['a']
        for b in groups.values(): b['mean']=round(b['energy']/b['hours'],3)
        result['season']={'mode':mode,'groups':groups}
    if c.get('comparison_enabled') or c.get('goals_enabled'):
        # Only completed hours, compare identical calendar day ranges (not full prior month).
        cutoff=now.replace(minute=0,second=0,microsecond=0).timestamp()
        sources=[[r for r in rows if r['t']+3600<=cutoff] for rows in (pv,load,history)]
        months=report(*sources,c['timezone'],'month',now); years=report(*sources,c['timezone'],'year',now)
        current=now.strftime('%Y-%m'); prev=(now.replace(day=1)-timedelta(days=1)); prior=now.year-1
        def comparable(y,m):
            end=min(now.day,monthrange(y,m)[1]); selected=[]
            for rows in sources:
                selected.append([r for r in rows if (d:=datetime.fromtimestamp(r['t'],tz)).year==y and d.month==m and (d.day<end or (d.day==end and d.hour<now.hour))])
            return (report(*selected,c['timezone'],'month',now) or [{}])[0]
        if c.get('comparison_enabled'):
            result['comparison']={'months':months[:24],'years':years[:3],'periods':[comparable(now.year,now.month),comparable(prev.year,prev.month),comparable(prior,now.month)]}
        if c.get('goals_enabled'):
            r=next((x for x in months if x['label']==current),{}); result['goals']={'month':current,'actual':r,'load_target':c['goal_load'],'cost_target':c['goal_cost'],'autarky_target':c['goal_autarky']}
    return result
