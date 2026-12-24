"""Two independent stock overlays. Optional co-load for a single matched run. No cross-variant fights."""
from escort_trial import *
ac='escort-probe-01'
te,bu,recon=armor
w,wm=flak
def settings():
 yield 'fixed',gun,GL,'intended','Unedited anti-infantry and natural acquisition control.'
 yield 'fixed',B,T,'intended','Unedited launcher versus armor. Preserve confirmed primary.'
 yield 'fixed',GL,B,'intended','Unedited rifle versus Flak launcher. Preserve established counter.'
 for n in [te,bu,recon]:
  for b in [GT,NL,dev]:yield 'armor',n,b,'counter','Heavy or Medium tank should turn back a scout. Devourer on bare terrain.'
  yield 'armor',n,GL,'intended','Ordinary infantry control. Stock rifle pressure unaddressed, never a price verdict.'
  yield 'armor',n,(S1 if n!=bu else K),'counter','Anti-vehicle launcher response. No infantry armor deltas.'
  yield 'armor',n,GO,('intended'if n==recon else'counter'),'Orca control. Recon advertises AA. Technical lacks positive automatic air acquisition. Buggy is vulnerable despite retaining an air shot.'
  yield 'armor',n,(T if n!=bu else gun),('counter'if n!=bu else'peer'),'Prioritize the Titan first-hit check or scout versus the unedited 500-credit Medium escort.'
 for n in [w,wm]:
  for b in [GL,TL]:yield 'flak',n,b,'intended','Close and adverse infantry pressure. Report rifle survival, first shot and damage efficiency.'
  yield 'flak',n,GT,'counter','Heavy tank remains a counter.'
  yield 'flak',n,S1,'counter','Cheap launcher response. Investigate any altered rocket margin by target class.'
  yield 'flak',n,GO,'counter','Explicit air vulnerability watch. Do not buff the AA channel.'
  yield 'flak',n,(gun if n==w else 'tkm_quadtruck'),'peer','500 or 900-credit anti-personnel peer, unaltered exact vehicle columns.'
def make(write=False):
 cases=[];orders=[];tags=[];seen=set()
 for family,n,b,role,note in settings():
  pair=frozenset([n,b]);assert pair not in seen;seen.add(pair)
  assert attrs(n)['ai']==attrs(b)['ai']=='AttackAnything'
  assert len({e for e in pair if e in set(armor)|set(flak)})==(0 if family=='fixed'else 1)
  assert lock(n,b) or (n,b)==(te,GO)
  assert lock(b,n)
  x=matchrow(n,b,role,note,'both_ai',family)
  if not x:print('ineligible',n,b);continue
  assert int(x['subject_spend'])==price(n)*int(x['subject_count']) and int(x['opponent_spend'])==price(b)*int(x['opponent_count'])
  assert abs(x['subject_spend']-x['opponent_spend'])*20<=min(x['subject_spend'],x['opponent_spend'])
  cases.append(x)
  orders.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='matched_frozen_stock',rounds='',control_sha256='',control_seed='',subject_spend=x['subject_spend'],opponent_spend=x['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
  tags.append(dict(actor_id=n,opponent=b,role=role,module=family,source=A[n]['__source'],subject_gate=r[n]['prerequisites'],opponent_gate=r[b]['prerequisites'],auto_a='|'.join(lock(n,b)),auto_b='|'.join(lock(b,n)),target=r[b]['armor'],possible_change=family=='armor'and r[b]['armor']in ('Medium','Heavy')or family=='flak'and r[b]['armor']=='Flak',intent=note))
 assert len(cases)==36 and len(seen)==36
 print('questions',Counter(x['module']for x in tags),'interventions',Counter(x['module']for x in tags if x['possible_change']))
 if not write:return
 folder=D/ac;folder.mkdir(exist_ok=True)
 casefile(folder,cases);strict(folder/'stances.csv',encode(orders));strict(folder/'matchup.csv',encode(tags))
 arms=['escort-armor-01','escort-flak-01'];sets=[set(jload(D/l/'receipt.json')['files'])for l in arms];assert not sets[0]&sets[1]
 strict(folder/'order.json',jsonb(dict(arms={l:{f:lp.hashfile(D/l/f)for f in ['resolved.json','receipt.json','deltas.csv','change.patch','masks.csv']}for l in arms},files={f:lp.hashfile(folder/f)for f in ['pairs.csv','stances.csv','ids.txt','matchup.csv']},base='d9bca9e2fa09800d stock only. Exclude all other trials, especially TD rifle and HP overlays.',paired='1 stock and 1 with both modules allowed. Eight distinct YAML paths. Each pair has at most one affected actor, and never changes either counterpart. Keep command seed, setup, order, owner, count and formation. Inspect real stances, cap 1250 and cleanup.',intended='Primary armor test probes Heavy and Medium contrast against three scouts. Flak test targets line infantry only. Preserve launcher, aircraft and opposing armor exposure. Preserve preceding and following comparison families. A gun failing versus unmodified stock rifles may still need the separate rifle treatment. No global or price approval.',risk='New base vs upgrade behavior deliberately not combined. Keep held unless the base upgrade progression is checked. Rank effects follow the normal field weapon. Only the first deterministic prefix can imply direct same-seed equivalence.')) )
if __name__=='__main__':make(True)
