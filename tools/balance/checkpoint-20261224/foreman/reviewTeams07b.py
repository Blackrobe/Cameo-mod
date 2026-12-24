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

b=cd/'combined-07';tr=b/'teams.json';a=read(b/'adapter.json');nt=f/'rules-reader/stock.json';source=read(nt);m=f/'field1340';image=m/'match-index.json'
assert dig(tr)=='7ca6369eb8f370c41f2ccf8f59d724d7df0f9f3d104a5e1d32c549792d7c6473'
assert all(dig(b/x)==v for x,v in a['files'].items())and a['actors']==180 and a['cases']==24
q=read(b/'field.json');assert q['field']==dig(image)
assert all((ev/key).resolve().is_relative_to(ev) and dig(ev/key)==sig for key,sig in q['raw'].items())
signals=rows(b/'readiness.csv')
assert {x['package']for x in signals if x['uid'].startswith('08361')and x['first_observed']}=={'ann','dev','reap','heavy','line'}
assert all(x['applicable_triggers']==x['products']==x['possible_hazards']=='[]'for x in rows(b/'safety.csv'))
units={x['actor']for x in rows(b/'safety.csv')};assert len(units)==7
wh={k.lower():v for k,v in source['weapons'].items()};deployment={}
st={r['actor_id']:r for r in rows(cd/'stance-01/roster.csv')}
# Match passive death triggers to damage types actually available on this dry map.
damage=set();gates=set()
for k in units:
 v=source['rules'][k];traits=re.split(r'\n(?=[^\t])',v)
 weapons=set(re.findall(r'(?m)^\t(?:Empty)?Weapon: (\S+)',v))
 assert weapons and st[k]['ai']=='AttackAnything'
 for w in weapons:
  for typ in re.findall(r'(?m)^[\t ]*DamageTypes?:[ \t]*([^\n]*)',wh[w.lower()]):damage.update(t.strip()for t in typ.split(','))
  assert not re.search(r'(?m)^Warhead[^\n]*: (?:CreateResource|CreateTintedCells)',wh[w.lower()]),w
 for trigger in (z for z in traits if z.startswith('SpawnActorOnDeath')):
  if 'RequiresCondition: wc2_cond_polymorph' in trigger:continue
  tags=re.findall(r'(?m)^\tDeathType: (.+)',trigger);assert tags
  gates.update(t.strip()for typ in tags for t in typ.split(','))
 assert all('TiberiumDeath'not in z for z in traits if z.startswith(('FireWarheadsOnDeath','EjectOnDeath'))),k
 deployment[k]=dict(rule=sha(v.encode()),weapons={w:sha(wh[w.lower()].encode()) for w in sorted(weapons)})

assert gates and damage and not gates.intersection(damage) and not {'TiberiumDeath','BruteMutate','QuestionMutate'}.intersection(damage)
aa=read(tr)['cases'];forms={(int(x['round']),x['side'].lower(),int(x['index'])):x for x in rows(b/'formation.csv')}
assert len(aa)==24 and len(forms)==180
seen=co.Counter();groups=co.defaultdict(set)
for i,t in enumerate(aa,1):
 assert t['round']==i and t['cap_ticks']==1750 and t['owner_a']=='scrin' and t['owner_b']=='ts_gdi' and t['spend_a']==3000 and t['spend_b'] in (3000,3004)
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
assert len(groups)==6 and set(seen)==units and sum(seen.values())==180 and all(z=={(4,1),(4,-1),(12,-1),(12,1)} for z in groups.values())

for i in (0,12):
 for j in range(4):
  g=i+j;assert aa[g]['b']==aa[g+4]['b']==aa[g+8]['b']
for i in range(12):assert aa[i]['a']==aa[i+12]['a']
res=dict(control=dig(tr),control_manifest={z.name:dig(z)for z in b.glob('*') if z.is_file()},cases=24,units=dict(seen),effects=deployment,verified_absent=sorted(gates),damage_types=sorted(damage),stock='d9bca9e2fa09800d',index=dig(image),native=dig(nt),limit='Dry ground, no modifiers. One primary opponent. Nominal purchases match actual observed formation subsets, not simultaneous cross-faction fields. No contribution attribution to solo members.')
print(write_one(f/'combined7-preflight.json',res),res['units'])
