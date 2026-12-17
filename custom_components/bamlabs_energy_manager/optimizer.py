"""Finite-grid battery dispatch optimization, simulation only."""
from math import isfinite, ceil

def optimize(rows,c,soc):
    cap=c['capacity']; limit=c['battery_power']; eff=c['battery_efficiency']**.5
    if not rows or cap<=0 or soc is None or not isfinite(soc) or not 0<=soc<=100:
        return {'reason':'Speicher oder Prognose fehlt','rows':[]}
    low=cap*c['reserve']/100; high=cap*c['storage_max_soc']/100; initial=cap*soc/100
    # Include initial SOC exactly, and require equal or greater terminal SOC.
    levels=sorted(set([initial,low,high]+[low+(high-low)*i/100 for i in range(101)]))
    start=levels.index(initial); costs={start:0.}; paths=[]
    for r in rows:
        nxt={}; back={}; surplus=max(0,r['pv']-r['load']); deficit=max(0,r['load']-r['pv'])
        for i,base in costs.items():
            e=levels[i]
            for j,target in enumerate(levels):
                delta=target-e; charge=max(0,delta)/eff; discharge=max(0,-delta)*eff
                if charge>limit+1e-8 or discharge>min(limit,deficit)+1e-8: continue
                if target<low-1e-8 and delta<0 or target>high+1e-8 and delta>0: continue
                pvcharge=min(surplus,charge); gridcharge=charge-pvcharge
                if gridcharge>1e-8 and not (c.get('storage_grid_sim') and c.get('dynamic_tariff')): continue
                imp=deficit-discharge+gridcharge; exp=surplus-pvcharge
                cost=imp*r['price']-exp*c['feed_price']; wear=(charge+discharge)*c['storage_wear']/2
                val=base+cost+wear
                if val<nxt.get(j,float('inf')):
                    nxt[j]=val; back[j]=(i,dict(t=r['t'],soc=target/cap*100,charge=pvcharge,gridcharge=gridcharge,discharge=discharge,grid=imp,feed=exp,cost=cost,wear=wear,reason='Netzladung' if gridcharge>1e-8 else 'PV laden' if charge>1e-8 else 'Hausbedarf decken' if discharge>1e-8 else 'Speicher halten'))
        if not nxt:return {'reason':'Kein zulässiger Plan','rows':[]}
        costs=nxt; paths.append(back)
    j=min((j for j in costs if levels[j]>=initial-1e-8),key=costs.get,default=None)
    if j is None:return {'reason':'Endreserve nicht erreichbar','rows':[]}
    out=[]
    for back in reversed(paths):j,r=back[j];out.append(r)
    out.reverse(); return {'rows':out,'cost':sum(r['cost'] for r in out),'wear':sum(r['wear'] for r in out),'end_soc':out[-1]['soc'],'gridcharge':sum(r['gridcharge'] for r in out)}
