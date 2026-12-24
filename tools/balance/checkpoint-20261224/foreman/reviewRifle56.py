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
native=f/'rules-reader';idx=sys.argv[1]
assert idx in ('05','06')
ka='rifle-escort-'+idx;q=cd/ka;pr=f/(ka+'-read-only/read-only-proof.json');source=read(pr);info=read(q/'receipt.json')
assert dig(pr).startswith({'05':'f5ffda370c13c562','06':'6b7e2f7d30e3a7e5'}[idx]) and dig(q/'receipt.json')==source['inputs']and source['before'].startswith('d9bca9e2fa09800d')
assert dig(q/'change.patch')==info['patch']and info['forward']and info['reverse'] and source['delta']==info['files']
pa,pb=native/'stock.json',native/(ka+'.json')
assert dig(pa)==read(f/'reader-crosscheck-01.json')['images']['stock']['sha'] and dig(pb).startswith({'05':'9b664573e845a3d2','06':'889bb31efb513e0f'}[idx])
a,b=read(pa),read(pb);d=rows(cd/'rifle-escort-05/deltas.csv')
for x in d:x.update(actor_id=x['actor'],weapon=x['source'],armament='Armament@PRIMARY',delta='Scout 156 to 24|Light 118 to 20|Heavy 68 to 16',original='Warhead@Bullet_Light',target='Vehicle')
assert len(d)==6
if idx=='06':
 x,=rows(cd/'wolverine-06/deltas.csv');assert x['actor_id']=='ts_gdi_wolverine' and x['weapon']=='TSAssaultCannon'
 x.update(armament='Armament@PRIMARY',delta='Flak 160 to 320',original='Warhead@Bullet_Medium_Flat',target='Infantry');d.append(x)
sids=sorted(r['actor_id']for r in d)
assert a['rules'].keys()==b['rules'].keys()and sorted(k for k in a['rules']if a['rules'][k]!=b['rules'][k])==sids
assert all(b['weapons'][k]==v for k,v in a['weapons'].items()) and set(b['weapons'])-set(a['weapons'])=={r['trial']for r in d}
assert len(a['weapons'])==3639 and len(a['rules'])==4522
def parse(z):
 obj={};stack=[obj]
 for line in z.splitlines():
  if not line.strip():continue
  n=len(line)-len(line.lstrip('\t'));k,_,v=line.strip().partition(':');assert n<len(stack) and k not in stack[n],(n,k)
  stack[n][k]={'$':v.strip()};stack=stack[:n+1]+[stack[n][k]]
 return obj
def sets(s,n):return set(v.strip() for v in s.get(n,{'$':''})['$'].split(',')if v.strip())
def match(z,mask,rel):return bool(sets(z,'ValidTargets')&mask) and not bool(sets(z,'InvalidTargets')&mask) and rel in sets(z,'ValidRelationships')
types=set()
for k,v in a['rules'].items():
 if k.startswith('^'):continue
 for u in re.findall(r'(?m)^Targetable[^\n]*\n(?:\t[^\n]*\n)*',v):
  if block:=re.search(r'(?m)^\tTargetTypes: (.+)$',u):
   tv=frozenset(re.split(r',\s*',block[1]))
   types.add(tv)
   if tv&{'Vehicle','Infantry','Structure'}:assert tv&{'Air','Water','Ground'},(k,tv)
assert len(types)>10
count=0
for x in d:
 k=x['actor_id'];old=x['weapon'];new=x['trial'];key=x['original'];aa=a['rules'][k];ab=b['rules'][k]
 av=aa.splitlines();bv=ab.splitlines();pos,=[i for i,(z,y) in enumerate(zip(av,bv,strict=True)) if z!=y]
 assert av[pos]=='\tWeapon: '+old and bv[pos]=='\tWeapon: '+new and next(t for t in reversed(av[:pos])if not t.startswith('\t'))==x['armament']+':',k
 orig=parse(a['weapons'][old]);trial=parse(b['weapons'][new])
 additions=['Warhead@OtherGroundOriginal','Warhead@FriendlyOriginal','Warhead@Enemy'+x['target']];wk=[key]+additions
 assert list(orig)==[t for t in trial if t not in additions] and all(orig[t]==trial[t]for t in orig if t!=key)
 delta={s.split(' ')[0]:s.split(' ')[1::2]for s in x['delta'].split('|')}
 assert set(delta)==({'Scout','Light','Heavy'} if x['target']=='Vehicle' else {'Flak'})
 for t in wk:
  omit={'ValidRelationships','InvalidTargets','ValidTargets'}
  w1={m:r for m,r in orig[key].items()if m not in omit};w2={m:r for m,r in trial[t].items()if m not in omit}
  if t==wk[-1]:
   for column,(was,now)in delta.items():
    assert w1['Versus'][column]['$']==was and w2['Versus'][column]['$']==now
    w2['Versus'][column]['$']=was
  assert w1==w2,(k,t)
 for bits in itertools.product([0,1],repeat=7):
  mask={z for z,bv in zip(['Ground','Water','Air','Infantry','Vehicle','Structure','Shielded'],bits)if bv}
  if not mask&{'Ground','Water','Air'}and mask&{'Infantry','Vehicle','Structure'}:continue
  for rel in ('Ally','Neutral','Enemy'):
   expected=match(orig[key],mask,rel);enabled=[t for t in wk if match(trial[t],mask,rel)]
   assert len(enabled)==int(expected),(k,mask,rel,enabled)
   assert (wk[-1]in enabled)==(expected and rel=='Enemy' and x['target']in mask and not mask&({'Air','Water','Structure','Infantry','Vehicle'}-{x['target']}))
   count+=1
del a
prev=native/('rifle-escort-%02d.json'%(int(idx)-1));cohort=read(prev)
if idx=='05':
 assert dig(prev)==read(f/'rifle-escort-04-native-crosscheck.json')['native']
 earlier=rows(cd/'rifle-escort-04/deltas.csv')
 for x in d:
  who=x['actor'];prior,=[y for y in earlier if y['actor']==who];oldid=prior['trial'];newid=x['trial']
  assert cohort['rules'][who].replace(oldid,newid)==b['rules'][who]
  wa,wb=parse(cohort['weapons'][oldid]),parse(b['weapons'][newid])
  assert wa['Warhead@EnemyVehicle']['Versus']['Heavy']['$']=='68'
  wa['Warhead@EnemyVehicle']['Versus']['Heavy']['$']='16'
  assert wa==wb,who
else:
 assert dig(prev)==read(f/'rifle-escort-05-native-crosscheck.json')['native']
 assert all(b['weapons'][u]==v for u,v in cohort['weapons'].items())
 assert [k for k,v in cohort['rules'].items() if b['rules'][k]!=v]==['ts_gdi_wolverine']
out=dict(preflight=dig(pr),native=dig(pb),stock=dig(pa),prior=dig(prev),packet=dig(q/'receipt.json'),patch=dig(q/'change.patch'),delta=source['delta'],before=source['before'],after=source['after'],actors=sids,old_weapons=3639,added=len(d),types=len(types),tests=count,scope='Local diagnostic arms only. No price, stationary, shield, Medium, rank, active upgrade or intake approval.')
dst=f/(ka+'-native-crosscheck.json');print(write_one(dst,out),idx,count,out['after'])
