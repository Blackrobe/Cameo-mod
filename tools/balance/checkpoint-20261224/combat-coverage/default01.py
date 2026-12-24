"""Prepare a launch-neutral mixed pack with explicit stance treatments and unchanged witnesses."""
from decisionio import *
from ledger import encode
from mobile_changes import casefile
from stance_audit import attrs,r,tags
from price_first import B,C,T,L,O,GT
name='default-01';out=D/name
five=[B,C,'asianalliance_tankkiller','ra1_soviets_dragunovantimaterialsniper','tkm_rocketeer']
pursuit=['asianalliance_japanesesamurai','japan_samurai','protoss_legionnaire','protoss_zealot','terran_firebat','terran_harakan','tkm_thermonaut','zerg_talon','zerg_zergling']
def make():
 out.mkdir(exist_ok=True)
 src=[readcsv(p)for p in [D/'calibration-01/pairs.csv',D/'calibration-02/pairs.csv',D/'wave2-primary.csv']]
 ix={};rows=[];targets=[];haz={x['actor_id']for f in ['product-terrain-paths','product-tint-paths']for x in readcsv(D/'hazards'/(f+'.csv'))}
 for t in tags+['calibration-02-base']:
  for q in read_bundle(t):
   if q['role']!='control'and q['revision']=='base':ix[q['actor_id'],q['opponent']]=(q,t)
 def add(n,b,mode):
  picks=[z for f in src for z in f if z['actor_id']==n and z['opponent']==b]
  if (n,b)==(B,GT):
   from role_pairs import matchrow
   picks=[{j:str(v)for j,v in matchrow(n,b,'intended','control','control','control').items()}]
  assert len(picks)==1,(n,b)
  row=dict(picks[0]);q,t=ix[n,b];assert q['role']==row['role']
  assert (row['subject_count'],row['opponent_count'])==(q['count'],q['enemy_count'])
  assert (row['subject_spend'],row['opponent_spend'])==(q['spend'],q['enemy_spend'])
  assert not haz&{n,b}
  aa=attrs(n);ab=attrs(b);assert aa['ai']=='AttackAnything'
  if mode=='both_ai':assert ab['ai']=='AttackAnything'
  if mode=='pursuit_only':assert aa['human']=='AttackAnything'and ab['human']=='Defend'
  if mode=='unchanged':assert aa['human']==ab['human']=='Defend'
  subject='Defend'if mode=='unchanged'else'AttackAnything'
  opp='AttackAnything'if mode=='both_ai'else 'fixed'if mode=='siege_only'else'Defend'
  row.update(case=mode,category='stance-control',prediction={'both_ai':'Both AI initial stances. Confirm prior role, survivors and tempo under new orders.','pursuit_only':'Only left regains normal pursuit. Check contact, remaining HP and chase.','siege_only':'Only left may acquire Structure. Right stays fixed, check damage and objective clearing.','unchanged':'Both remain Defend. Unmixed order and pricing witness versus same two Battle Tanks.'}[mode])
  rows.append(row)
  targets.append(dict(actor_id=n,opponent=b,role=row['role'],case=mode,subject_stance=subject,opponent_stance=opp,baseline=t,rounds=q['rounds'],control_sha256=q['raw_sha256'],control_seed=q['seed'],subject_spend=q['spend'],opponent_spend=q['enemy_spend'],control_wins=q['wins'],control_timeouts=q['timeouts'],control_own_hp_floor=q['own_min_win_pct'],control_enemy_hp_floor=q['enemy_min_win_pct']))
 for n in five:
  for b in [T,L,O]:add(n,b,'both_ai')
 add('terran_marauder','ts_gdi_powerplant','siege_only')
 for n in pursuit:
  for row in src[-1]:
   if row['actor_id']==n:add(n,row['opponent'],'pursuit_only')
 for n in [B,C]:add(n,GT,'unchanged')
 assert len(rows)==36 and len({frozenset([x['actor_id'],x['opponent']])for x in rows})==36
 casefile(out,rows)
 strict(out/'stances.csv',encode(targets))
 strict(out/'scope.json',jsonb(dict(files={k:lp.hashfile(out/k)for k in ['pairs.csv','stances.csv','ids.txt']},cases=dict(collections.Counter(x['case']for x in rows)),baseline='d9bca9e2fa09800d',rule_changes=False,control='Same plan and seed both arms ideal. Earlier Defend rounds are independent references with other seed/order. All receipts require owner, HP, no carryover and stance proof.')))
if __name__=='__main__':make()
