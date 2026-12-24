from teams06 import *
from wave3_buffer import guard
sets=[(a,b)for b in ('scrin','screen')for a in ('rocket','reaper')]
keep=set(sum(([a,b]for a,b in sets),[]))
purchases=[x for x in purchase if x['package']in keep]
ready=[x for x in ready if x['package']in keep]
dest.mkdir(exist_ok=True)
spec=[(x['actor'],[],[],[],'')for x in purchases]
assert not guard(spec)
# Dedicated chemistry pack only. Reject any active product, including an allied casualty.
from wave3_buffer import danger
import re
proof=[]
for n in sorted({x['actor']for x in purchases}):
 hooks=[t for t in danger(n)[1]if 'TiberiumDeath'in t[1]]
 native_hooks=[s for s in re.split(r'(?m)(?=^[^\\t\\n ])',live[n])if s.startswith(('SpawnActorOnDeath','FireWarheadsOnDeath'))and 'TiberiumDeath'in s]
 assert not hooks and not native_hooks,(n,hooks,native_hooks)
 proof.append(dict(actor=n,damage='|'.join(sorted(danger(n)[0])),tiberium_death_products=0))
strict(dest/'chemistry.csv',encode(proof))
events=readcsv(origin/'events.csv')
for x in ready:
 own={v['actor']:v for v in events if v['uid']==x['uid']and v['seat']==x['seat']}
 ids=teams[x['package']][1]
 x['queued']=mc.phrase({n:own.get(n,{}).get('first_queued','')for n in ids})
 x['promotion']=own.get('cabal_promotion_ascended',{}).get('first_ready','')
 x['anchored']=bool(x['all_required_ready_by']and x['first_seen_full']and x['first_seen_full']>=x['all_required_ready_by'] and all(own.get(n,{}).get('first_queued')and own[n]['first_ready']and int(own[n]['first_queued'])<=int(own[n]['first_ready'])for n in ids)and(rc not in ids or not x['promotion']or x['first_seen_full']<int(x['promotion'])))
for k in keep:assert any(x['anchored']and x['package']==k for x in ready),k
cases=[];positions=[];windows=[]
for a,b in sets:
 fa,ta=teams[a];fb,tb=teams[b];ca,cb=map(mc.cost,(ta,tb))
 assert 20*abs(ca-cb)<=min(ca,cb)
 for gap,ori in [(4,1),(4,-1),(12,1),(12,-1)]:
  i=len(cases)+1
  u=layout([x for x in purchases if x['package']==a],ori,gap,True)
  v=layout([x for x in purchases if x['package']==b],-ori,gap,False)
  assert len({(t['x'],t['y'])for t in u+v})==len(u)+len(v)and max(len(u),len(v))<=16
  assert min(abs(x['x']-y['x'])for x in u for y in v)==gap
  c=dict(round=i,package=a,profile=b,owner_a=fa,owner_b=fb,gap=gap,orientation=ori,cap_ticks=1750,a=u,b=v)
  for side,us in [('a',u),('b',v)]:
   c['hp_'+side]=sum(t['hp']for t in us);c['spend_'+side]=sum(t['cost']for t in us)
   for j,t in enumerate(us,1):positions.append(dict(round=i,side=side.upper(),index=j,owner=c['owner_'+side],**t))
  assert (c['spend_a'],c['spend_b'])==(ca,cb);cases.append(c)
  windows.append(dict(round=i,package=a,profile=b,mode='direct'if gap==4 else'adverse',orientation=ori,expected_owners=fa+'|'+fb,count_a=len(u),hp_a=c['hp_a'],count_b=len(v),hp_b=c['hp_b'],spend_a=ca,spend_b=cb,cap=1750,objective='Separate Ravager front and launcher survival vs tank and infantry, same-credit Reapers as peer.',gate='Full HP start, clean world, exact owners and stances, all end indices and HP. Timeout open.',review='Compare spend weighted HP by ID and team. No attribution of kills.'))
for i in (0,8):
 for j in range(i,i+4):assert cases[j]['b']==cases[j+4]['b']
strict(dest/'teams.json',jsonb(dict(version=1,cases=cases)))
for k,v in [('readiness',ready),('purchases',purchases),('acceptance',windows),('formation',positions)]:strict(dest/(k+'.csv'),encode(v))
strict(dest/'field.json',jsonb(dict(raw=files,field=lp.hashfile(origin/'match-index.json'),native=lp.hashfile(native),scope='Observed subset after nth readiness. No per-unit payment, condition, rank, damage, or common engagement implication. CABAL targeting requires 0018.')))
print(len(cases),len(positions),lp.hashfile(dest/'teams.json'))
