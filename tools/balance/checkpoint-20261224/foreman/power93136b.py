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

d=defe/'fixed-power-run-93136-r4';pf=defe/'fixed-power-preflight-93136-r4.json';pp=defe/'fixed-power-plan-93136-r4/plan.json'
q=read(pf);plan=read(pp);sig=plan.pop('sha256');assert sig==sha(json.dumps(plan,sort_keys=True,separators=(',',':')).encode())==q['plan_sha256']
assert dig(pf)=='3ec8b4b5949d5b48376af7d4de9633706b889434a4508d8390070ec66e3d1d61'
asr=d/'setup.json';rr=d/'receipt.json';er=d/'fixed-power-evidence.json';a=read(asr);r=read(rr);e=read(er)
rt=defe/'runtime-lean-paired'
raw=hashlib.sha256()
for path in sorted((root/'mods/cameo').rglob('*.yaml')):
 rel=path.relative_to(root/'mods/cameo')
 if rel.parts[0]=='maps':continue
 raw.update(rel.as_posix().encode()+b'\0'+(rt/'mods/cameo'/rel).read_bytes())
assert raw.hexdigest()[:16]==q['rules_hash']=='d9bca9e2fa09800d'
assert sha(b''.join(o.name.encode()+b'\0'+o.read_bytes()for o in sorted(rt.glob('OpenRA*.dll'))))==q['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'
assert all(a[k]==e[k]==q[k] for k in ['rules_hash','dll_hash','plan_sha256','seed']) and q['seed']==93136
assert r['exit_code']==0 and r['status']=='ok'
assert sha(json.dumps(read(d/'fixtures.json'),sort_keys=True,separators=(',',':')).encode())==a['fixtures_sha256']
m,=(d/'variants').iterdir();assert all(dig(m/k)==v for k,v in a['map_hashes'].items())and len(a['map_hashes'])==5
assert dig(m/'test.lua')==dig(defe/'fixed-power-checked-93136-r4.lua')==q['checked_lua_sha256']
txt=(m/'test.lua').read_text();assert all(u in txt for u in ['objectiveOwner=Player.GetPlayer("Multi0")','objectiveOwner.MarkFailedObjective(objective)','if case.air and elapsed%50==0','Actor.CruiseAltitude(id)','if c.air then targetZ=targets[1].CenterPosition.Z; if targetZ<=0','a.Stance~="Defend"','a.Stance~="HoldFire"'])
mapping=(m/'map.yaml').read_text()
for seat,name in q['factions'].items():
 sec=mapping.split('PlayerReference@'+seat+':')[1].split('PlayerReference@')[0]
 assert 'LockFaction: True'in sec and 'Faction: '+name+'\n' in sec
support=p(r['support']);assert support.resolve().is_relative_to(d);logs=support/'Logs';z=logs/'lua.log'
assert dig(z)==r['lua_sha256']==e['lua_sha256'];assert not list(logs.glob('exception*.log'))
for log in logs.glob('*.log'):assert not re.search(rb'Fatal Lua Error|Uncaught CLR exception|Objective ID is out of range|stack traceback:|\[POWERPACK_FAIL\]',log.read_bytes(),re.I)
lines=z.read_text(encoding='utf-8-sig').splitlines()
assert lines[-1]=='[POWERPACK_DONE] success=true cases=10' and lines[0].startswith('[POWERPACK] case=setup event=cleanup ') and lines[0].endswith(' actors=0')
assert lines[1:-1]==[line for c in q['cases'] for line in e['case_markers'][c['id']]]
cases=[]
for j,c in enumerate(q['cases']):
 normal=not c['restore'];assert normal==(j%2==0)
 if not normal:
  assert c['row']-q['cases'][j-1]['row'] in (8,9)
  assert all(q['cases'][j-1][k]==c[k] for k in ('tower','target','owner','enemy','air','tower_count','target_count'))
 records=e['case_markers'][c['id']];evs={};timings=[]
 for s in records:
  fields=dict(re.findall(r'(\w+)=([^ ]+)',s));assert fields['case']==c['id'];evs[fields['event']]=fields;timings.append(int(fields['tick']))
 assert timings==sorted(timings)and len(evs)==len(records)==(5 if normal else 6)
 pos,init,damage,last,clean=[evs[k]for k in ('seat','init','first-damage','end','cleanup')]
 assert (pos['owner'],pos['faction'],pos['enemy'],pos['enemyFaction'])==(c['owner'],c['faction'],c['enemy'],c['enemy_faction'])
 for k in ('tower','target'):
  row=scope_rows[c[k]];assert int(row['cost'])==c[k+'_cost'] and int(row['hp'])==c[k+'_hp']
 base=c['target_count']*c['target_hp'];hull=c['tower_count']*c['tower_hp'];draw=c['draw']*c['tower_count']
 assert re.findall(r' n=(\d+) hp=(\d+)',records[1])==[(str(c['tower_count']),str(hull)),(str(c['target_count']),str(base))]
 assert init['tower']==c['tower'] and init['target']==c['target'] and int(init['spend'])==c['tower_count']*c['tower_cost'] and int(init['nominalSpend'])==c['target_count']*c['target_cost']
 assert init['power']==c['expected'] and int(init['draw'])==draw and (int(init['supplied'])>=draw if normal else int(init['supplied'])==0)
 assert init['stance']=='Defend' and init['targetStance']=='HoldFire' and int(init['targetAltitude'])==(2000 if c['air'] else 0)
 start=int(init['tick']);first=int(damage['tick'])-start
 assert first==int(damage['elapsed'])==int(last['firstDamage'])and int(damage['targetHp'])<int(damage['previous'])==base
 assert int(last['tick'])-start==int(last['elapsed'])and int(last['towerHp'])==hull and int(last['towerAlive'])==c['tower_count']
 assert int(clean['actors'])==0 and int(clean['now'])-int(clean['stamp'])==5
 held=int(last['preRestoreTargetHp'])
 if not normal:
  fix=evs['restore'];assert int(fix['tick'])-start==121 and fix['power']=='Normal'and int(fix['drained'])==draw and int(fix['supplied'])>=draw
  if c['air']:assert first>121 and held==int(fix['targetHp'])==base and not int(last['targetAlive'])
  else:assert first==cases[-1]['first_hit']<120 and held<base
 cases.append(dict(tower=c['tower'],target=c['target'],state=c['expected'],first_hit=first,hp_lost_119=base-held if not normal else None,end_hp=int(last['targetHp']),ticks=int(last['elapsed'])))
assert len(cases)==10
print(write_one(f/'power-93136-verified.json',dict(path=d.relative_to(ev).as_posix(),preflight=dig(pf),typed=dig(er),receipt=dig(rr),setup=dig(asr),plan=sig,script=dig(m/'test.lua'),log=dig(z),cases=10,measurements=cases,scope='Power state, target lock and firing only. Passive HoldFire targets, unequal costs and supplied generators. Different lanes with the same relative placement. Map positions determined by Lua, not planner labels. No balance decisions.')))
print([(x['tower'],x['first_hit'],x['hp_lost_119'])for x in cases])
