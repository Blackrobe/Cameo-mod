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
    note={'intended':'Exposed surface hull. Preserve cloak and observation limits. No ship damage expected while undetected.','peer':'Common exposed heavy ship. Compare torpedo pressure across same targets. Preserve cloak.','counter':'Depth charge detector. Compare gap 4 vs 12. Verify underwater acquisition, do not treat sight alone as damage.'}[role]
    c=matchrow(a,b,role,note,'both_ai','peer-family')
    assert c and c['gap_pct']<=5 and lock(a,b) and c['subject_hit'] and (role=='intended' or (lock(b,a) and c['opponent_hit'])),(a,b,c)
    assert all(z not in ban and attrs(z)['ai']=='AttackAnything' for z in [a,b])
    rows.append(c)
    sts.append(dict(actor_id=a,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='native_order_primary',rounds='',control_sha256='',control_seed='',subject_spend=c['subject_spend'],opponent_spend=c['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
    scope.append(dict(actor_id=a,opponent=b,actor_gate=r[a]['prerequisites'],opponent_gate=r[b]['prerequisites'],actor_job=r[a]['effective_player_description'],opponent_job=r[b]['effective_player_description'],actor_source=r[a]['source'],opponent_source=r[b]['source']))
 print(k,len(rows),max(max(x['subject_count'],x['opponent_count'])for x in rows),max(x['subject_spend']for x in rows))
 return rows,sts,ids,scope
third=packwater(3,[(i,[26 if i!=32 else 16],[40],[21,33])for i in [2,19,24,32,36,43,44,47,48]])
for x in third[0]:
 i,j=x['actor_id'],x['opponent']
 assert A[i]['Cloak@underwater']['DetectionTypes']=='Underwater'
 if x['role']=='counter':
  assert A[j]['DetectCloaked']['Range']=='5000' and 'depthcharge' in x['opponent_hit'].lower()
 else:assert not A[j].get('DetectCloaked')
for k,(rows,sts,ids,scope) in enumerate([third],3):
 path=D/f'naval-{k:02}';path.mkdir(exist_ok=True)
 for fn,data in [('pairs.csv',encode(rows)),('stances.csv',encode(sts)),('ids.txt',('\n'.join(sorted(ids))+'\n').encode()),('matchup.csv',encode(scope))]:
  p=path/fn
  if p.exists():assert p.read_bytes()==data
  else: p.write_bytes(data)
  print(k,fn,lp.hashfile(p)[:10])
