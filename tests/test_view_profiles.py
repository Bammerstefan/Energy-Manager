from pathlib import Path
import importlib.util, unittest, asyncio
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/view_profiles.py'
spec=importlib.util.spec_from_file_location('view_profiles',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Store:
    def __init__(self):self.data={};self.fail=False
    async def async_load(self):return self.data
    async def async_save(self,data):
        if self.fail:raise RuntimeError('disk')
        self.data=data

class ProfileTests(unittest.IsolatedAsyncioTestCase):
    async def test_user_isolation_and_persistence(self):
        store=Store();p=m.ViewProfiles(store)
        self.assertEqual(await p.get('stefan'),{'revision':0,'view':None})
        a=await p.save('stefan',0,{'theme':'dark','price':123,'automatic':True,'user_id':'other'})
        self.assertEqual(a['revision'],1);self.assertEqual(a['view']['theme'],'dark')
        for k in ('price','automatic','user_id'):self.assertNotIn(k,a['view'])
        self.assertIsNone((await p.get('other'))['view'])
        await p.save('other',0,{'theme':'light'})
        q=m.ViewProfiles(store)
        self.assertEqual((await q.get('stefan'))['view']['theme'],'dark')
        self.assertEqual((await q.get('other'))['view']['theme'],'light')
    async def test_conflict_and_atomic_failure(self):
        store=Store();p=m.ViewProfiles(store)
        a,b=await asyncio.gather(p.save('a',0,{'theme':'dark'}),p.save('a',0,{'theme':'light'}))
        self.assertEqual({a['status'],b['status']},{'saved','conflict'})
        store.fail=True
        with self.assertRaises(RuntimeError):await p.save('a',1,{'theme':'auto'})
        self.assertEqual((await p.get('a'))['revision'],1)
    def test_sanitization_and_favorites(self):
        r=m.sanitize_state({'theme':{},'tiles':['pv','bad','pv',{}],'layoutSizes':{'bad':'wide','block:live':'small'},'favorites':[{'name':'one','view':{'theme':'dark','favorites':[{'name':'nested'}],'reserve':1}},{'name':'one','view':{}},*({'name':str(i),'view':{}} for i in range(10))]})
        self.assertEqual(r['theme'],'auto');self.assertEqual(r['tiles'],['pv']);self.assertEqual(r['layoutSizes'],{'block:live':'small'})
        self.assertEqual(len(r['favorites']),5);self.assertNotIn('favorites',r['favorites'][0]['view']);self.assertNotIn('reserve',r['favorites'][0]['view'])
