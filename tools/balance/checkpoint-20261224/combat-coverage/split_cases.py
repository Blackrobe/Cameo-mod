from escort_pairs import *
from armor_split import parts,config
folder=D/parts[-1];md=config(parts[-1])
def settings2():
 yield 'unchanged',K,'ixian_heavykodatank','peer','Exact 3200/3300 diagnostic in front. Match 880912 baseline setup if practical. No reopened price closure.'
 yield 'unchanged',B,T,'intended','Negative control. Preserve the launcher role.'
 yield 'unchanged',L,'ra1_allies_ranger','peer','Preserve the original rifle to scout benchmark. Neither actor modified.'
 yield 'unchanged',gun,L,'intended','Unaltered escort versus independent line.'
 for n in (te,bu):
  for b in (GL,GN):
   yield 'rifle-only',n,b,'intended','Both actors carry an overlay. Only the rifle has modified damage against the opposing armor. The scout still fires the original infantry profile.'
  for b in (L,TL if n==te else 'ra1_allies_rifleinfantry'):
   yield 'unchanged',n,b,'intended','Is the escort limited to altered TD opponents? Both damage profiles stock for this pairing. A failure is evidence of remaining job risk.'
  for b in (GT,NL,dev):
   yield 'scout-only',n,b,'counter','Heavy, Medium or dry Devourer. Protect a genuine armored response without vehicle immunity. Report first damage and remaining HP.'
  yield 'unchanged',n,(S1 if n==te else K),'counter','Independent launcher vs scout. Check infantry branch under both stock and split.'
  yield 'unchanged',n,GO,'counter','Technical has no automatic air lock. Buggy retains its air shot. No separate AA adjustment.'
  yield 'scout-only',n,(T if n==te else gun),'peer','Measure Heavy Titan or Medium Gun Walker, holding the opposing weapon and its price fixed.'
 for n,b,veh in ((GL,NB,'ra1_allies_mediumtank'),(GN,GH,GT)):
  for enemy in (gun,b,veh,w):
   yield 'rifle-only',n,enemy,'counter','Check hostile Medium, Scout, Heavy and Light return fire. Both Wolverines stay unmodified. Log incomplete finishes as such.'
  for enemy in ([cb,B]if n==GL else [G1,U]):
   yield 'unchanged',n,enemy,'intended','Heavy, Flak and unarmored specialist infantry must receive the original shot. Preserve specialists versus armor separately.'
def run(write):
 cases=[];orders=[];tags=[];seen=set()
 for family,n,b,role,note in settings2():
  pair=frozenset([n,b]);assert pair not in seen;seen.add(pair)
  assert attrs(n)['ai']==attrs(b)['ai']=='AttackAnything',(n,b)
  assert lock(n,b) or (n,b)==(te,GO)
  assert lock(b,n),(n,b)
  x=matchrow(n,b,role,note,'both_ai',family)
  if not x:print('ineligible',n,b);continue
  assert x['subject_spend']==price(n)*x['subject_count']and x['opponent_spend']==price(b)*x['opponent_count']
  assert 20*abs(x['subject_spend']-x['opponent_spend'])<=min(x['subject_spend'],x['opponent_spend'])
  if n==K:assert (x['subject_count'],x['opponent_count'])==(16,3)
  actor=[]
  for source,other in [(n,b),(b,n)]:
   if source not in md:continue
   types=set().union(*(tag(v.get('TargetTypes',''))for k,v in A[other].items() if k.startswith('Targetable') and 'Vehicle'in tag(v.get('TargetTypes',''))))
   if 'Vehicle'in types and not types&{'Air','Structure','Infantry','Water'} and r[other]['armor']in md[source][1]:actor.append(source)
  assert len(actor)<=1 and family==('unchanged'if not actor else'rifle-only'if actor[0]in (GL,GN)else'scout-only'),(n,b,actor,family)
  cases.append(x)
  orders.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='matched_frozen_stock',rounds='',control_sha256='',control_seed='',control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor='',subject_spend=x['subject_spend'],opponent_spend=x['opponent_spend']))
  tags.append(dict(actor_id=n,opponent=b,role=role,group_id=family,changed_base_profile=''.join(actor),altered_ids='|'.join(sorted(set(md)&pair)),gate_a=r[n]['prerequisites'],gate_b=r[b]['prerequisites'],tags_a='|'.join(lock(n,b)),tags_b='|'.join(lock(b,n)),armor_a=r[n]['armor'],armor_b=r[b]['armor'],intent=note))
 print('questions',len(cases),Counter(x['group_id']for x in tags))
 assert len(cases)==len(seen)==36
 if not write:return
 casefile(folder,cases);strict(folder/'stances.csv',encode(orders));strict(folder/'matchup.csv',encode(tags))
 strict(folder/'order.json',jsonb(dict(arm='joint-02',files={x:lp.hashfile(folder/x)for x in ['pairs.csv','stances.csv','ids.txt','matchup.csv','receipt.json','resolved.json','masks.csv','change.patch']},arms={l:{p:lp.hashfile(D/l/p)for p in ['receipt.json','resolved.json','change.patch']}for l in parts[:2]},baseline='Frozen d9bca9e2fa09800d stock only. Compare identical placement, order, faction, seed and budget with all 8 after files from joint-02, no Recon / Wolverine, no TD02 or other edits. No research or granted upgrades.',trial='One 144-round pack per side with same seed. Native bot AttackAnything on both, 4/12 cells each direction, 1250 tick cap. Record all owners, pre-order HP, post-clean actors, first hit, first loss and survivor HP. Treat RNG drift after first change separately.',acceptance='12 rifle-only, 8 scout-only and 16 unaffected damage questions. At most one changed base damage profile fires at an applicable opponent per pair. Active weapon copy on both sides of four questions. Check actual target tags and modifiers if result unexpected. Role and counters by actor, never promote from pooled flips.',limitations='Stock Technical automatic air exclusion is expected. Generic hostile hit still carries percentage damage. No shield, water, building, upgrade, passenger, veteran, human or economy clearance. Unchanged script does not guarantee identical outcomes after RNG drift. No field price approval.')))
 print(lp.hashfile(folder/'order.json'))
if __name__=='__main__':run('write'in sys.argv)
