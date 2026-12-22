"""Private, revisioned presentation preferences. Never accepts installation settings."""
import asyncio

BLOCKS=('live','forecast','season','goals')
CHARTS=('flow','history','pv','load','compare','soc','cost','sun')
TILES=('pv','load','grid','feed','soc','charge','discharge')
LAYOUT=tuple('block:'+k for k in BLOCKS)+tuple('extra:'+k for k in ('dailyCockpit','dailyBalance','liveCheck'))+tuple('chart:'+k for k in CHARTS)


def sanitize_view(raw):
    r=raw if isinstance(raw,dict) else {}
    def choice(k,allowed,default):
        return r.get(k) if r.get(k) in allowed else default
    def order(k,allowed,default):
        value=r.get(k)
        if not isinstance(value,list):return default
        return list(dict.fromkeys(x for x in value if isinstance(x,str) and x in allowed))
    def sizes(k,allowed):
        value=r.get(k)
        return {x:value[x] for x in allowed if value.get(x) in ('small','wide')} if isinstance(value,dict) else {}
    return {
        'profile':choice('profile',('standard','compact','custom'),'standard'),
        'theme':choice('theme',('auto','light','dark'),'auto'),
        'language':choice('language',('de','en','it'),'de'),
        'density':choice('density',('normal','compact'),'normal'),
        'sparks':r.get('sparks') is not False,'animation':r.get('animation') is not False,
        **{k:r.get(k) is True for k in ('liveCheck','dailyBalance','dailyCockpit')},
        'blocks':order('blocks',BLOCKS,list(BLOCKS)),'charts':order('charts',CHARTS,list(CHARTS)),
        'tiles':order('tiles',TILES,list(TILES)),'tileSizes':sizes('tileSizes',TILES),'chartSizes':sizes('chartSizes',CHARTS),
        'layoutOrder':order('layoutOrder',LAYOUT,None),'layoutSizes':sizes('layoutSizes',LAYOUT),
    }


def sanitize_state(raw):
    r=raw if isinstance(raw,dict) else {}
    result=sanitize_view(r);favorites=[];seen=set()
    if isinstance(r.get('favorites'),list):
        for x in r['favorites'][:20]:
            if not isinstance(x,dict) or not isinstance(x.get('name'),str) or not isinstance(x.get('view'),dict):continue
            name=''.join(c for c in x['name'] if ord(c)>=32 and ord(c)!=127).strip()[:40]
            if not name or name in seen:continue
            seen.add(name);favorites.append({'name':name,'view':sanitize_view(x['view'])})
            if len(favorites)==5:break
    result['favorites']=favorites
    return result


class ViewProfiles:
    """One store per installation, keyed only by authenticated connection user ID."""
    def __init__(self,store):
        self.store=store;self.lock=asyncio.Lock();self.data=None
    async def _load(self):
        if self.data is None:
            raw=await self.store.async_load() or {}
            self.data=raw.get('users',{}) if isinstance(raw,dict) and isinstance(raw.get('users'),dict) else {}
    def _record(self,user):
        r=self.data.get(user)
        if isinstance(r,dict) and type(r.get('revision')) is int and r['revision']>0 and isinstance(r.get('view'),dict):
            return {'revision':r['revision'],'view':sanitize_state(r['view'])}
        return {'revision':0,'view':None}
    async def get(self,user):
        async with self.lock:
            await self._load()
            return self._record(user)
    async def save(self,user,expected,raw):
        async with self.lock:
            await self._load()
            old=self._record(user)
            if expected!=old['revision']:return {'status':'conflict',**old}
            new={'revision':expected+1,'view':sanitize_state(raw)}
            updated={**self.data,user:new}
            await self.store.async_save({'users':updated})
            self.data=updated
            return {'status':'saved',**new}
