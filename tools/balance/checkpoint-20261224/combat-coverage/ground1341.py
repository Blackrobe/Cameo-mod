from cross_receipts import *
from decisionio import write_event
import hashlib
out=D/'role-1418';out.mkdir(exist_ok=True)
src=f/'routes1312/appearances.csv';data=[];base={x['actor_id']:x for x in readcsv(D/'actors.csv')}
choices={'scrin_annihilator_tripod':('Ground assault against three armor lines.','2500, 260k Heavy, speed 45, 7 cells. Check first-purchase timing versus Reaper on same enemy force.'),
'scrin_reaper_tripod':('Ground assault against three armor lines.','3000 buys 300k Heavy, same speed, one extra cell and wider vehicle radius. Compare equal totals before confirming premium.'),
'scrin_ravager':('Anti-infantry raiding on foot only.','450 retained provisionally. Repeat mobile exposure only if changed. Reconcile loaded harvester and escape evidence, Wolverine inversion and latest field acquisition.')}
for i in range(14,19):
 p=f/f'w3-{i}';pr=jload(p/'proof.json')
 paths=[p/'proof.json',p/'pairs.csv',p/'rounds.csv',src]
 for k in ('pairs','rounds'):assert lp.hashfile(p/(k+'.csv'))==pr[k]
 pairs=readcsv(p/'pairs.csv');rounds=readcsv(p/'rounds.csv')
 assert len(pairs)==36 and len(rounds)==144 and len(set(x['round']for x in rounds))==144
 for n in sorted(set(x['subject']for x in pairs)):
  a=[x for x in pairs if x['subject']==n];b=[x for x in rounds if x['actor_id']==n]
  assert len(a)==6 and len(b)==24
  for x in a:
   q=[v for v in b if v['opponent']==x['target']]
   assert len(q)==4 and {(int(v['gap']),int(v['orientation']))for v in q}=={(4,1),(4,-1),(12,1),(12,-1)}
   assert all(v['subject_stance']==v['opponent_stance']=='AttackAnything'for v in q)
   assert abs(int(x['spend'])-int(x['enemy_spend']))*20<=min(int(x['spend']),int(x['enemy_spend']))
   assert sum(v['outcome']=='won'for v in q)==int(x['won'])
  group=lambda role:[x for x in a if x['role']==role]
  targets=lambda role:'|'.join(x['target']for x in group(role))
  summary='|'.join(x['target']+' W/L/T '+x['won']+'/'+x['lost']+'/'+x['timeout']+' margin '+x['minimum_hp_margin']+'..'+x['max_hp_margin']for x in a)
  unhit=sum(v['first_hit_inflicted']=='-1'for v in b)
  status='scoped role'if n in choices else 'hold'
  risk='No contact in some trials. Verify order and delivery.' if unhit else 'Assess matchup fit, net pressure, counters and price separately.'
  data.append(dict(actor=n,pack=i,decision=status,price=base[n]['cost'],profile=base[n]['effective_player_description'],missing_first_hit=unhit,results=summary,proof=pr['rounds'],risk=choices[n][1]if n in choices else risk))
  if n not in choices:continue
  assert not base[n]['decision_record'] and sum(int(x['won'])for x in group('intended'))==12
  floor=min(float(x['minimum_hp_margin'])for x in group('intended'))
  risk=choices[n][1]
  if 'tripod'in n:
   assert all(int(x['lost'])==4 for x in group('counter'))
   result='Both launcher counters won all eight. Ground peer won by walker 4/4.'
   risk+=' Hold AA exposure, mixed screens, ranks and another field opponent. Different purchase counts across the two walkers.'
  else:result='Humvee won 4/4, Wolverine lost 4/4. Neither proves universal vehicle exposure.'
  field='|'.join(x['uid']+' '+x['opponent']+' '+x['created']+'/'+x['lost']+' combat credit '+x['combat_credit']for x in readcsv(src)if x['id']==n and x['own']=='1')
  pathsrel=['../'+x.relative_to(D.parent).as_posix()for x in paths]
  record=dict(decision='retain',technical_scope=choices[n][0],reason=f'12/12 direct intended, minimum surviving margin {floor}%. '+result,stage='ground_role_only',scope_verification='native_verified',owner_proof='confirmed',proof='|'.join(pathsrel),evidence_hash=hashlib.sha256(jsonb({z:lp.hashfile(x)for z,x in zip(pathsrel,paths)})).hexdigest(),price_basis=choices[n][1],price_status='provisional',blocker=risk,retest=risk,risks=risk,integration='unchanged_base',owner_acceptance='pending',tested_subject=True,case_count=24,primary_cases=12,counter_cases=8,peer_cases=4,comparison_cases=0,tested_intended=targets('intended'),tested_counters=targets('counter'),tested_peers=targets('peer'),validated_revision=pr['rules'],measured=summary,summary_group=f'w3-{i}',field_scope=field or 'No matching-seat evidence in routes1312.')
  write_event(n,1,record)
strict(out/'review.csv',encode(data))
