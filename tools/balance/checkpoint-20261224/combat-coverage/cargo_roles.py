"""Generate weight-legal utility trials. Never substitute a proposed load for actual initial passengers."""
from role_pairs import *
from itertools import cycle
def manifest(cargo):return [n.lower()for n in spl(field(A[cargo],'Cargo','InitialUnits'))]
def maxweight(cargo):return int(num(field(A[cargo],'Cargo','MaxWeight')))
def mode(x):return field(A[x],'Passenger','CargoType')
def weight(x):
 if x not in A or 'Passenger'not in traits(x):return None
 w=int(num(field(A[x],'Passenger','Weight')))
 if w>0:return w
 if traits(x)&{'WithInfantryBody','WithDisguisingInfantryBody','WithSplitAttackPaletteInfantryBody'}:return 1
 hp=int(num(field(A[x],'Health','HP')))
 if hp<=0:return None
 return max(2,min(8,2+math.floor(math.log2(hp/32768.0))))
def prereqs(x):return spl(field(A[x],'Buildable','Prerequisites'))
def plus(x):return {v.strip().strip('~').lower()for v in prereqs(x)if not v.strip().strip('~').startswith('!')}
def minus(x):return {v.strip().strip('~').strip('!').lower()for v in prereqs(x)if v.strip().strip('~').startswith('!')}
def stage(x):
 ps=' '.join(plus(x))
 if re.search('promotion|_elite|upgrade|specialforce',ps):return 3
 if re.search('battlelab|palace|techcenter|_lab|_level3|lvl3|_advanced|_starport|_research|ixresearch',ps):return 2
 if re.search('radar|outpost|lvl2|airfield|starport|helipad|refinery|airport|factory|_radar|_level2|communications|service|_lab|_den|_lair',ps):return 1
 return 0
def showload(group):return '|'.join(group)
def calc(n,group):
 kinds=set(spl(field(A[n],'Cargo','Types')))
 available=fits(n);positive,negative=plus(n),minus(n);gates=[];errors=[];weight_sum=0;cost=0;notations=[]
 for g in group:
  if g not in A:errors.append('missing_'+g);continue
  ww=weight(g)
  if not ww:errors.append('no_weight_'+g);continue
  if mode(g)not in kinds:errors.append('type_'+g)
  if g not in eligible:errors.append('ungated_'+g)
  elif not fits(g)&available:errors.append('foreign_'+g)
  else:
   available&=fits(g)
   positive.update(plus(g));negative.update(minus(g))
  if not price(g):errors.append('unknown_price_'+g)
  cost+=price(g);weight_sum+=ww
  notations.append(f'{g}={ww}')
  gates.append(g+'['+','.join(prereqs(g))+']')
 if positive&negative:errors.append('opposed_gates:'+','.join(sorted(positive&negative)))
 for c,count in collections.Counter(group).items():
  if c in A and count>limit(c):errors.append('cap_'+c)
 if not group:errors.append('empty')
 if maxweight(n)<=0:errors.append('zero_capacity')
 if weight_sum<maxweight(n):errors.append('underweight')
 if weight_sum>maxweight(n):errors.append('overweight')
 if len(set(group))<2:errors.append('no_variety')
 return dict(load=showload(group),weight_by_passenger='|'.join(notations),weight=weight_sum,full=bool(group)and weight_sum==maxweight(n)and weight_sum>0,value=cost,problems=many(errors),gates=many(gates),shared_faction=many(sorted(available)))
def testloads(n):
 # Select representative, separately purchased native models from available roles.
 # Order on tech gates, breadth and closeness to stage, never on matching the proposed cost.
 cap=maxweight(n);allowed=set(spl(field(A[n],'Cargo','Types')))
 if cap<1:return []
 own=factions(n)[0]
 candidates=[x for x in bodies if own in fits(x)and kind(x)=='inf' and mode(x)in allowed and weight(x)==1 and price(x)>0 and limit(x)>1 and not ('Cargo'in traits(x))and klass(x)in ('combat','support')and not((plus(x)&minus(n))or(minus(x)&plus(n)))and 'Aircraft'not in traits(x)]
 options=sorted(candidates,key=lambda x:(stage(x)>stage(n),abs(stage(n)-stage(x)),klass(x)!='combat',jobs[x]not in ('rifle','rocket','anti_armor','anti_infantry'),price(x),x))
 chosen=[];p=plus(n);m=minus(n)
 for x in options:
  if plus(x)&m or minus(x)&p:continue
  if len(chosen)>=min(6,max(cap,2)):break
  if chosen and jobs[x]in [jobs[y]for y in chosen] and any(jobs[t]not in [jobs[y]for y in chosen] for t in options if stage(t)<=stage(n)):continue
  p.update(plus(x));m.update(minus(x));chosen.append(x)
 if not chosen:return []
 if cap==1:return [[c]for c in chosen[:2]]
 return [[chosen[i%len(chosen)]for i in range(cap)]]
def compute():
 rows=[];probes=[]
 for n in bodies:
  if 'Cargo'not in traits(n):continue
  g=manifest(n);orig=calc(n,g);other=testloads(n);poly=[]
  for k,group in enumerate([g]+other):
   c=calc(n,group)
   if k>0:poly.append(c)
   probes.append(dict(actor_id=n,factions=many(factions(n)),purchase_price=price(n),load_kind='factory'if k==0 else 'trial_'+str(k),max_weight=maxweight(n),**c,host_gates=many(prereqs(n)),host_tier=stage(n),source=A[n]['__source']))
  valid=not orig['problems']
  physical=bool(g) and orig['full'] and not any(s in orig['problems']for s in ('type_','cap_','no_weight_','missing_'))
  route='loaded' if physical else 'capacity_exception'if not maxweight(n)else 'explicit_load'
  if n=='latinsyndicate_hindtransport':route='carryall'
  if maxweight(n)==1:route='single_slot_modes'
  if not 'Infantry'in spl(field(A[n],'Cargo','Types'))and maxweight(n)>0:route='vehicle_load'
  rows.append(dict(actor_id=n,price=price(n),kind=kind(n),armed=bool(n in fighters),capacity=maxweight(n),initial_units=orig['load'],initial_weight=orig['weight'],full_initial_weight=physical,initial_cost_sum=orig['value'],quoted_minus_initial=price(n)-orig['value']if g else '',named_varied_static=valid,initial_issues=orig['problems'],test_route=route,alternative=poly[0]['load']if poly else '',alternative_full_weight=poly[0]['full']if poly else '',gate_review=orig['gates'],types=field(A[n],'Cargo','Types'),host_gates=many(prereqs(n)),factions=many(factions(n)),effect='fireport' if 'AttackGarrisoned'in traits(n)else 'deliver',accept='Check initial weight, legal entry, loaded loss, unload time, survivors and opposing AA or interception. Compare with a separately loaded tier-matched group.',decision='unresolved',source=A[n]['__source']))
 save(D/'cargo.csv',encode(rows));save(D/'cargo-loads.csv',encode(probes))
 print(len(rows),'hosts',sum(x['full_initial_weight']for x in rows),'full',sum(x['named_varied_static']for x in rows),'named varied',collections.Counter(x['test_route']for x in rows))
 print([(x['actor_id'],x['initial_weight'],x['capacity'],x['initial_issues'][:70])for x in rows if x['initial_units']and not x['full_initial_weight']][:12])
 print('examples',[(x['actor_id'],x['initial_weight'],x['capacity'],x['price'],x['initial_cost_sum'],x['initial_issues'])for x in rows if x['actor_id']in ('army_halftrack','army_transport','ra1_soviets_flaktruck','td_gdi_apc')])
if __name__=='__main__':compute()
