from rifle_04 import *
q=D/'rifle-escort-07';sv='ra1_soviets_rifleinfantry'
rows=[];orders=[]
spec=[(w,[B,'scrin_seeker'],['td_nod_lighttank'],[],'Ground Flak launcher and Light job, Medium counter. No assumed victory over an anti-vehicle Light specialist.'),(sv,[],[w,GT],[],'Closest reversal and Heavy rollback control. Tank may lose.'),(TL,[],[w],[],'Shared TS rifle and Wolverine on same overlay.')]
for n,good,bad,_,note in spec:
 for t in good+bad:
  role='intended'if t in good else'counter'
  row=matchrow(n,t,role,note,'both_ai','rifle-escort')
  assert row and lock(n,t)and lock(t,n)and attrs(n)['ai']==attrs(t)['ai']=='AttackAnything',(n,t)
  assert 20*abs(row['subject_spend']-row['opponent_spend'])<=min(row['subject_spend'],row['opponent_spend'])
  rows.append(row)
  orders.append(dict(actor_id=n,opponent=t,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='04',rounds='',control_sha256='',control_seed='',control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor='',subject_spend=row['subject_spend'],opponent_spend=row['opponent_spend']))
guard(spec,q);casefile(q,rows);strict(q/'stances.csv',encode(orders))
for folder in ('compact04','compact05','compact06'):
 v=D.parent/'foreman'/folder
 for k in ('pairs','rounds'):assert lp.hashfile(v/(k+'.csv'))==jload(v/'proof.json')[k]
 rr=[x for x in readcsv(v/'rounds.csv')if x['opponent']==w]
 print(folder,len(rr),sum(x['outcome']=='lost'for x in rr))
print([(r['actor_id'],r['opponent'],r['subject_spend'],r['opponent_spend'])for r in rows])
