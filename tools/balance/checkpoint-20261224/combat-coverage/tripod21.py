from buffer14 import *
import inspect
ids=['scrin_annihilator_tripod','scrin_reaper_tripod']
foes=['td_gdi_predatortank','cabal_spidercnc4','ts_gdi_zonetrooper','ra1_allies_tankdestroyer']
root=D/'tripod-price-01'
note='Equal total 15000 per Scrin arm, common opposing counts and spend. Group-density stress only. Zone Trooper and Tank Destroyer diagnostic, no guaranteed winner.'
sp=[row(n,foes[:2],foes[2:3],foes[3:],note)for n in ids]
q=pack(21,sp,'price-peer',False)
assert len(q)==8
old={frozenset([x['who'],x['against']])for x in readcsv(F/'crosswalk1340/questions.csv')}
for i in range(1,21):old.update(frozenset([x['actor_id'],x['opponent']])for x in readcsv(D/f'wave3-{i:02}/pairs.csv'))
assert all(frozenset([n,b])not in old for n in ids for b in foes)
root.mkdir(exist_ok=True)
guard(sp,root)
orders=[]
for x in q:
 n=x['actor_id'];b=x['opponent'];cnt=round(15000/price(b));spent=cnt*price(b)
 assert 20*abs(spent-15000)<=min(spent,15000)and cnt<=min(limit(b),16)and 15000//price(n)<=limit(n)
 assert lock(n,b)and lock(b,n)
 x.update(subject_count=15000//price(n),subject_spend=15000,opponent_count=cnt,opponent_spend=spent,gap_pct=round(100*abs(spent-15000)/min(spent,15000),2))
 orders.append(dict(actor_id=n,opponent=b,role=x['role'],case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='stock',rounds='',control_sha256='',control_seed='',control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor='',subject_spend=15000,opponent_spend=spent))
casefile(root,q);strict(root/'stances.csv',encode(orders))
native=jload(F/'rules-reader/stock.json');current=jload(F/'rules-reader/integration-04.json')
for n in ids+foes:
 assert native['rules'][n]==current['rules'][n]
 for tag,gun,death,req in resolve_fields(n):
  assert native['weapons'][gun]==current['weapons'][gun]
strict(root/'scope.json',jsonb(dict(files={k:lp.hashfile(root/k)for k in ('pairs.csv','stances.csv','ids.txt','safety.csv')},role=note,baseline='d9bca9e2fa09800d',open='Actual early cash and queues, air, mixed and other maps, no common-random-number assumption. No activation of promotions beyond spawning selected actors.')) )
