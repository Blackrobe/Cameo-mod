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

prev=f/'rules-reader/integration-04.json';curr=f/'rules-reader/integration-05.json';isolated=f/'rules-reader/ornistrike-03.json';ctl=f/'ornistrike-03-native.json'
n=read(ctl);assert dig(prev)==read(f/'cabal-after-04.json')['after'] and dig(curr)=='df7634628a2f23b9c2072a001184cde3521b5f1528df7381bfb83267134099a2' and dig(isolated)==n['reader']
old=read(prev);test=read(curr);sample=read(isolated)
host='atreides_palace';unit='atreides_ornithopter_bomber';ordinary='atreides_ornithopter'
assert test['weapons']==old['weapons']and len(old['weapons'])==3639
assert set(test['rules'])==set(old['rules'])|{unit} and len(test['rules'])==4523 and unit not in old['rules']
assert [k for k in old['rules']if test['rules'][k]!=old['rules'][k]]==[host]
for k in (host,unit,ordinary):assert test['rules'][k]==sample['rules'][k]
intake=f/'intake/atreides-palace-03/applied.json';v=read(intake);assert dig(intake)=='915025e512f3a9764a34387101709d9a525714028ad54c65e06164718742d0d1'
for k,z in v['proof'].items():assert dig(ev/k)==z
for k,y in v['paths'].items():assert y==n['files'][k]and dig(wts/'balance-20261224-integration'/k)==y['after']
a=read(f/'palace-live-03.json');b=read(cd/'palace-0625-verified.json');assert a['damage']==b['loss']==29747 and a['driver']==b['runtime'] and b['decision']=='retain scoped repair for local intake only'
for k in ('proof','log','lua'):assert a[k]==b[k]
for k,vv in [('production','fremen'),('first','clean'),('second','down')]:assert a[k]=={x[0]:x[2]for x in b[vv]}
allids={z['power_id'] for z in rows(cd/'powers.csv')if z['host_id']==host};assert len(allids)==2
report=dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),intake=dig(intake),prior=dig(prev),after=dig(curr),isolated=dig(isolated),record=dig(ctl),armed=dig(f/'palace-live-03.json'),leader=dig(cd/'palace-0625-verified.json'),preserved_weapons=3639,preserved_existing_actors=4521,changed=host,new=unit,ordinary_preserved=ordinary,scope='Scoped functional repair only. Automatic production works and each direct strike action was physically tested with and without interceptors. Price, building unlock, real power charge, balance, human targeting and visual review remain open. A power name is kept case-sensitive, with no extra actor in combat scope.')
out=f/'palace-integrated-05.json';sig=write_one(out,report)
events=[]
for key in sorted(allids):
 msg='Automatic 3 Fremen verified on powered Palace. Repeat timing, placement, counterplay and value still open.' if 'ProduceActorPower' in key else 'Controlled three-plane strike delivery, interception and cleanup. Forced call bypassed charge. Need natural 4500 tick gate, human order and price evaluation.'
 events.append(dict(kind='power',id=key,state='role',proof=out.relative_to(ev).as_posix(),sha256=sig,asof=report['at'],open=msg))
print(sig,write_one(f/'verified/0024-palace-powers.json',dict(items=events)))
