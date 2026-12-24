from wave3 import *
ns=sorted(n for n,x in r.items()if x['test_route']=='naval')
from pathlib import Path
assert ns[21]=='ra1_allies_destroyer' and ns[41]=='ts_gdi_destroyer'
seen=set()
def packwater(k,spec):
 rows=[];sts=[];ids=[];scope=[]
 for i,good,peer,bad in spec:
  a=ns[i];ids.append(a)
  for role,indices in [('intended',good),('peer',peer),('counter',bad)]:
   for j in indices:
    b=ns[j]
    assert frozenset([a,b])not in seen
    seen.add(frozenset([a,b]))
    note={'intended':'Surface pressure against light AA hulls. Only evaluate the ship matchup.','peer':'Compare surface fire for equal credits. No assumed winner.','counter':'Exposure to dedicated surface fire. Check both survivors. No universal loss required.'}[role]
    c=matchrow(a,b,role,note,'both_ai','peer-family')
    assert c and c['gap_pct']<=5 and lock(a,b) and lock(b,a) and c['subject_hit']and c['opponent_hit'],(a,b,c)
    assert all(z not in ban and attrs(z)['ai']=='AttackAnything' for z in [a,b])
    rows.append(c)
    sts.append(dict(actor_id=a,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='native_order_primary',rounds='',control_sha256='',control_seed='',subject_spend=c['subject_spend'],opponent_spend=c['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
    scope.append(dict(actor_id=a,opponent=b,actor_gate=r[a]['prerequisites'],opponent_gate=r[b]['prerequisites'],actor_job=r[a]['effective_player_description'],opponent_job=r[b]['effective_player_description'],actor_source=r[a]['source'],opponent_source=r[b]['source']))
 print(k,len(rows),max(max(x['subject_count'],x['opponent_count'])for x in rows),max(x['subject_spend']for x in rows))
 return rows,sts,ids,scope
first=packwater(1,[(8,[16,26],[21,33],[41,4]),(21,[16,26],[33,41],[4,38]),(33,[16,26],[41,22],[4,38]),(41,[16,26],[22,6],[4,38]),(22,[16,26],[0,6],[8,38]),(0,[16,26],[6,12],[8,21])])
second=packwater(2,[(6,[16,26],[12,46],[8,38]),(12,[16,26],[46,50],[21,41]),(46,[16,26],[50,22],[49,38]),(50,[16,26],[22,6],[45,38]),(4,[16,26],[38,6],[45,49]),(38,[16,26],[0,12],[45,49])])
for k,(rows,sts,ids,scope) in enumerate([first,second],1):
 path=D/f'naval-{k:02}';path.mkdir(exist_ok=True)
 for fn,data in [('pairs.csv',encode(rows)),('stances.csv',encode(sts)),('ids.txt',('\n'.join(sorted(ids))+'\n').encode()),('matchup.csv',encode(scope))]:
  p=path/fn
  if p.exists():assert p.read_bytes()==data
  else: p.write_bytes(data)
  print(k,fn,lp.hashfile(p)[:10])
