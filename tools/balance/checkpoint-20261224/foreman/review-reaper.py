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

import itertools
k='reaper-ground-01';src=cd/k;prep=f/(k+'-read-only')/'read-only-proof.json';a=f/'rules-reader/stock.json';b=f/('rules-reader/'+k+'.json')
assert dig(src/'receipt.json')==read(prep)['inputs']=='2100896bedb7297aa0613b76bb16a0e9004ce8bf6524f3dfa4197d3ef9291473'
assert read(prep)['after'].startswith('9d189e3b4a3fbcc8')and len(read(prep)['delta'])==2
assert dig(a)=='2582886bdbfceb959717fdb8b8fa0fde3890102a8cb6aca564c5c826459c1021'and dig(b)=='0e0489e7927ef78a58153cfabeac6450f9359c4518c03a51a8e5fc6db7f028a5'
base=read(a);cand=read(b);source='CabalHeavyReaperMissiles';alt=source+'_ground01'
for kind in ['rules','weapons']:assert base[kind+'_sources']==cand[kind+'_sources']
assert set(cand['rules'])==set(base['rules']) and set(cand['weapons'])==set(base['weapons'])|{alt}
assert all(cand['weapons'][w]==v for w,v in base['weapons'].items())
delta=[w for w,v in base['rules'].items() if cand['rules'][w]!=v];assert delta==['cabal_heavyreaper']
old=base['rules'][delta[0]];assert old.count('\tWeapon: '+source+'\n')==1 and old.replace('\tWeapon: '+source+'\n','\tWeapon: '+alt+'\n')==cand['rules'][delta[0]]
orig=base['weapons'][source].splitlines();temp=cand['weapons'][alt].splitlines();assert orig[83:]==temp[332:]
for j in range(4):
 block=temp[83*j:83*j+83];ref=orig[:83]
 refs={0:['Warhead@MissileHE_Heavy_Flat: AreaDamage','Warhead@OtherGroundOriginal: AreaDamage','Warhead@FriendlyOriginal: AreaDamage','Warhead@EnemyVehicle: AreaDamage'][j],1:'\tValidRelationships: '+['Ally, Neutral, Enemy','Ally, Neutral, Enemy','Ally, Neutral','Enemy'][j],4:'\tValidTargets: '+['Water, Structure, Infantry','Ground','Vehicle','Vehicle'][j],82:'\tInvalidTargets: '+['Air','Air, Water, Structure, Infantry, Vehicle','Air, Water, Structure, Infantry','Air, Water, Structure, Infantry'][j]}
 if j==3:refs.update({15:'\t\tScout: 179',18:'\t\tMedium: 167'})
 for ix,v in refs.items():ref[ix]=v
 assert ref==block,[i for i,(x,y) in enumerate(zip(ref,block))if x!=y]
assert orig[15].strip()=='Scout: 129'and orig[18].strip()=='Medium: 118'
classes={'Vehicle','Infantry','Structure'};domains={'Air','Water','Ground'};count=0;entities=set()
for n,txt in base['rules'].items():
 if n.startswith('^'):continue
 for match in re.finditer(r'^\tTargetTypes: (.+)$',txt,re.M):
  o=set(re.split(', *',match[1]))
  if classes&o: assert o&domains,(n,o);entities.add(n)
for tags in itertools.product([0,1],repeat=6):
 g,w,v,i,s,a0=tags
 if (s or v or i) and not(g or w or a0):continue
 for r in ('Enemy','Ally','Neutral'):
  branches=[bool(w or s or i),bool(g and not(w or s or i or v)),bool(v and not(w or s or i)and r!='Enemy'),bool(v and not(w or s or i) and r=='Enemy')]
  assert ((not a0)*sum(branches))==int(bool((g or w)and not a0))
  count+=1
doc=dict(preflight=dig(prep),stock=dig(a),native=dig(b),patch=dig(src/'change.patch'),receipt=dig(src/'receipt.json'),entities=len(entities),tags=count,changes=delta,weapon=alt,plan=dig(src/'pairs.csv'),stances=dig(src/'stances.csv'),yaml=read(prep)['after'],scope='Stock and private missile only. Existing 3639 weapons identical, direct change to enemy Scout and Medium. Masks cover active class sources with ground, air or water tags. Live mixed armor, shields, condition timing and ranks separate. No price, outcome or intake claim.')
print(write_one(f/(k+'-native-crosscheck.json'),doc),count,len(entities))
