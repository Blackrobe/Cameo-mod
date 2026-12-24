"""Independent base job and price verification for three specialist cases. No endorsement of upgrades or full matches."""
from pathlib import Path as p
import csv,json,hashlib,re,datetime as dt,collections as co
here=p(__file__).resolve().parent
ev=here.parent; src=ev/'combat-coverage'
def rows(f):
 with f.open(encoding='utf-8-sig',newline='')as x:return list(csv.DictReader(x))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())
def save(f,x):
 with f.open('x',encoding='utf-8')as a:json.dump(x,a,indent=2)
assert __debug__
rc=here/'calibration01-baseline';x=load(rc/'proof.json')
assert sha(rc/'proof.json')=='aa4ff83435b6db0373ffca967279bcfdcd864f0b2643f7c3d26f7b5c5af4e79f'
assert x['rounds']==sha(rc/'rounds.csv') and x['pairs']==sha(rc/'pairs.csv')
s=here/'0926-twohour';b=here/'bazooka-02-role.json';assert sha(b)=='951ceb1e57178a05e445ac457895877501fa6a49cfc82795151f49a06cb148a3'
proof=load(s/'proof-groups.json')
assert proof['results']['declined']==[]
pack={q['idx']:q['sha256']for q in proof['packs']if q['stage']=='primary'}
allpairs=rows(rc/'rounds.csv')
for r in rows(s/'verified-rounds.csv'):
 assert r['source_sha256']==pack[int(r['batch'])]
 allpairs.append(r)
for r in load(b)['cases']:
 if r['arm']!='baseline':continue
 allpairs.append(dict(actor_id='army_bazooka',opponent=r['opponent'],role=r['role'],gap=r['gap'],orientation=r['orientation'],spend=r['expense'],opponent_spend=r['opposition'],outcome=r['outcome'],margin_pct=r['winner_pct']*(1 if r['outcome']=='won'else -1)))
config={'army_bazooka':('006','ec5c3892393fb86c',440,30000,'~army_barracks',20,12,12,54.093,90.483,'technical'),'cabal_ascended':('002','5f18bda8d8cf2742',900,70000,'~cabal_cyborgfactory, ~cabal_promotion_ascended',12,8,0,62.822,53.889,'technical'),'atreides_rockettrooper':('002','48a0654be6376796',200,40000,'~atreides_barracks',12,8,12,80.551,31.727,'role')}
pp=src/'price-01';aff=rows(pp/'affordability.csv');peer=rows(pp/'peer-traits.csv')
for r in aff:
 n=int(r['budget']);cost=int(r['purchase_price']);a,rem=divmod(n,cost)
 assert (a,rem,cost-rem)==tuple(int(r[f])for f in ('whole_units','remaining','extra_for_next'))
native=here/'price01-active'
def traits(id):
 text=(native/(id+'.yaml')).read_text(encoding='utf-8-sig')
 return {x:dict(re.findall(r'(?m)^\t([^:\t]+): ([^\n]+)$',b))for x,b in re.findall(r'(?m)^([^:\t\n]+):\n((?:\t[^\n]*\n)*)',text+'\n')}
assert set(traits('cabal_promotion_ascended')['Buildable']['Prerequisites'].split(', '))=={'~cabal_constructionyard','!cabal_promotion_ascended','cabal_promotion_devout','rank1'}
assert traits('cabal_rocketcyborg')['Armor@Secondary']['Type']=='Light' and traits('cabal_ascended')['Armor@Secondary']['Type']=='Medium'
raw=rows(pp/'same-objectives.csv')
evidence={};items=[]
for id,(ver,key,cost,hp,gate,n,m,k,win,loss,state)in config.items():
 f=src/'decisions'/(id+'-'+ver+'.json');assert sha(f).startswith(key)
 a=load(f);assert a['actor_id']==id and a['decision']=='retain'and a['case_count']==n+m+k and (a['price_status']=='verified')==(state=='technical')
 u=traits(id);assert (int(u['Valued']['Cost']),int(u['Health']['HP']),u['Buildable']['Prerequisites'])==(cost,hp,gate)
 assert u['Buildable']['BuildDurationModifier']=='100' and u['Buildable']['Queue']=='Infantry, RAInfantry'
 cells=co.defaultdict(list)
 for y in allpairs:
  if y['actor_id']==id:cells[(y['role'],y['opponent'])].append(y)
 outcomes={}; allm=co.defaultdict(list)
 for (r,opp),lines in cells.items():
  assert len(lines)==4 and {(int(z['gap']),int(z['orientation']))for z in lines}=={(4,-1),(4,1),(12,-1),(12,1)}
  vals=[float(z['margin_pct']) for z in lines]
  for row in lines:
   assert int(row['spend'])%cost==0 and abs(int(row['spend'])-int(row['opponent_spend']))*100<=5*min(int(row['spend']),int(row['opponent_spend']))
  if r=='intended':assert all(z['outcome']=='won'for z in lines)
  if r=='counter':assert all(z['outcome']=='lost'for z in lines)
  q=[z for z in raw if z['actor_id']==id and z['opponent']==opp and z['role']==r]
  assert len(q)==1,(id,opp,r,len(q))
  z=q[0];assert int(z['wins'])==sum(l['outcome']=='won'for l in lines) and int(z['losses'])==sum(l['outcome']=='lost'for l in lines)
  assert (int(z['spend']),int(z['enemy_spend']))==(int(lines[0]['spend']),int(lines[0]['opponent_spend']))
  allm[r]+=vals
  outcomes[opp]=dict(role=r,spend=int(z['spend']),enemy=int(z['enemy_spend']),wins=int(z['wins']),losses=int(z['losses']),low=min(vals),high=max(vals))
 assert [len(allm[r])for r in ('intended','counter','peer')]==[n,m,k]
 assert (min(allm['intended']),-max(allm['counter']))==(win,loss)
 if id=='army_bazooka':assert [outcomes[v]['wins']for v in ['td_gdi_rocketsoldier','td_nod_rocketsoldier','ts_nod_rocketinfantry']]==[4,2,0]
 if id=='atreides_rockettrooper':assert min(allm['peer'])==78.141
 evidence[id]=dict(cost=cost,job='anti-armor and air with rifle counter',state=state,pre=gate,checks=outcomes,decision=sha(f),native=sha(native/(id+'.yaml')),scope=a['technical_scope'],remaining=a['retest'])
 print(id,state,len(outcomes),n,m,k,win,loss)
now=dt.datetime.now(dt.timezone.utc).isoformat();out=here/'price01-check.json'
save(out,dict(at=now,cases=evidence,inputs={f.relative_to(ev).as_posix():sha(f)for f in [s/'proof-groups.json',s/'verified-rounds.csv',rc/'proof.json',b,pp/'same-objectives.csv',pp/'affordability.csv',pp/'peer-traits.csv',native/'cabal_promotion_ascended.yaml',native/'cabal_rocketcyborg.yaml']},limits='Base kit and 440/900 prices only. Atreides job only pending stat and price retest. No normal production, mixed army, promotion, upgrade, full game, human or faction credit.'))
for ident,v in evidence.items():items.append(dict(kind='primary_combat',id=ident,state=v['state'],asof=now,proof=out.relative_to(ev).as_posix(),sha256=sha(out),open=v['remaining']))
save(here/'verified/0003-specialist-prices.json',dict(items=items))
print(sha(out))
