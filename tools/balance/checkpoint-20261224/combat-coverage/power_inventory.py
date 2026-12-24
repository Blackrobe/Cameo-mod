"""Inventory of player-usable powers, parents and separate delivered payloads."""
from reference import *
import re
from scoped import mobile as workspace
sys.path.insert(0,str(workspace/'tools/audit'))
from miniyaml import Ruleset
class Active(Ruleset):
 def _merge_files(self,paths):
  if paths is self.manifest.sequences:return {}
  return super()._merge_files(paths)
crews={n:set(f for f,names in O.items()if n in names)for n in A}
rs=Active(workspace)
def src(node):
 try:return Path(node.file).resolve().relative_to(workspace).as_posix()+':'+str(getattr(node,'line',''))
 except:return str(node.file)+':'+str(getattr(node,'line',''))
def parentunits(k):
 n=rs.resolve(k)
 if n:
  for tr in n.children:
   if tr.key.split('@',1)[0] in ('Transforms','FreeActor','TransformOnCondition','GivesExperience','SpawnActorOnDeath','ProduceActorPower','CarrierMaster','CarrierMasterCA','AttackDroneMaster','Cargo','ProductionAirdrop','SpawnActorsOnSell','AttackGarrisoned','MissileSpawnerMasterCA','GrantConditionOnPrerequisite'):
    for attr in ('Actor','Actors','InitialUnits','IntoActor','Types','MissileActors'):
     for a in spl(tr.get(attr)):
      if a.lower() in A and a.lower()!=k:yield a.lower(),tr.key,src(tr)
routes=[]
for k in sorted(crews):
 if not crews[k]:continue
 for a,tr,s in parentunits(k):
  routes.append(dict(host=k,child=a,trait=tr,factions=many(sorted(crews[k])),queue=field(A[a],'Buildable','Queue'),source=s,primary_id=a in eligible))
def contract(k):
 if re.search('Repair|Heal|Shield|IronCurtain|Invuln|Protect|Cloak|ForceField|Regenerat|Barrier',k,re.I):return 'protect','Compare survival with and without effect, duration, expiry, cost and counter.'
 if re.search('Spawn|Produce|Drop|Reinforcement|Paratroop|Summon|Transport',k,re.I):return 'delivery','Measure actor count, delivery delay, denial and death cleanup, then compare to purchase cost.'
 if re.search('Vision|Reveal|Radar|Satellite|Recon|Spy|Scout|Detector|Shroud',k,re.I):return 'vision','Check visible radius, concealment, counter-detection, expiry and cooldown.'
 if re.search('EMP|Disable|Freeze|Stun|MindControl|Debuff|Jammer|Chaos|Stasis|Capture',k,re.I):return 'control','Measure targets disabled, immunity, duration, recovery, allied exposure and repeat-cast gaps.'
 if re.search('Chrono|Teleport|Phase|Recall|Wormhole',k,re.I):return 'mobility','Check destination, cargo, pathing, retreat value and obstruction.'
 if re.search('Attack|Bomb|Missile|Nuke|Cannon|Strike|Damage|Weapon|Explosion|Storm|Laser|Artillery|Impact',k,re.I):return 'strike','Check warning, damage, movement escape, cooldown, protected and allied targets.'
 if re.search('Upgrade|Condition|Buff|Speed|Boost|Overdrive|Overcharge|Veterancy',k,re.I):return 'modifier','Compare effect on and off, stacking, overlap, expiry and enabled targets.'
 return 'ability','Confirm trigger, legal targets, availability and actor-specific effect before price comparison.'
rows=[];allforms=collections.Counter()
for host in sorted(A):
 if not crews[host]:continue
 x=rs.resolve(host)
 for tr in x.children:
  ty=tr.key.split('@')[0]
  if not ty.endswith(('Power','PowerCA')) or ty in ('Power','ScalePower','ModifyPower','ProvidesPower','ConditionalPower','GrantConditionOnPower','InfiltrateForSupportPower'):continue
  allforms[ty]+=1
  def g(p):return tr.get(p)or''
  title=g('Name')or g('Description')or g('OrderName')or tr.key
  k=tr.key+' '+title+' '+g('Weapon')+' '+g('Condition')
  cat,accept=contract(k)
  rows.append(dict(power_id=host+'#'+tr.key,host_id=host,factions=many(sorted(crews[host])),host_cost=price(host),role=cat,trait=tr.key,name=title,order=g('OrderName'),prerequisites=g('Prerequisites'),requires=g('RequiresCondition'),pause=g('PauseOnCondition'),charge=g('ChargeInterval'),duration=g('Duration'),grants=g('Condition'),weapon=g('Weapon'),delivers=g('Actors')or g('Actor')or g('UnitType'),cost=g('Cost'),target=g('TargetTypes')or g('ValidTargets'),source=src(tr),actor_source=A[host]['__source'],decision='unresolved',proof='',test=accept,blocker='activation and counter test outstanding',risk='Conditional and shared providers can describe one activation.',integration='pending',owner_acceptance='pending'))
assert len(rows)==len({x['power_id']for x in rows})
save(D/'powers.csv',encode(rows));save(D/'dependencies.csv',encode(routes))
print(len(rows),len(set(x['host_id']for x in rows)),len(routes),allforms.most_common(20))
print('delivered',[(x['host'],x['child'],x['trait'])for x in routes if x['child']=='tsprobe'][:4])
