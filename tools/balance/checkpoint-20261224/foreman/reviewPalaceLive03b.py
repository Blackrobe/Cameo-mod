import pathlib as pl, json, os, zipfile, hashlib, subprocess as sp, re, collections as co,csv,datetime as dt,shutil,sys
p=pl.Path;home=p.home();repos=home/'repo';root=repos/'Cameo-mod';wts=repos/'Cameo-mod-worktrees';eng=repos/'OpenRA';h=home/'BALANCE_LAB';ev=h/'main-integration-20261224-0710';f=ev/'foreman';cd=ev/'combat-coverage';hh=ev/'harness';eco=ev/'economy';defe=ev/'defenses'
def git(d,*args,bin=False):
 r=sp.check_output(['git','-c','core.safecrlf=false','-C',str(d),*args]); return r if bin else r.decode('utf-8').strip('\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def state(d):return {s[3:]:s[:2] for s in git(d,'status','--porcelain=v1','--untracked-files=all','-z').split('\0') if s}
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 with z.open('x',encoding='utf-8')as oo:json.dump(x,oo,indent=2)
 assert read(z)==x
 return dig(z)
def snapshot(name):
 folder=f/name;d=read(folder/'proof.json')
 for u in ('rounds','pairs'):assert d[u]==dig(folder/(u+'.csv'))
 return rows(folder/'pairs.csv')
def issue_record(seq,what,proofname,payload,items):
 out=f/proofname
 at=dt.datetime.now(dt.timezone.utc).isoformat()
 body=dict(at=at,**payload)
 encoded=json.loads(json.dumps(body))
 sign=write_one(out,encoded);records=[]
 for roster_kind,actor,status,conditions in items:
  assert status in ('role','technical','integrated','open') and actor==actor.lower()and conditions.strip()and actor in scope_rows
  records.append(dict(id=actor,kind=roster_kind,state=status,asof=at,proof=out.relative_to(ev).as_posix(),sha256=sign,open=conditions))
 new=f/'verified'/('%04d-%s.json'%(seq,what))
 print(out.name,sign,new.name,write_one(new,{'items':records}))
scope_rows={r['actor_id']:r for r in rows(ev/'roster-start-d3b167a46a47.csv')}

case,=eco.glob('palace-airstrike-ornistrike03-probe-*0625Z');q=read(case/'proof.json');log=p(q['logs'])/'lua.log';prev,=eco.glob('palace-airstrike-ornistrike02-probe-*0605Z')
runtime_doc,=eco.glob('ornistrike03-runtime-proof-*0615Z.json');r=read(runtime_doc);physical=p(r['runtime'])
assert dig(runtime_doc)==q['runtime_proof_sha256']and p(q['runtime'])==physical and physical.resolve().is_relative_to(eco) and physical.name.startswith('runtime-ornistrike03-')
assert q['status']=='ok'and q['exit_code']==0 and not q['exceptions'] and not list(case.rglob('exception*.log')) and log.resolve().is_relative_to(case.resolve())
assert dig(f/'field-build-02/runtime-proof.json')==r['base_runtime_proof_sha256'] and dig(cd/'ornistrike-03/receipt.json')==r['full_ornistrike03_receipt_sha256']
native=f/'ornistrike-03-native.json';assert dig(native).startswith('26224725d2e11936');n=read(native)
assert r['private_overlay']=={path:v['after']for path,v in n['files'].items()} and len(r['private_overlay'])==2
before=read(f/'field-build-02/expected-yaml.json');fields={**before,**r['private_overlay']}
assert {k.relative_to(physical).as_posix():dig(k) for k in (physical/'mods/cameo').rglob('*.yaml')if k.relative_to(physical/'mods/cameo').parts[0]!='maps'}==fields and len(fields)==779
exes=sorted(physical.glob('OpenRA*.dll'));assert len(exes)==15 and sha(b''.join(v.name.encode()+b'\0'+v.read_bytes()for v in exes))==r['dll_aggregate_sha256']==read(f/'field-build-02/runtime-proof.json')['dll']
for tool in ['OpenRA.exe','mods/cameo-dev/mod.yaml']:assert dig(physical/tool)==dig(p(r['base_runtime'])/tool)
base,=(prev/'variants').glob('*');vdir,=(case/'variants').glob('*');m,=(case/'games').rglob('palace_probe.lua')
pieces={'palace_probe.lua':'lua_sha256','rules.yaml':'rules_sha256','map.yaml':'map_sha256','map.bin':'map_source_sha256'}
for u,k in pieces.items():
 assert dig(vdir/u)==dig(m.parent/u)==q[k]
 if u!='palace_probe.lua':assert dig(base/u)==q[k]
assert dig(base/'map.png')==dig(m.parent/'map.png')==dig(vdir/'map.png')
rules=(m.parent/'rules.yaml').read_text();script=m.read_text();raw=log.read_text(encoding='utf-8-sig');ll=raw.splitlines()
assert 'Fatal Lua' not in raw and 'success=false'not in raw and q['markers']==ll
assert '\t\tTechLevel: superweapons\n\t\tTechLevelDropdownLocked: True' in rules and '\t-SpawnStartingUnits:'in rules
assert script.count('palace.TargetAirstrike(')==2 and 'Trigger.OnProduction(palace,'in script and 'Trigger.OnKilled(plane,'in script and 'Trigger.OnRemovedFromWorld(plane,'in script and '.Kill('not in script
for fragment in ['sideA=Multi0 faction=atreides bot=false sideB=Multi1 faction=harkonnen bot=false','palace_cell=20,20 windtrap_cells=12,20;20,28;32,20 target_cell=72,72 footprints_disjoint=true seats_empty=true','count=0 callbacks=0 elapsed=1502','supply=300 drain=200 state=Normal windtraps=3 fremen_callbacks=3 fremen_actors=3 elapsed=1528 techlevel.superweapons=true','target=harkonnen_windtrap target_cell=72,72 target_hp=200000 returned=3','clean-summary passed=3 healthy_exits=3 shot_down=0 target_hp_before=200000 target_hp_after=170253 damaged=true','clean-camera-observed count=1','clean-camera-cleanup-result count=0 seen=true','interceptor-fixture windtraps=7 autogunturrets=14','intercept-issued target_hp=170253 returned=3','hit_planes=3 shot_down=1 hits_before_target=3 shot_down_before_target=3','intercept-camera-cleanup-pending count=1 tick=2780','intercept-camera-cleanup-result count=0 tick=2979','result success=true reason=interception-complete tick=2979']:
 assert raw.count(fragment)==1,fragment
def events(label,actor,suffix):
 h0=re.findall(r'(?m)^\[PALACE-PROBE\] '+label+r' index=(\d+) actor_key=Actor \('+actor+r' (\d+)[^\n]*'+suffix+r'$',raw);assert len(h0)==3 and len(set(x[1] for x in h0))==3 and set(x[0]for x in h0)==set('123'),(label,h0);return dict(h0)
fm=events('fremen-produced','atreides_fremen','producer=atreides_palace owner=Multi0 cell=[0-9,]+ tick=1530');assert fm==events('fremen-verified','atreides_fremen','owner=Multi0 cell=[0-9,]+ in_world=true')
unit='atreides_ornithopter_bomber';c=events('clean-plane',unit,'type='+unit+' owner=Multi0');i=events('intercept-plane',unit,'type='+unit+' owner=Multi0')
assert c==events('clean-plane-passed-target',unit,'hp=50000')==events('clean-plane-exited',unit,'near_target=true')
assert i==events('interceptor-damage',unit,'near_target=false')==events('interceptor-shotdown',unit,'near_target=false')
assert not set(c.values())&set(i.values())and not any('intercept-plane-exited'in row or 'intercept-plane-passed-target'in row for row in ll)
assert 'local passCount, exitCount, hitCount, downCount = 0, 0, 0, 0' in script and 'down.beforeTarget = (down.beforeTarget or 0) + 1'in script
data=dict(when=dt.datetime.now(dt.timezone.utc).isoformat(),proof=dig(case/'proof.json'),path=case.relative_to(ev).as_posix(),driver=dig(runtime_doc),native=dig(native),overlay=r['private_overlay'],log=dig(log),lua=dig(m),runtime=r['dll_aggregate_sha256'],map={u:dig(m.parent/u)for u in pieces if u!='palace_probe.lua'},initially_empty=True,production=fm,provided=300,drain=200,power_on=2,ready=1530,first=c,damage=200000-170253,second=i,clean_camera=True,intercept_camera=True,aa_count=14,evidence_limit='The terminal shot_down counter is local to the final observe call. Three distinct registered removals paired with OnKilled and shots before target are corroborated by cumulative beforeTarget=3. Both camera actors cleared. Explicit TargetAirstrike calls exercise real bombers and beacon, bypass normal UI orders and charge. Automatic Fremen production is natural on the scripted fixture. No pricing, ordinary build, superweapon balance or visual acceptance.')
print(write_one(f/'palace-live-03.json',data),data['damage'])
