"""Conservative clear-sky solar-position residual model, evaluated prospectively."""
from datetime import datetime, timezone
from math import sin, cos, asin, atan2, radians, degrees, pi, isfinite
from statistics import median
from collections import defaultdict

def position(t,lat,lon):
    d=datetime.fromtimestamp(t,timezone.utc); h=d.hour+d.minute/60
    g=2*pi/365*(d.timetuple().tm_yday-1+(h-12)/24)
    eq=229.18*(.000075+.001868*cos(g)-.032077*sin(g)-.014615*cos(2*g)-.040849*sin(2*g))
    dec=.006918-.399912*cos(g)+.070257*sin(g)-.006758*cos(2*g)+.000907*sin(2*g)-.002697*cos(3*g)+.00148*sin(3*g)
    a=radians((h*60+eq+4*lon)/4-180); l=radians(lat)
    el=degrees(asin(max(-1,min(1,sin(l)*sin(dec)+cos(l)*cos(dec)*cos(a)))))
    az=(degrees(atan2(sin(a),cos(a)*sin(l)-__import__('math').tan(dec)*cos(l)))+180)%360
    return el,az

def clear(r):
    return all(isinstance(r.get(k),(int,float)) and isfinite(r[k]) for k in ('cloud','visibility','snow_depth')) and r['cloud']<25 and r['visibility']>=5000 and r['snow_depth']<=.01 and not r.get('snow') and not r.get('rain')

class Profile:
    def __init__(self,rows,lat,lon):
        self.lat=lat;self.lon=lon; self.groups=defaultdict(list); self.recent=[]
        for r in rows[-17520:]:
            p=r.get('p',0); a=r.get('a'); t=r.get('t')
            if not isinstance(t,(int,float)) or not isinstance(a,(int,float)) or not isfinite(a) or not .5<=p or not 0<=a<=2.5*p or not clear(r):continue
            k=self.key(t); self.groups[k].append((t,a/p)); self.recent.append((t,a/p))
        self.base=median([v for _,v in self.recent]) if self.recent else 1
    def key(self,t):
        e,a=position(t+1800,self.lat,self.lon);return (int(e//10),int(a//20))
    def candidate(self,r,t):
        if not clear(r) or r['p']<.5:return None
        vals=[(s,v) for s,v in self.groups.get(self.key(t),[]) if s<t]; days={int(s//86400) for s,v in vals}
        if len(vals)<12 or len(days)<6:return None
        m=median(v for s,v in vals)
        if m>=.8*self.base or sum(v<.8*self.base for s,v in vals)<.7*len(vals):return None
        return r['p']*max(.15,min(1,(m*len(vals)+self.base*8)/(len(vals)+8)))
    def summary(self):
        bins=[]
        for (e,a),vals in sorted(self.groups.items()):
            m=median(v for _,v in vals)
            if len(vals)>=12 and len({int(t//86400) for t,v in vals})>=6 and m<.8*self.base and sum(v<.8*self.base for t,v in vals)>=.7*len(vals):bins.append(dict(elevation=e*10,azimuth=a*20,count=len(vals),ratio=round(m,3)))
        latest=max((t for t,v in self.recent),default=0); recent=[v for t,v in self.recent if t>latest-30*86400]; prior=[v for t,v in self.recent if latest-60*86400<t<=latest-30*86400]
        return dict(bins=bins,samples=len(self.recent),recent=median(recent) if len(recent)>=20 else None,prior=median(prior) if len(prior)>=20 else None)
