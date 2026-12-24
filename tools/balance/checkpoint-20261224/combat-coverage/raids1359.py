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
a=F/'field1345';img=json.loads((F/'field04-image-use-41-44.json').read_bytes());uu={x['uid']:x['run'][8:10]for x in img['groups']};act=read(a/'actors.csv');sides=read(a/'sides.csv')
from bisect import bisect_right
eco=json.loads((a/'economic-pressure.json').read_bytes());index=json.loads((a/'match-index.json').read_bytes())
assert hashlib.sha256((a/'match-index.json').read_bytes()).hexdigest()==eco['input']
rows=[]
for rec in sorted(index['proof'],key=lambda v:v['uid']not in uu):
 uid=rec['uid'];game=D.parent/rec['source_path']
 raw,=game.rglob('cameo-ai-economy-raw.jsonl');s=raw.parent
 def load(path,sha=None):
  b=path.read_bytes();h=hashlib.sha256(b).hexdigest()
  if sha:assert sha==h
  return [json.loads(l)for l in b.decode('utf-8-sig').splitlines()if l.strip()]
 pulses=load(s/'cameo-ai-economy-health.jsonl',eco['source'][uid]['health'])
 who={v['player']:v['faction'] for v in pulses}
 if len(set(who.values()))!=2:continue
 eng=load(s/'cameo-ai-engagements.jsonl',rec['sources']['engagements'])
 credits=load(raw,eco['source'][uid]['raw'])
 assert all(x['game_uid']==uid for x in pulses+credits+eng)
 for seat,fac in who.items():
  side,=[v for v in sides if v['uid']==uid and v['faction']==fac]
  deltas=collections.Counter()
  for x in credits:
   if x['kind']=='resource-accepted-tick'and x['evidence']['accepted_credit']:deltas[x['tick']]+=x['evidence']['credited_value']*(1 if x['player']==seat else -1)
  ticks=[-1];net=[0]
  for t in sorted(deltas):ticks.append(t);net.append(net[-1]+deltas[t])
  lead=lambda t:net[bisect_right(ticks,t)-1]
  crosses=[t for j,t in enumerate(ticks)if j and net[j]>0>=net[j-1]]
  windows=[x for x in eng if x['seat']==side['seat'] and x.get('outcome',{}).get('enemy_harvesters_killed',0)>0]
  lo=min((x['start_tick']for x in windows),default=None);hi=min((x['end_tick']for x in windows),default=None)
  vals=[lead(lo-1),lead(hi)]+[lead(t)for t in ticks if lo<=t<=hi]if windows else []
  record=dict(uid=uid,faction=fac,vs=side['opponent'],result=side['outcome'],first_window_lower=lo,first_window_upper=hi,first_end_id=min(windows,key=lambda v:v['end_tick'])['record_id']if windows else '',minimum_lead=min(vals,default=None),maximum_lead=max(vals,default=None),first_positive=crosses[0]if crosses else '',final_positive_start=crosses[-1]if crosses and net[-1]>0 else '',final=net[-1],windows=len(windows),raid_bytes=sum(p.stat().st_size for p in s.glob('cameo-ai-raidharv*')))
  rows.append(record)
  if uid in uu or uid[:5]in ('fbf0e','38a30','39b74','efa29'):print(uid[:5],fac,lo,hi,record['minimum_lead'],record['maximum_lead'],record['final_positive_start'],flush=True)
with open('raid-windows-1345.csv','x',newline='')as o:
 w=csv.DictWriter(o,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(len(rows))
