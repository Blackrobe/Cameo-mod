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
from teams04_check import verify
from decisionio import strict,jsonb,encode
out=D/'cabal-field-06';out.mkdir(exist_ok=True)
z=verify('ai','combined-06-field-seed-880606','combined-06','809ef3a6016d2bce')
assert len(z[0])==16 and z[-1]['units']==224
strict(out/'mixed.json',jsonb(z[-1]))
path=F/'field1340/sides.csv'
hashes={}
def load(p):
 hashes[p.relative_to(D.parent).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 return [json.loads(t)for t in p.read_text(encoding='utf-8-sig').splitlines()if t.strip()]
rows=[]
for a in dirs:
 p=next(a.rglob('cameo-ai-matches.jsonl'));matches=load(p);uid=matches[0]['game_uid']
 eco=load(p.parent/'cameo-ai-economy-raw.jsonl');pulses=load(p.parent/'cameo-ai-economy-health.jsonl')
 q=load(next(p.parent.glob('cameo-ai-unit-queue-*.jsonl')))
 players={x['faction']:x['player'] for x in pulses}
 assert len(players)==2 and all(v['game_uid']==uid for v in eco+pulses+q+matches)
 dark=min(x['tick']for x in q if x['type']=='cabal_upgrade_darkarmament'and x['kind']=='ready')
 for m in matches:
  fac=m['player']['faction'];s,=[x for x in read(path)if x['uid']==uid and x['faction']==fac]
  role='scrin_harvester'if fac=='scrin'else fac+'_tiberiumharvester'
  u,=[v for v in m['arsenal']if v['type']==role]
  ticks=[(x['tick'],x['evidence']['credited_value'])for x in eco if x['kind']=='resource-accepted-tick'and x['player']==players[fac]and x['evidence']['accepted_credit']]
  sums={str(t):sum(b for a,b in ticks if a<=t)for t in [4000,7000,10000,dark,99999]}
  rows.append(dict(match=a.name[8:10],uid=uid,faction=fac,result=s['outcome'],income=s['income'],subsidy=s['insurance'],minus_subsidy=int(s['income'])-int(s['insurance']),harvesters=u['created'],lost=u['lost'],darkarmament=dark,accepted4000=sums['4000'],accepted7000=sums['7000'],accepted10000=sums['10000'],acceptedDark=sums[str(dark)],acceptedEnd=sums['99999'],last_accepted=max(t for t,b in ticks)))
  print(fac,list(rows[-1].values())[7:])
strict(out/'field.csv',encode(rows));strict(out/'inputs.json',jsonb(hashes))
