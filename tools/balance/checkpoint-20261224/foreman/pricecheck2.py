"""Independent 02 job / combat cost check. No title for a partial advertised role."""
from pathlib import Path
import csv,hashlib,json,collections as co,datetime as dt,re
HERE=Path(__file__).resolve().parent
EV=HERE.parent
C=EV/'combat-coverage'
def csvread(f):
 with f.open(encoding='utf-8-sig',newline='')as s:return list(csv.DictReader(s))
def load(f):return json.loads(f.read_bytes())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(f,x):
 with f.open('x',encoding='utf-8')as s:json.dump(x,s,indent=2)
def check(v,err):
 if not v:raise ValueError(err)
def field(txt,k,block=None):
 if block:txt=re.search('(?m)^'+re.escape(block)+r':\n((?:\t[^\n]*\n)*)',txt).group(1)
 return re.search('(?m)^'+('\t' if block else '')+re.escape(k)+r': (.+)$',txt).group(1)
def main():
 scope={'asianalliance_tankkiller':('002','8a7f5bf30272',300,63.623,74.959,'technical'),
 'tkm_rocketeer':('002','d24a9c371cea',200,37.779,79.425,'technical'),
 'ra1_soviets_dragunovantimaterialsniper':('002','64c6ccaefe4e',420,59.409,71.429,'role'),
 'corrino_sardaukar_laser':('002','68ec022df366',600,28.434,46.091,'role'),
 'corrino_trooper':('002','ec48a9a24165',200,80.178,31.028,'role'),
 'harkonnen_rockettrooper':('003','ede20d3c6e69',200,74.074,19.811,'role')}
 d=C/'price-02';p=d/'provenance.json';prov=load(p)
 check(digest(p)=='ec6ca477a82032487cfe9b3cbeae4a52d1c10d4e104696b8bbc5fe37c75ee9f5','manifest')
 for k,h in prov['hashes'].items():check(digest(d/k)==h,k)
 for a in csvread(d/'affordability.csv'):
  budget=int(a['budget']);price=int(a['purchase_price']);n,rem=divmod(budget,price)
  check((n,rem,price-rem)==tuple(int(a[k])for k in ('whole_units','remaining','extra_for_next')),'thresholds')
 arms={a['actor_id']:a for a in csvread(d/'peer-traits.csv')}
 t=HERE/'0944-repaired';cal=HERE/'calibration02-baseline';manifest=load(cal/'proof.json')
 check(digest(cal/'proof.json')=='421988e7da70004d370a42f9abdfee4a2ed445eb1f8f35f12a3945b07fc06b2a' and digest(cal/'rounds.csv')==manifest['rounds'],'calibration')
 wave=load(t/'proof-groups.json')
 check(not wave['results']['declined'],'declined groups')
 sources={v['idx']:v['sha256']for v in wave['packs'] if v['stage']=='primary'}
 data=csvread(t/'verified-rounds.csv')
 check(all(r['source_sha256']==sources[int(r['batch'])]for r in data),'wave')
 data+=csvread(cal/'rounds.csv');group=csvread(d/'same-objectives.csv')
 by=co.defaultdict(list)
 for r in data:by[r['actor_id'],r['opponent'],r['role']].append(r)
 evidence={}
 for id,(version,h,price,low,minenemy,state) in scope.items():
  f=C/'decisions'/(id+'-'+version+'.json');record=load(f);tech=state=='technical'
  check(digest(f).startswith(h)and record['decision']=='retain' and (record['price_status']=='verified')==tech and record['actor_id']==id and record['case_count']==20,id)
  actor=next(x/(id+'.yaml')for x in [HERE/'price02-active',HERE/'price02-complements']if (x/(id+'.yaml')).exists())
  values=actor.read_text(encoding='utf-8-sig')+'\n';a=arms[id]
  check(int(field(values,'Cost','Valued'))==int(a['price'])==price and field(values,'Prerequisites','Buildable')==a['gate'] and field(values,'HP','Health')==a['hp'] and field(values,'Speed','Mobile')==a['speed'] and '\tWeapon: '+a['weapon']+'\n'in values,'native '+id)
  weapon=HERE/'price02-arms'/(a['weapon']+'.yaml')
  if weapon.is_file():
   z=weapon.read_text(encoding='utf-8-sig')
   check(field(z,'ReloadDelay')==a['reload'] and field(z,'Range')==a['range_world'] and field(z,'ValidTargets')==a['targets'] and '\tDamage: '+a['primary_raw']+'\n'in z,'weapon '+id)
  else:check(not tech,'price needs weapon')
  intents=[];counters=[];sides={};cases=[t for t in group if t['actor_id']==id]
  check(len(cases)==5,'cohort size')
  for r in cases:
   opp=r['opponent'];role=r['role'];arr=by[id,opp,role]
   check(len(arr)==4 and {(int(x['gap']),int(x['orientation']))for x in arr}=={(4,1),(4,-1),(12,1),(12,-1)},'missing starts')
   check(all(int(x['spend'])==int(r['spend'])==int(r['count'])*price and int(x['opponent_spend'])==int(r['enemy_spend']) for x in arr),'spend')
   win=role=='intended';check((win or role=='counter') and all(x['outcome']==('won' if win else 'lost')for x in arr)and int(r['wins'if win else 'losses'])==4,'outcome')
   ms=[float(x['margin_pct'])*(1 if win else -1) for x in arr]
   check(min(ms)==float(r['own_min_win_pct'if win else 'enemy_min_win_pct']),('margin',id,opp))
   (intents if win else counters).extend(ms)
   sides[opp]=dict(role=role,spend=int(r['spend']),opponent_spend=int(r['enemy_spend']),worst_margin=min(ms),min_ticks=min(int(x['ticks'])for x in arr),max_ticks=max(int(x['ticks'])for x in arr),raw=arr[0]['source_sha256'])
  check((len(intents),len(counters),min(intents),min(counters))==(12,8,low,minenemy),id)
  evidence[id]=dict(cost=price,decision=digest(f),state=state,source=record['technical_scope'],native=digest(actor),weapon=digest(weapon)if weapon.exists()else None,verified=sides,remaining=record['retest'])
  print(id,price,state)
 now=dt.datetime.now(dt.timezone.utc).isoformat();out=HERE/'price02-check.json'
 save(out,dict(at=now,source=digest(p),claims=evidence,independent=[digest(q)for q in (t/'proof-groups.json',t/'verified-rounds.csv',cal/'proof.json')],limits='Controlled attack-move and Defend commands. Only Tank Killer and Rocketeer have supported base prices here. No bot default stance, upgrades, production or integrated clearance. Japanese Tankbuster ground-only results are incomplete for the advertised job.'))
 save(HERE/'verified/0004-specialist-prices.json',dict(items=[dict(kind='primary_combat',id=k,state=v['state'],asof=now,proof=out.relative_to(EV).as_posix(),sha256=digest(out),open=v['remaining'])for k,v in evidence.items()]))
 print(now,digest(out))
if __name__=='__main__':main()
