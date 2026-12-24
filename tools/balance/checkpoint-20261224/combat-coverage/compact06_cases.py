from rifle_04 import *
q=D/'rifle-compact-04-06'
rows=[];orders=[];spec=[]
for n,targets in [(x,[GT]+([w]if x!=L else [])+([gun,B,te]if x==TL else [bu] if x==L else []))for x in team]+[(B,[GT]),(w,['td_nod_lighttank'])]:
 note='Heavy single-class pressure and Wolverine Flak. Tank win not required. Preserve launcher, scout, Medium and armor controls.'
 spec.append((n,[b for b in targets if b==B or n==B],[b for b in targets if b!=B and n!=B],[],note))
 for b in targets:
  role='intended'if b==B or n==B else 'counter'
  row=matchrow(n,b,role,note,'both_ai','rifle-escort')
  assert row and lock(n,b)and lock(b,n)and attrs(n)['ai']==attrs(b)['ai']=='AttackAnything',(n,b)
  assert 20*abs(row['subject_spend']-row['opponent_spend'])<=min(row['subject_spend'],row['opponent_spend'])
  rows.append(row)
  orders.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='04',rounds='',control_sha256='',control_seed='',control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor='',subject_spend=row['subject_spend'],opponent_spend=row['opponent_spend']))
assert len(rows)==len({frozenset((t['actor_id'],t['opponent']))for t in orders})==17
q.mkdir(exist_ok=True);guard(spec,q);casefile(q,rows);strict(q/'stances.csv',encode(orders))
