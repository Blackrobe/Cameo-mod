from wave3 import *
q=D/'scout-09';q.mkdir(exist_ok=True)
rows=[];orders=[]
for i,(a,b) in enumerate([('td_gdi_humvee','ts_gdi_lightinfantry'),('td_gdi_humvee','ra1_soviets_rifleinfantry'),('td_nod_buggy','ts_nod_lightinfantry'),('td_nod_buggy','asianalliance_militia'),('ra1_allies_ranger','ts_gdi_lightinfantry'),('ra1_allies_ranger','tkm_rifleman'),('ra1_allies_reconranger','ts_nod_lightinfantry'),('ra1_allies_reconranger','asianalliance_militia'),('td_gdi_humvee','ra1_allies_rifleinfantry'),('td_nod_buggy','ra1_allies_rifleinfantry'),('td_nod_buggy','td_gdi_minigunner'),('td_gdi_humvee','td_nod_minigunner')]):
 assert lock(a,b)and lock(b,a)and a not in ban and b not in ban
 assert attrs(a)['ai']==attrs(b)['ai']=='AttackAnything'
 t=matchrow(a,b,'intended','Scout vs line. Last two unchanged TD rifle negative controls. Compare matched stock and 07.','both_ai','peer-family')
 assert t and t['gap_pct']<=5 and t['subject_hit']and t['opponent_hit'],(a,b)
 rows.append(t)
 orders.append(dict(actor_id=a,opponent=b,role='intended',case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='native_order_primary',rounds='',control_sha256='',control_seed='',subject_spend=t['subject_spend'],opponent_spend=t['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
strict(q/'pairs.csv',encode(rows));strict(q/'stances.csv',encode(orders));strict(q/'ids.txt',('\n'.join(sorted({x['actor_id']for x in rows}))+'\n').encode())
print(lp.hashfile(q/'pairs.csv'),max(x['subject_spend']for x in rows))
