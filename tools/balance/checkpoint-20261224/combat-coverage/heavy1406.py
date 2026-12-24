import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}
q1200=F/'routes1200'
rev={x['id']:x for x in read(q1200/'review-signals.csv')}
obs=read(q1200/'appearances.csv')
def im(k):return json.loads((F/'rules-reader'/(k+'.json')).read_bytes())

e=D.parent/'economy/field04-cabal-reciprocals-20261224T0602Z'
dirs=sorted(e.glob('economy_*'))
from decisionio import strict,encode
rows=[]
for t in ('04','05'):
 p=F/('compact'+t);proof=json.loads((p/'proof.json').read_bytes())
 for k in ('pairs','rounds'):assert hashlib.sha256((p/(k+'.csv')).read_bytes()).hexdigest()==proof[k]
 raw=D.parent/f'harness/rifle-compact-{t}-seed-880918/actor_receipts.json'
 receipts=json.loads(raw.read_bytes());rs=read(p/'rounds.csv')
 assert len(receipts)==len(rs)==68
 for v in rs:
  k=int(v['round']);x=receipts[k-1];z=x['result']
  assert (k,v['actor_id'],v['opponent'],v['outcome'],int(v['ticks']))==(z['round'],x['actor_id'],x['opponent'],z['outcome'],z['ticks'])
  if v['opponent']!='td_gdi_battletank' or x['enemy_count']!=1:continue
  assert x['enemy_hp']==151000 and x['count']in (11,12)
  if z['outcome']=='timeout':assert z['survived']and z['enemy_hp']and z['first_hurt']>=0 and z['enemy_first_hurt']>=0
  rows.append(dict(arm=t,actor=v['actor_id'],count=x['count'],gap=x['gap'],orientation=x['orientation'],**z,source=hashlib.sha256(raw.read_bytes()).hexdigest()))
assert len(rows)==48
strict(D/'compact-heavy-1406.csv',encode(rows))
