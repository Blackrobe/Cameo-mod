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

n=f/'rules-reader';d=cd/'army-05';src=f/'army-05-read-only/read-only-proof.json';proof=read(src);r=read(d/'receipt.json')
prev=read(f/'army04-isolation.json')
assert prev['before']==read(f/'army-03-read-only/read-only-proof.json')['after']
assert dig(src).startswith('6e9459847e9dbd51') and proof['inputs']==dig(d/'receipt.json') and r['increment']==dig(d/'from-03.patch')
p03=n/'army-03.json';p05=n/'army-05.json'
assert dig(p03)==prev['active03'] and dig(p05).startswith('50041396e8e621bb')
a,b=read(p03),read(p05);gun='armymen_machinegunner_field'
assert a['rules']==b['rules']and len(a['rules'])==4522
assert a['weapons'].keys()==b['weapons'].keys() and len(b['weapons'])==3640 and [k for k in b['weapons']if b['weapons'][k]!=a['weapons'][k]]==[gun]
before=a['weapons'][gun];after=b['weapons'][gun]
affected=[k for k,v in b['rules'].items()if '\tWeapon: '+gun+'\n'in v+'\n']
assert affected==['army_machinegunner']and '\tHP: 36000\n'in b['rules'][affected[0]]
wh=re.search(r'(?m)^Warhead@Infantry: AreaDamage(?:\n\t[^\n]*)+',before)[0]
ally=wh.replace('Ally, Neutral, Enemy','Ally, Neutral')
enemy=wh.replace('Ally, Neutral, Enemy','Enemy').replace('Warhead@Infantry:','Warhead@EnemyInfantry:').replace('Range: 0, 448, 896, 1280','Range: 0, 448, 1024, 1280').replace('Falloff: 100, 100, 60, 0','Falloff: 100, 100, 90, 0')
assert before.replace(wh,ally+'\n'+enemy)==after
assert rows(d/'subject-overrides.csv')==[dict(actor_id=affected[0],hp='36000',armor='Plate',cost='560')]
assert dig(d/'pairs.csv')==prev['pairs'] and dig(d/'stances.csv')==prev['orders']
assert [k for k,v in proof['delta'].items()if v!=prev['delta03'][k]]==['mods/cameo/ContentPacks/ArmyMen/yaml/weapons.yaml']
case=hh/'army-04-baseline-mixed-plan-v2/plan.json';plan=read(case);assert plan['sha256']==read(f/'army04-36/proof.json')['plan']
assert len(snapshot('army04-36'))==14
out=dict(source=dig(src),packet=dig(d/'receipt.json'),patch=dig(d/'change.patch'),increment=dig(d/'from-03.patch'),before=prev['before'],after=proof['after'],delta05=proof['delta'],native05=dig(p05),native03=dig(p03),plan=plan['sha256'],paired=dig(f/'army04-36/proof.json'),pairs=prev['pairs'],stances=prev['orders'],limit='Isolated experiment only. Keeps 36k HP, $560, Armor Plate, all 4522 actors, allied and neutral and all other weapons unchanged. Only hostile Infantry falloff changed, including exceptional dual masks. Vary heat and rank separately.')
print(write_one(f/'army05-isolation.json',out),out['after'])
