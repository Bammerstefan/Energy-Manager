"""Causal hourly ensemble: shrinkage, contextual analogues, rolling validation."""
from datetime import datetime
from zoneinfo import ZoneInfo
from math import isfinite
from statistics import median

MODELS=('raw','global','context','analog')
def valid(r):
    return all(isinstance(r.get(k),(int,float)) and isfinite(r[k]) and r[k]>=0 for k in ('p','a')) and r['p']>=.2 and r['a']<=max(2,5*r['p']) and isinstance(r.get('t'),(int,float)) and isfinite(r['t'])

def features(r,tz):
    d=datetime.fromtimestamp(r['t'],tz)
    return d.hour,d.month,r.get('class'),r.get('cloud'),r.get('temp'),r.get('visibility'),r.get('diffuse_radiation'),r.get('direct_radiation'),r.get('snow_depth')

def ratio(rows,prior=1):
    # Energy weighted, regularized; prevent small samples dominating.
    return max(.05,min(2.5,(sum(min(r['a'],2.5*r['p']) for r in rows)+8*prior)/(sum(r['p'] for r in rows)+8)))

class Smart:
    def __init__(self,rows,timezone,latitude=None,longitude=None):
        from .solar_profile import Profile
        self.profile=Profile(rows,latitude,longitude) if latitude is not None and longitude is not None else None
        self.tz=ZoneInfo(timezone); self.rows=[r for r in rows if valid(r)][-4000:]; self.features=[features(r,self.tz) for r in self.rows]; self.base=ratio(self.rows)
        self.scores={m:[] for m in MODELS}
        for r in self.rows[-720:]:
            pred=r.get('models',{})
            if all(isinstance(pred.get(m),(int,float)) and isfinite(pred[m]) for m in MODELS):
                for m in MODELS:self.scores[m].append(abs(pred[m]-r['a']))
        self.n=len(self.scores['raw']); self.mae={m:sum(v)/len(v) if v else None for m,v in self.scores.items()}
        self.winner=min(MODELS,key=lambda m:self.mae[m]) if self.n>=48 else 'raw'
        if self.n>=48 and self.mae[self.winner]>=.98*self.mae['raw']:self.winner='raw'
    def predict(self,r,t):
        p=r['p']; target=features({**r,'t':t},self.tz); hour,month,kind,*weather=target
        if p<.2:return {'models':{m:p for m in MODELS},'smart':p,'model':'raw','samples':0,'error_band':None}
        context=[]; nearest=[]
        for row,feat in zip(self.rows,self.features):
            if row['t']>=t:continue
            h,mo,k,*w=feat; hd=min(abs(h-hour),24-abs(h-hour)); md=min(abs(mo-month),12-abs(mo-month))
            if k==kind and hd<=2 and md<=2:context.append(row)
            dist=hd/3+md/3+(k!=kind)*1.5+abs(row['p']-p)/max(p,1)
            for a,b,scale in zip(weather,w,(35,10,3000,150,200,.1)):
                if a is not None and b is not None:dist+=min(3,abs(a-b)/scale)
            nearest.append((dist,row))
        analog=[r for _,r in sorted(nearest,key=lambda x:x[0])[:40] if _<=8]
        models={'raw':p,'global':p*self.base,'context':p*ratio(context,self.base),'analog':p*ratio(analog,self.base)}
        chosen=self.winner if len(self.rows)>=48 else 'raw'; value=models[chosen]
        candidates={**models,**{k:v for k,v in r.get('weather_candidates',{}).items() if isinstance(v,(int,float)) and isfinite(v) and v>=0}}
        candidates.pop('best_match',None)
        shade=self.profile.candidate(r,t) if self.profile else None
        if shade is not None: candidates['solar_profile']=shade
        # Compare on identical issued hours, never on fitted predictions.
        def archived(row): return {**row.get('models',{}),**row.get('weather_candidates',{})}
        eligible={}
        for name in candidates:
            pairs=[(archived(x)[name],x['p'],x['a'],x.get('class')) for x in self.rows[-720:] if name in archived(x) and isinstance(archived(x)[name],(int,float)) and isfinite(archived(x)[name])]
            local=[x for x in pairs if x[3]==kind]
            if len(local)>=48:pairs=local
            if len(pairs)<48:continue
            err=sum(abs(v-a) for v,b,a,k in pairs)/len(pairs); base=sum(abs(b-a) for v,b,a,k in pairs)/len(pairs)
            if name=='raw' or (base>0 and err<.98*base):eligible[name]=err
        if len(eligible)>1:
            best=min(eligible.values()); weights={k:1/max(.05,v)**2 for k,v in eligible.items() if v<=max(.05,best*1.25)}
            value=sum(candidates[k]*v for k,v in weights.items())/sum(weights.values()); chosen='ensemble' if len(weights)>1 else next(iter(weights))
        elif eligible:
            chosen=next(iter(eligible));value=candidates[chosen]
        else:chosen='raw';value=p
        errors=sorted(self.scores.get(chosen,[])); band=errors[min(len(errors)-1,int(.9*len(errors)))] if len(errors)>=48 else None
        return {'models':{k:round(v,4) for k,v in {**models,**({'solar_profile':shade} if shade is not None else {})}.items()},'smart':round(value,4),'model':chosen,'samples':len(analog),'error_band':round(band,3) if band is not None else None}
    def summary(self):return {'training':len(self.rows),'validation':self.n,'mae':self.mae,'selected':self.winner}

def forecast(hours,rows,timezone,latitude=None,longitude=None):
    model=Smart(rows,timezone,latitude,longitude); tz=ZoneInfo(timezone); out={}; days={}
    for key,h in hours.items():
        t=int(key); r={**h,**model.predict(h,t-3600)}; out[key]=r
        d=datetime.fromtimestamp(t-1,tz).date().isoformat(); days[d]=days.get(d,0)+r['smart']
    return out,{d:round(v,2) for d,v in days.items()},{**model.summary(),'solar_profile':model.profile.summary() if model.profile else {}}
