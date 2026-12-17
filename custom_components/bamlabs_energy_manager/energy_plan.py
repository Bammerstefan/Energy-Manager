"""Read-only 72-hour scenario comparison; no service calls or grid charging."""
from datetime import datetime
from zoneinfo import ZoneInfo
from .simulation import simulate
from .storage_plan import storage_plan
from .optimizer import optimize
from .planning import plan_consumers


def energy_plan(hours, loads, factors, config, soc, now, prices, bounds, heating):
    start=int(now.timestamp())//3600*3600+7200
    horizon={str(t):hours[str(t)] for t in range(start,start+72*3600,3600) if str(t) in hours}
    # Stop at first missing weather hour rather than silently bridging a gap.
    for t in range(start,start+72*3600,3600):
        if str(t) not in horizon:
            horizon={k:v for k,v in horizon.items() if int(k)<t}; break
    tz=ZoneInfo(config['timezone']); conservative={}
    for k,h in horizon.items():
        d=datetime.fromtimestamp(int(k)-1,tz).date().isoformat(); b=bounds.get(d,{})
        margin=max(0,min(1,1-b['low']/b['forecast'])) if b.get('low') is not None and b.get('forecast',0)>0 else .25
        f,n=factors.get(h['class'],[1,0]); pv=h.get('smart',h['p']*f if n>=5 else h['p'])
        conservative[k]={**h,'smart':pv*(1-margin)}
    scenarios={}
    for name,reserve in [('cost',config['reserve']),('self_use',config['reserve']),('autarky',min(100,config['reserve']+config['planning_extra_reserve']))]:
        c={**config,'reserve':reserve}; s=simulate(conservative,loads,factors,c,soc,now,prices)
        rows=s.get('rows',[]); totals={k:sum(r[k] for r in rows) for k in ('pv','load','grid','feed','cost')}
        scenarios[name]={'reserve':reserve,'rows':rows,'days':s.get('days',{}),'reason':s.get('reason'),'hours':len(rows),'totals':totals,'consumers':plan_consumers(rows,c['consumers'],c)}
    base=scenarios['self_use']['rows']
    storage={'pv_only':storage_plan(base,config,soc), 'tariff':storage_plan(base,config,soc,True) if config.get('storage_grid_sim') and prices is not None else {}}
    if config.get('optimizer_enabled'):
        storage['optimized']=optimize(base,{**config,'storage_grid_sim':config.get('storage_grid_sim') and prices is not None},soc)
    return {'storage':storage,'selected':config['planning_goal'],'scenarios':scenarios,'heating':heating.get('forecast',{})}
