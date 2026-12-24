"""Read one resolved actor at a time. Build conservative actor/weapon dependency reverse closure for map hazards."""
from terrain_watch import *
def all_traits():
 dec=json.JSONDecoder()
 with gzip.open(D/'actor-traits.json.gz','rt',encoding='utf-8')as f:
  data=f.read(1048576)
  assert json.loads(data.partition(',"traits":')[0]+'}')['hash']==acq['hash']
  data=data.partition('"traits":{')[2];pos=0;count=0
  while True:
   if len(data)-pos<524288:
    data=data[pos:]+f.read(1048576);pos=0
   if data[pos]=='}':break
   if data[pos]==',':pos+=1
   n,pos=dec.raw_decode(data,pos);assert data[pos]==':';pos+=1
   while True:
    try:entry,pos=dec.raw_decode(data,pos);break
    except json.JSONDecodeError:
     extra=f.read(1048576);assert extra;data=data[pos:]+extra;pos=0
   count+=1;yield n,entry
  assert count==len(A),count
def tokens(v):
 if isinstance(v,str):
  for e in re.split(r'[\s,|]+',v.lower()):yield e
 if isinstance(v,dict):
  for k,z in v.items():
   if k!='$':yield k.lower()
   yield from tokens(z)
def products(v):
 if not isinstance(v,dict):return
 for k,z in v.items():
  if re.search(r'(?:Weapon|Actors?|Passengers?|Units?|UnitTypes?|Spawn|Aircraft|Bomb|Missiles?|Types|TransformsInto|IntoActor|Crew|Cargo|Results?|Produces|Loaded|Payload|Host|Slave|Fragment|Cluster|Children|Drones?|TargetActor|Product|UnitNames?|DropItems|Projectile|Ammo|Ordnance|Replacements?|Proxies|UnitType|UnitId|ActorType|UnitTypes|Entity|UnitsPerSpawn|Squad|DropPod|Attackers?|PassengerTypes?|Reinforcements?|Producers?|Minions?)(?:s|Types?|Names?|Ids?)?$',k,re.I):
   yield from tokens(z)
  elif isinstance(z,dict):yield from products(z)
def dependents(tints=False):
 active=set()
 for w in ('primary','confirmation'):
  for b in jload(R/f'wave2-{w}-mixed-plan/plan.json')['batches']:
   for row in b['records']:active.update([row['actor_id'],row['opponent']])
 by=collections.defaultdict(list);cfg={};ct=0
 for n,o in all_traits():
  ct+=1
  for k,v in o.items():
   t=k.split('@')[0]
   if n in ('corrino_sardaukar_sword','corrino_sardaukar_berserker') and any(y in t for y in ('Range','Charge','Melee')):cfg.setdefault(n,{})[k]=v
   if not any(f in t.lower()for f in ('weapon','armament','spawn','explos','explod','death','cluster','carrier','transform','deploy','fire','generateresource','resourcecreat','giveunit','providesunit','passenger','cargo','strike','bomb','attack','projectile','supportpower','grantconditionon','harvester','product','layer','summon')):continue
   if t in ('Passenger','GrantConditionOnPrerequisite','Production','ProductionQueue','AttackGarrisoned','GrantConditionOnFaction','ProductionQueueCA'):continue
   for a in set(products(v)):
    if a in ('world','player','editorworld','neutral','creeps'):continue
    if a in wc:by['w:'+wc[a]].append(('a:'+n,k))
    if a in A:by['a:'+a].append(('a:'+n,k))
 seeds={}
 for n,w in W.items():
  for k,v in w.items():
   if not k.startswith(('Warhead','Projectile'))or not isinstance(v,dict):continue
   if not tints and v.get('$')=='CreateResource':seeds['w:'+n]=v.get('AddsResourceType')
   if tints and v.get('$')=='CreateTintedCells':seeds['w:'+n]=v.get('LayerName','radioactivity')
   for a in set(products(v)):
    if a in ('world','player','editorworld','neutral','creeps'):continue
    if a in wc:by['w:'+wc[a]].append(('w:'+n,k))
    if a in A:by['a:'+a].append(('w:'+n,k))
 results=[]
 for seed,terrain in sorted(seeds.items()):
  todo=collections.deque([(seed,seed)]);seen={seed}
  while todo:
   s,trail=todo.popleft()
   for prev,link in sorted(by[s]):
    if prev in seen:continue
    seen.add(prev);path=prev+'.'+link+' > '+trail
    if prev.startswith('a:')and (prev[2:]in active or prev[2:]in fighters):results.append(dict(actor_id=prev[2:],wave2=prev[2:]in active,terrain=terrain,mechanism=seed[2:],chain=path))
    todo.append((prev,path))
 print('scanned',ct,len(W),'roots',len(seeds),'paths',len(results),'active',len(active),'cfg',str(cfg)[:360])
 print('active',[(x['actor_id'],x['mechanism'])for x in results if x['wave2']][:22])
 strict(out/('product-tint-paths.csv'if tints else 'product-terrain-paths.csv'),encode_all(results))
 strict(out/'corrino-range.json',jsonb(cfg))
if __name__=='__main__':dependents('tints'in sys.argv)
