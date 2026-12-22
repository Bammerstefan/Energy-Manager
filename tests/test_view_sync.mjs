import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
let Klass;let store=new Map();const localStorage={getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v)};
const root={innerHTML:'',querySelectorAll(){return []},querySelector(){return null}};
const ctx={HTMLElement:class{attachShadow(){this.shadowRoot=root}isConnected=true},customElements:{get(){},define(n,k){Klass=k}},setTimeout,clearTimeout,console,Intl,Date,Map,Set,Math,Number,JSON,localStorage};
vm.runInNewContext(fs.readFileSync(new URL('../custom_components/bamlabs_energy_manager/frontend/panel.js',import.meta.url),'utf8'),ctx);
const server=new Map();let calls=0;
function make(id){
 const p=new Klass();p.cfg={timezone:'Europe/Vienna',capacity:20,reserve:10,charts:['flow','pv','load'],overview_order:['live','forecast'],hidden_sections:[],consumers:[],planes:[]};p.render=()=>{};p.refreshLiveHistory=()=>{};p.refreshWeather=()=>{};p.scheduleViewSync=()=>{};
 p._h={user:{id},states:{},callWS:async m=>{calls++;let r=server.get(id)||{revision:0,view:null};if(m.type.endsWith('view_get'))return r;if(m.type.endsWith('view_save')){if(r.revision!==m.expected)return {status:'conflict',...r};r={revision:r.revision+1,view:JSON.parse(JSON.stringify(m.view))};server.set(id,r);return {status:'saved',...r};}throw Error('wrong command');}};
 return p;
}
const a=make('a');a.writeView({theme:'dark',profile:'custom',tiles:['soc','pv'],favorites:[{name:'Meine Ansicht',view:{theme:'dark'}}]});await a.syncDashboard();assert.equal(calls,0);
await a.syncDashboard('upload');assert.equal(server.get('a').revision,1);assert.equal(a.viewSyncState().enabled,true);
const deviceA=store;store=new Map();const b=make('a');assert.equal(b.view().theme,'auto');await b.syncDashboard('download');assert.equal(b.view().theme,'dark');assert.equal(b.view().favorites[0].name,'Meine Ansicht');assert.equal(b.viewSyncState().revision,1);
b.writeView({theme:'light'});await b.syncDashboard();assert.equal(server.get('a').revision,2);const deviceB=store;
store=deviceA;await a.syncDashboard();assert.equal(a.view().theme,'light');assert.equal(a.viewSyncState().revision,2);
a.writeView({theme:'dark'});store=deviceB;b.writeView({profile:'compact'});await b.syncDashboard();
store=deviceA;await a.syncDashboard();assert.equal(a.viewSyncState().conflict,true);assert.equal(a.view().theme,'dark');assert.equal(server.get('a').view.profile,'compact');
await a.syncDashboard('download');assert.equal(a.view().profile,'compact');assert.equal(a.viewSyncState().conflict,false);
a.stopViewSync();a.writeView({theme:'dark'});const n=calls;await a.syncDashboard();assert.equal(calls,n);
const other=make('other');await other.syncDashboard('download');assert.equal(other.view().theme,'auto');assert.equal(other.viewSyncState().enabled,false);
const exported={format:'bamlabs-energy-dashboard',version:1,view:{theme:'light',profile:'custom',tiles:['pv','invalid'],price:100,favorites:[{name:'<test>',view:{theme:'light'}}]}};
await other.importView({size:100,text:async()=>JSON.stringify(exported)},patch=>other.writeView(patch));assert.equal(other.view().theme,'light');assert.equal(other.view().tiles.join(','),'pv');assert.equal(other.cfg.price,undefined);assert(other.profileControls().includes('&lt;test&gt;'));
assert.equal(other.viewPreset('solar').profile,'custom');assert.equal(other.viewPreset('minimal').profile,'compact');
console.log('View sync: opt-in, migration, per-user isolation, propagation, conflict resolution, disable, import and favorites passed.');
