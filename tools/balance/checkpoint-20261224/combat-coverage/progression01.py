import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}
q1200=F/'routes1223'
rev={x['id']:x for x in read(q1200/'review-signals.csv')}
obs=read(q1200/'appearances.csv')
def im(k):return json.loads((F/'rules-reader'/(k+'.json')).read_bytes())
db=im('integration-03')
d={k.lower():x for k,x in db['rules'].items()};we={k.lower():x for k,x in db['weapons'].items()}
def vals(n,pat,ws=False):
 s=(we if ws else d)[n.lower()]
 return '\n'.join(p for p in re.split(r'(?m)(?=^[^\t\n ])',s) if re.match(pat,p))

from decisionio import strict,encode,jsonb
import subprocess
p=D/'progression-01'
p1=p/'paid.lua'
subprocess.run(['luac','-p',str(p1)],check=True)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
events=read(F/'field1223/events.csv')
listings=[];meta=[];checks=[]
for h,(side,fac,u,up)in enumerate([('cabal','cyborgfactory','rocketcyborg','darkarmament'),('ts_gdi','barracks','lightinfantry','seretraining'),('ts_nod','warfactory','attackbuggy','mobilityspecialization')]):
 unit=side+'_'+u;tech=side+'_upgrade_'+up;producer=side+'_'+fac;radar=side+'_radar'
 assert 'Produces: Upgrades'in vals(radar,'Production@')and 'ProvidesPrerequisite@buildingname:'in d[radar]
 assert 'Type: Upgrades'in vals('player','ClassicProductionQueue@UPGRADES')
 assert 'ProductionQueue@' in d[producer]
 assert tech in d[unit]and radar in d[tech]and '~'+producer in d[unit]
 cost=int(mt[unit]['cost']);bill=int(mt[tech]['cost'])
 for i in [0,1]:
  listings.append(dict(owner='Multi'+str(2*h+i),faction=side,bot=False,role='control'if i else'paid',x=20+56*i,y=16+32*h,unit=unit,local_queue=producer,tech=tech,classic_upgrade_producer=radar,start_cash=12345,expected_cash=12345-2*cost-(0 if i else bill),expected_units=2))
 for x in obs:
  if x['id']!=tech or x['own']!='1'or not x['queued']or not x['ready']:continue
  eid=x['uid'],x['seat']
  related=[r for r in obs if (r['uid'],r['seat'])==eid and r['id']==unit]
  placements=[r['placed']for r in obs if (r['uid'],r['seat'])==eid and r['id']==radar and r['placed']]
  checks.append(dict(uid=x['uid'],seat=x['seat'],map=x['map'],enemy=x['opponent'],research=tech,price=bill,radar_placed=placements[0]if placements else'',first_request=x['queued'],first_ready=x['ready'],observed_span=int(x['ready'])-int(x['queued']),unit=unit,unit_price=cost,unit_first_ready=related[0]['ready']if related else'',insurance=x['insurance_pct']))
 meta.append(dict(faction=side,research=tech,price=bill,equivalent_units=round(bill/cost,3),affected=unit,consumer_effects=' | '.join(k.replace('\n',' ')for k in re.split(r'(?m)(?=^[^\t\n ])',d[unit])if tech in k and not k.startswith('ActorStatValues'))))
for name,a in [('players',listings),('field',checks),('effect',meta)]:strict(p/(name+'.csv'),encode(a))
strict(p/'plan.json',jsonb(dict(version=1,script=sha(p1),files={k:sha(p/k)for k in ['players.csv','field.csv','effect.csv']},evidence=sha(q1200/'appearances.csv'),map='Reuse 98x98 empty flat map, six locked nonbot playable seats per players.csv with no starting actors, no observer seat, no crates, no income, multipleproductionqueues, full tech availability without AllTech. Default upgrades gate enabled. Cash 12345 each. Three independent mirrored pairs in separate lanes. No attack orders, no launched match by author.',runtime='Use field-build-04 with no other overlays. Maximum 8200 game ticks. Verify six end markers, three paid bills, three repeat refusals, six pre-radar refusals, twelve real units, per-seat net cash and no damage, exception, foreign units or external money. Explicit [PROGRESS01BATCH] success=true reason=three-mirrors required.',interpretation='Buildings supplied separately. Player.Build on player-owned ClassicProductionQueue@UPGRADES; producer.Build on local production queue. Busy flag alone is insufficient. No claim of damage bonus on actual firing. Placement and ordinary income are separate.',seats=listings)))
print(sha(p/'plan.json'),len(checks),[(v['owner'],v['expected_cash'])for v in listings])
