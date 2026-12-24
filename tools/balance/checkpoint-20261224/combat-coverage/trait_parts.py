"""Extract small bounded views of all resolved trait data to spare game driver memory."""
from role_pairs import *
z=json.loads(gzip.decompress((D/'actor-traits.json.gz').read_bytes()))
assert z['hash']==acq['hash']
sources=z['sources']
owner={};utility={};effects=[];relevance=[];old={}
for n,data in z['traits'].items():
 refer={};abil={}
 for k,v in data.items():
  t=k.split('@')[0]
  if not isinstance(v,dict):continue
  if t not in ('Buildable','FactionCA','StartingUnits')and (any('Faction'in i for i in v)or t in {'BodyOrientation','RenderSprites','RenderVoxels','GrantConditionOnInternalOwner','GrantConditionOnBotOwner','GrantConditionOnBotOwnerCA','ProvidesPrerequisite','GrantConditionOnPrerequisite','GrantConditionOnFaction','GrantConditionOnCombatantOwner','RequiresSpecificOwners','ProducibleWithLevel','QuantizeFacingsFromSequence','SpawnActorOnDeath','Production','GainsExperience','FreeActor','Transforms'}):
   refer[k]=v
  if any(p in t for p in ['Proximity','Gives','Charged','Detonate','Captur','Charge','Owner','Radar','ShieldGenerator','Stealth','Repair','Heal','Spawn','Local','Passenger','Cargo','Detect','Support','Infiltrat','Control','Produce','Transform','ConditionOnDeploy','Weapon','Jammer','Deliv','Power','Gate','Cloak','GrantExternal','Targetable','Shield','Transform','ConditionOnPrerequisite','Harvester','Resupply','Trait','Deploy','Capture','Carryall','Hacks','Propagat','Ability']):
   abil[k]=v
  if t=='GrantConditionOnPrerequisite':
   for p in spl(v.get('Prerequisites')):
    p=p.strip('!~').lower();c=v.get('Condition','')
    use=sorted(set(k2 for k2,x in data.items() if isinstance(x,dict)and any(c and c in str(x.get(h)or'')for h in ('RequiresCondition','PauseOnCondition'))))
    effects.append(dict(consumer=n,grant=k,prerequisite=p,condition=c,uses=many(use),source=sources[n][k]))
  if t in ('ProvidesPrerequisite','ProvidesTechPrerequisite','ProvidesTeamProxyActor','ProvidesDelayedPrerequisite'):
   relevance.append(dict(provider=n,trait=k,prerequisite=v.get('Prerequisite')or n,requires=v.get('RequiresPrerequisites',''),factions=v.get('Factions',''),condition=v.get('RequiresCondition',''),source=sources[n][k]))
 owner[n]=refer
 if n in eligible or n in ('player','world'):utility[n]=abil
def out(n,x):
 with gzip.open(D/(n+'.json.gz'),'wt',encoding='utf8',compresslevel=1)as f:json.dump(x,f,separators=(',',':'))
out('owner-traits',owner);out('utility-traits',utility)
save(D/'tech-effects.csv',encode(effects));save(D/'prerequisite-providers.csv',encode(relevance))
print(len(effects),len(relevance),len(utility))
print(collections.Counter(k.split('@')[0]for n in eligible for k,v in owner[n].items()if any('Faction'in i for i in v)))
print([(k,str(v)[:143])for k,v in owner['scrin_seeker'].items()if k.split('@')[0] in ('BodyOrientation','RenderSprites','GrantConditionOnInternalOwner')])
