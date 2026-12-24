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

import difflib
z=f/'intake/cabal-autotarget-02';t=cd/'cabal-02'
q=read(z/'proposed.json');v=read(t/'receipt.json');r=read(f/'army-cabal-native-01.json')
assert dig(z/'proposed.json')=='53959296fc1e5848bc3bbb7692a83c7120ddfdeae1b04b82ea029c913733ba59' and q['paths']==v['files'] and dig(t/'change.patch')==q['patch_sha256']==v['patch']==dig(z/'proposed.patch')
fname,=q['paths'];assert fname=='mods/cameo/ContentPacks/TiberianSun/CABAL/yaml/infantry.yaml'
for mode in ('before','after'):assert dig(z/mode/fname)==dig(t/mode/fname)==r['delta'][fname][mode]
x=f/'rules-reader/integration-03.json';assert dig(x).startswith('93775fbf14b6a3e');rules=read(x)['rules']
groups={};raw={}
for who in ['cabal_dissolver','cabal_rocketcyborg']:
 mobile=f/'cabal02-mobile-resolved'/(who+'.yaml')
 assert dig(mobile)==r['actors'][who]['sha256']
 old=rules[who].splitlines();now=mobile.read_text().rstrip('\n').splitlines()
 diff=[s for s in difflib.ndiff(old,now)if not s.startswith('  ')]
 assert all(x.startswith('+ ')for x in diff)
 add=[s[2:]for s in diff]
 if who=='cabal_rocketcyborg':assert add==['AutoTargetPriority@AIR:','\tValidTargets: Air','\tInvalidTargets: NoAutoTarget']
 else:
  assert len(add)==13 and add[0]=='\tAttackMoveCondition: attack-move' and add[1]=='\tAssaultMoveCondition: assault-move'
  assert set(t for t in add if not t.startswith('\t'))=={'AutoTarget:','AutoTargetPriority@DEFAULT:','AutoTargetPriority@ATTACKANYTHING:'}
 raw[who]=dict(before=sha(rules[who].encode()),after=dig(mobile),additions=add)
src={}
for arm in ('stock','trial'):
 folder=f/('army-cabal-'+arm);u=read(folder/'proof.json');pairs=snapshot(folder.name);tests=rows(folder/'rounds.csv')
 assert u['seed']==880513 and u['pack']['n']==72 and u['pack']['nil_getters']==(92 if arm=='stock'else 0)
 assert dig(folder/'proof.json').startswith('930aa6f3824e19'if arm=='stock'else '1bfa75df218edd26')
 if arm=='trial':assert u['file_delta'][fname]==v['files'][fname]
 src[arm]=dig(folder/'proof.json')
 assert {z['target']for z in pairs if z['subject']in raw}=={'td_nod_lighttank','td_gdi_battletank','td_nod_minigunner','td_gdi_minigunner','td_gdi_orca'}
 for who in raw:
  for typ,suffix in [('tanks',('lighttank','battletank')),('rifles',('minigunner',)),('air',('orca',))]:
   hits=[t for t in tests if t['actor_id']==who and t['opponent'].endswith(suffix)]
   assert len(hits)==(4 if typ=='air'else 8)
   stats=dict(n=len(hits),hit=sum(x['first_hit_inflicted']!='-1'for x in hits),wins=sum(x['outcome']=='won'for x in hits),timeouts=sum(x['outcome']=='timeout'for x in hits),low=min(float(x['margin_pct'])for x in hits),high=max(float(x['margin_pct'])for x in hits))
   groups.setdefault(who,{}).setdefault(typ,{})[arm]=stats
   victory=(typ=='tanks'and(who=='cabal_rocketcyborg' or arm=='trial')) or (typ=='air'and who=='cabal_rocketcyborg'and arm=='trial')
   assert stats['wins']==(stats['n']if victory else 0)
   if victory:assert stats['low']>35 and stats['hit']==stats['n']
   if typ=='rifles':assert stats['high'] < -80
   if typ=='air'and not victory:assert stats['hit']==0
out=dict(candidate=dig(z/'proposed.json'),before=dig(x),native=raw,source=src,groups=groups,only=q['paths'],limits='Two acquisition changes only. Stable same match geometry and seats, not identical RNG after diverging battles. Actor-local. No price, field, human, upgrade or optional aircraft sign-off. Excludes Army MG.')
target=f/'cabal-separated-review.json'
if target.exists():assert read(target)==out
else:write_one(target,out)
print(dig(target),list(raw))
