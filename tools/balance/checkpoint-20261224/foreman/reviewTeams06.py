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

b=cd/'combined-06';tr=b/'teams.json';q=read(b/'field.json');nt=f/'rules-reader/integration-04.json';source=read(nt);m=f/'field1312'
assert dig(tr)=='05fa4136801a76720e86772e232f7e9ffbc2ddd58e7ea9f81a6ee7581c75e9dc'
assert dig(nt)==q['native']==read(f/'cabal-after-04.json')['after'] and q['field']==dig(m/'match-index.json')
assert all((ev/key).resolve().is_relative_to(ev)and dig(ev/key)==sig for key,sig in q['raw'].items())
image=f/'field04-image-use-37-40.json';assert dig(image).startswith('03baa7e028828d43')
ids={v['uid']for v in read(image)['groups']};field_cabal={v['uid']for v in rows(b/'readiness.csv')if v['faction']=='cabal' and v['first_observed']}
assert field_cabal and field_cabal<=ids
units={u['actor']for u in rows(b/'chemistry.csv')};assert len(units)==6
assert not units.intersection({'cabal_dissolver','td_nod_rocketsoldier','td_gdi_rocketsoldier'})
wh={k.lower():v for k,v in source['weapons'].items()};deployment={}
st={r['actor_id']:r for r in rows(cd/'stance-01/roster.csv')}
for k in units:
 v=source['rules'][k];traits=re.split(r'\n(?=[^\t])',v)
 weapons=set(re.findall(r'(?m)^\t(?:Empty)?Weapon: (\S+)',v))
 assert weapons and st[k]['ai']=='AttackAnything'
 for w in weapons:
  assert not re.search(r'(?m)^Warhead[^\n]*: (?:CreateResource|CreateTintedCells)',wh[w.lower()]),w
 assert all('TiberiumDeath' not in z and ('DeathType:'in z or 'RequiresCondition: wc2_cond_polymorph' in z)for z in traits if z.startswith('SpawnActorOnDeath')),k
 assert all('TiberiumDeath'not in z for z in traits if z.startswith(('FireWarheadsOnDeath','EjectOnDeath'))),k
 deployment[k]=dict(rule=sha(v.encode()),weapons={w:sha(wh[w.lower()].encode()) for w in sorted(weapons)})
assert 'TiberiumDeath'in wh['cabalravagerplasma']
aa=read(tr)['cases'];forms={(int(x['round']),x['side'].lower(),int(x['index'])):x for x in rows(b/'formation.csv')}
assert len(aa)==16 and len(forms)==224
seen=co.Counter();groups=co.defaultdict(set)
for i,t in enumerate(aa,1):
 assert t['round']==i and t['cap_ticks']==1750 and t['owner_a']=='cabal' and t['owner_b']=='scrin'
 spots=set();groups[t['package']+'/'+t['profile']].add((t['gap'],t['orientation']))
 for side in ('a','b'):
  amount=health=0;ns=co.Counter()
  for j,actor in enumerate(t[side],1):
   k=actor['id'];z=scope_rows[k];fd=forms[i,side,j];assert k in units
   assert t['owner_'+side] in z['factions'].split('|') and fd['owner']==t['owner_'+side] and all(str(v)==fd[u]for u,v in actor.items())
   assert int(z['hp'])==actor['hp'] and int(z['cost'])==actor['cost']
   health+=actor['hp'];amount+=actor['cost'];ns[k]+=1;seen[k]+=1
   assert not int(z['build_limit']or '0')or ns[k]<=int(z['build_limit'])
   point=actor['x'],actor['y'];assert point not in spots;spots.add(point)
  assert health==t['hp_'+side] and amount==t['spend_'+side]
 assert abs(t['spend_a']-t['spend_b'])*100<=5*min(t['spend_a'],t['spend_b'])
assert len(groups)==4 and set(seen)==units and sum(seen.values())==224 and all(z=={(4,1),(4,-1),(12,-1),(12,1)} for z in groups.values())
for i in (0,8):
 for j in range(4):
  g=i+j;assert aa[g]['b']==aa[g+4]['b']
runtime=read(f/'field-build-04/manifest.json')['candidate_yaml']
res=dict(control=dig(tr),control_manifest={z.name:dig(z)for z in b.glob('*') if z.name in {'teams.json','formation.csv','purchases.csv','chemistry.csv','acceptance.csv','readiness.csv','field.json'}},cases=16,units=dict(seen),effects=deployment,stock=runtime,index=dig(image),limit='Existing field04 image only. No conditional upgrade, ranking or killer attribution. Clear map. Require fresh playfield, unit checks and disposal for each encounter.')
print(write_one(f/'combined6-preflight.json',res),res['units'])
