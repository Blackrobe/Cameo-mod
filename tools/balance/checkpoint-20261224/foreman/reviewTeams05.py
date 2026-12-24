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

b=cd/'combined-05';h=b.with_name('combined-05-human');trials=read(b/'adapter.json');human=read(h/'plan.json')
assert dig(b/'teams.json')==human['control_source']=='af1ce238aa93f03af3871d3c2129fe7fe01f923d24fd1036d02916740edc1b73'
for folder,table in [(b,trials['files']),(h,human['data'])]:
 for file,digest in table.items():assert dig(folder/file)==digest,file
aa=read(b/'teams.json')['cases'];bb=read(h/'teams.json')['cases']
assert len(aa)==36 and len(bb)==24 and aa[:24]==bb
orders={(int(r['round']),r['side'],int(r['index'])):r for r in rows(h/'orders.csv')}
stance=cd/'stance-01/roster.csv';assert dig(stance).startswith('3c7bc2e1b33c804c')
st={r['actor_id']:r for r in rows(stance)}
seen=co.Counter();humanunits=co.Counter()
for i,trial in enumerate(aa,1):
 assert trial['round']==i and trial['cap_ticks']==1750 and trial['gap']in (4,12) and trial['orientation']in (-1,1) and trial['owner_a']=='scrin' and trial['owner_b']in ('ts_gdi','ts_nod')
 places=set()
 for side in ('a','b'):
  total=health=0;units=co.Counter()
  for j,item in enumerate(trial[side],1):
   k=item['id'];z=scope_rows[k];hp=int(z['hp']);cost=int(z['cost'])
   assert hp==item['hp']and cost==item['cost'] and trial['owner_'+side] in z['factions'].split('|') and st[k]['ai']=='AttackAnything'
   assert (item['x'],item['y'])not in places;places.add((item['x'],item['y']))
   seen[k]+=1;units[k]+=1;health+=hp;total+=cost
   assert not int(z['build_limit']or '0') or units[k]<=int(z['build_limit'])
   if i<=24:
    r=orders[(i,side.upper(),j)];want='AttackAnything'if k=='scrin_buzzers'else 'Defend'
    assert r['actor_id']==k and r['owner']==trial['owner_'+side] and r['human_order']==st[k]['human']==want and r['native_ai']==r['ai_control']=='AttackAnything' and r['staged']=='HoldFire'
    assert int(r['cost'])==cost and int(r['hp'])==hp
    humanunits[want]+=1
  assert trial['spend_'+side]==total and trial['hp_'+side]==health
 a,c=trial['spend_a'],trial['spend_b'];assert min(a,c)>0 and 100*abs(a-c)<=5*min(a,c)
assert sum(humanunits.values())==len(orders)==human['units']==300
s=dict(control=dig(b/'teams.json'),control_manifest=trials['files'],cases=len(aa),units=dict(seen),human_stances=dict(humanunits),available_stance=dig(stance),human_manifest=human['data'],limit='Scripted comparison of native order defaults. Require raw seat, terrain, health and cleanup receipts. AI stance is not live human play.')
dest=f/'combined-human5-preflight.json'
if dest.exists():assert read(dest)==s
else:write_one(dest,s)
print(dig(dest),sum(seen.values()),humanunits)
