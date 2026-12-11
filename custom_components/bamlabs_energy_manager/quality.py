"""Historical forecast accuracy, not a probability of future performance."""
def forecast_quality(rows):
    valid=[r for r in rows if r.get('p',0)>=0.2 and r.get('a') is not None]
    result={}
    for days in (7,30,90,730):
        from time import time
        subset=[r for r in valid if r['t']>=time()-days*86400]
        n=len(subset); actual=sum(r['a'] for r in subset)
        result[str(days)]={'count':n,'mae':sum(abs(r['a']-r['p']) for r in subset)/n if n else None,'bias':sum(r['p']-r['a'] for r in subset)/n if n else None,'wape':100*sum(abs(r['a']-r['p']) for r in subset)/actual if actual>0 else None}
    return result
