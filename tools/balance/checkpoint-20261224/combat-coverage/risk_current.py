"""Join native seat evidence to all direct upgrades including aliases and non-weapon effects. No shot attribution."""
from actor_subset import *
from order_outcomes import supersede
from stance_audit import attrs
import collections,json
ACT=(U,K,Y,PB,B,C)
precedents={U:4,K:4,Y:4,PB:2,B:8,C:4}
def frozen(n):return jload(D/'decisions'/f'{n}-{precedents[n]:03}.json')
def csvin(n):return readcsv(FO/(n+'.csv'))
origin=D.parent/'foreman/field1042'
def verify_catalog():
 m=jload(origin/'match-index.json');pr=jload(FO/'proof.json')
 assert lp.hashfile(origin/'match-index.json')==pr['index']
 assert all(lp.hashfile(origin/k)==v for k,v in m['files'].items())
 assert all(lp.hashfile(D.parent/k)==v for k,v in pr['raw'].items())
def timing():
 verify_catalog()
 tt=selected();ev=readcsv(origin/'events.csv')
 mods=csvin('upgrade-windows');snap=csvin('opponent-snapshots');chron=csvin('chronology')
 out=[];effects=[];pool=[]
 for n in ACT:
  row=tt[n];owner=next(iter(fits(n)))
  assert attrs(n)['ai']=='AttackAnything'and attrs(n)['human']=='Defend'
  links=collections.defaultdict(list)
  for k,v in row.items():
   if k.startswith('GrantConditionOnPrerequisite'):
    for pre in spl(v['Prerequisites']):
     if pre.startswith('!'):continue
     links[pre].append([k,v['Condition'],v['Prerequisites']])
  keys={v['prerequisite']for v in mods if v['actor_id']==n}
  for pre,grants in sorted(links.items()):
   if pre not in keys and not pre.startswith(owner+'_'):continue
   for key,c,req in grants:
    for k,v in row.items():
     if not isinstance(v,dict):continue
     for attr in ('RequiresCondition','PauseOnCondition'):
      expr=v.get(attr,'')
      if c not in re.findall(r'[\w-]+',expr):continue
      effects.append(dict(actor_id=n,prerequisite=pre,observed_ready=pre in keys,grant=key,grants=c,requires=req,consumer=k,condition_key=attr,expression=expr,weapon=v.get('Weapon',''),value=v.get('Modifier',''),consumer_data=json.dumps(v,sort_keys=True,separators=(',',':')),coverage='direct prerequisite to local trait, full condition test required at runtime'))
  for v in chron:
   if v['actor_id']!=n:continue
   uid=v['uid'];seat=v['seat']
   win={x['actor']:int(x['first_ready'])for x in ev if x['uid']==uid and x['seat']==seat and x['first_ready']and x['actor']in links}
   assert win=={x['prerequisite']:int(x['queue_ready'])for x in mods if x['actor_id']==n and x['uid']==uid and x['owner']==v['owner']}
   for p in win:assert any(x['actor_id']==n and x['prerequisite']==p for x in effects)
   timeline=sorted(win,key=win.get)
   for e in ev:
    if e['uid']!=uid or e['seat']!=seat or e['actor']not in links:continue
    pool.append(dict(actor_id=n,uid=uid,seat=seat,modifier=e['actor'],queued=e['first_queued'],ready=e['first_ready'],status='direct ready, activation unobserved' if e['first_ready']else'queue only, excluded'))
   points=[int(x['tick'])for x in snap if x['actor_id']==n and x['uid']==uid and x['seat']==seat and int(x['seen'])>int(x['starting'])]
   assert len(points)==int(v['above_start_pre_choice_snapshots'])+int(v['above_start_post_choice_snapshots'])
   ready=v['ready'];queued=v['queued']
   valid=bool(queued and ready and int(queued)<=int(ready)and int(v['created']))
   eligible=bool(points and valid)
   assert eligible==(v['ordered_more_than_starters']=='True')
   assert min(points,default='')==(int(v['above_start']) if v['above_start']else '')
   first=min(win.values(),default=10**12)
   early=[p for p in points if p<first]
   phases=collections.Counter('|'.join(x for x in timeline if win[x]<=p)or 'no_direct_ready'for p in points)
   out.append(dict(actor_id=n,uid=uid,seat=seat,opponent=v['opponent'],map=v['map'],home=v['home'],actual_seed=v['actual_seed'],evidence=v['build'],starting=v['map_starters'],gate=v['direct_gate_observed'],queued=v['queued'],ready=v['ready'],ready_count=v['ready_count'],first_above=v['above_start'],seen_before=min(early,default=''),seen_last_before=max(early,default=''),eligible=eligible,ordered_valid=valid,observations=len(points),observation_ticks=len(set(points)),pre_modifier=len(early),at_or_after_modifier=len(points)-len(early),pre_weapon=v['above_start_pre_choice_snapshots'],ready_modifiers='|'.join(p+'@'+str(win[p])for p in timeline),windows=json.dumps(phases,sort_keys=True),created=v['created'],lost=v['lost'],combat_credit=v['combat_kill_credit'],insured_pct=v['insurance_pct'],global_final=v['global_final']))
 for name,rows in [('effect-traits',effects),('effect-timing',out),('effect-orders',pool)]:strict(FO/(name+'.csv'),encode(rows))
 for n in ACT:
  rows=[v for v in out if v['actor_id']==n and v['eligible']]
  print(n,len(rows),{k:sum(int(x[k])for x in rows)for k in ['pre_modifier','observations','created','lost','combat_credit']},len(set(v['opponent']for v in rows)),len({v['map']for v in rows}))
 return out

def run(stamp):
 global FO,origin
 assert stamp.isdecimal()
 FO=D/('field-'+stamp);origin=D.parent/('foreman/field'+stamp)
 return timing()
if __name__=='__main__':
 import sys
 run(sys.argv[1])
