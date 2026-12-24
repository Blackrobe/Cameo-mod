"""Check current driver formats in addition to the original four-start games, without editing archives."""
from stance_proof import *
import grouped as grouped
from collections import Counter
import copy
def evaluate(input_name,tag,run,plan,sha,rule,revision,seed,hps=None,gaps=(4,12),template=None):
 folder=D/input_name;hps=hps or {}
 st=jload(run/'setup.json');pr=jload(run.with_suffix('.provenance.json'));pt,checksum=lp.ab.read_plan(plan)
 assert checksum==sha==st['plan_sha256']==pr['plan_sha256']and not pt['skipped']and len(pt['batches'])==1
 batch=pt['batches'][0];recs=batch['records']
 assert pr['rules_hash']==st['rules_hash']==rule and st['seed']==pr['seed']==seed
 assert st['dll_hash']==pr['dll_hash']==grouped.DLL and int(st['batch'])==batch['index']==0 and st['rooms']==1
 if 'plan_dir'in pr:assert Path(pr['plan_dir']).resolve()==plan.resolve()
 if 'rounds'in pr:assert pr['rounds']==len(recs)
 if 'rng_orders_added'in pr:assert pr['rng_orders_added']is False
 sources=readcsv(folder/'pairs.csv');stances=readcsv(folder/'stances.csv')
 eq={namekey(x):x for x in sources};modes={namekey(x):x for x in stances}
 assert set(eq)==set(modes)and len(eq)==len(sources)==len(stances)
 assert Counter((namekey(x),x['gap'],x['orientation'])for x in recs)==Counter((k,g,t)for k in eq for g in gaps for t in [-1,1])
 orders=[]
 for x in recs:
  owner=eq[namekey(x)];pair=modes[namekey(x)]
  assert x['actor_id']in A and x['opponent']in A and x['case']==owner['case']==pair['case']
  assert (x['count'],x['enemy_count'])==(int(owner['subject_count']),int(owner['opponent_count']))
  assert (x['cost']*x['count'],x['enemy_cost']*x['enemy_count'])==(int(owner['subject_spend']),int(owner['opponent_spend']))
  for side in ['subject','opponent']:assert pair[side+'_stance']==x[side+'_stance']
  orders.append((pair['subject_stance'],pair['opponent_stance']))
 path=template or R/'arena_mixed_pursuit.lua'
 if not template:assert lp.hashfile(path)==TEMPLATE
 def render(cases,rooms=1):
  assert rooms==1 and cases==[mix.make_fixture(x)for x in recs]
  return path.read_text(encoding='utf-8').replace('FIXTURES',json.dumps([c+list(m)for c,m in zip(cases,orders,strict=True)]).replace('[','{').replace(']','}'))
 def delta(n,rev):
  hp,armor,value=base(n,'base')
  if n in hps:assert hp==hps[n][0];hp=hps[n][1]
  return hp,armor,value
 orig=mix.make_render;base=grouped.actor_delta;old=REVISIONS.get(rule);mix.known[plan.name]=sha
 try:
  mix.make_render=render;REVISIONS[rule]=revision;grouped.actor_delta=delta
  if gaps==(4,12):rows=test_native(run,plan,revision)
  else:
   assert gaps==(4,)
   rows=mix.native_mixed(run,plan)
   for x in rows:
    n=x['actor_id'];b=x['opponent']
    h,armor,cost=delta(n,revision);e,ar2,p=delta(b,revision)
    assert x['dll_hash']==grouped.DLL and x['rules_hash']==rule
    assert x['unit_hp']==h and x['unit_enemy_hp']==e and x['cost']==cost and x['enemy_cost']==p
    assert 1<=x['count']<=min(16,limit(n))and 1<=x['enemy_count']<=min(16,limit(b))
    a=x['count']*cost;o=x['enemy_count']*p
    assert abs(a-o)*20<=min(a,o)and x['owner']in fits(n)and x['opponent_owner']in fits(b)
    assert 0<=x['hp']<=x['survived']*h and 0<=x['enemy_hp']<=x['enemy_survived']*e
    if x['opponent_stance']=='HoldFire':assert x['hp']==h*x['count']and x['first_hurt']==-1
    x.update(revision=revision,subject_armor=armor,opponent_armor=ar2,credits=a,enemy_credits=o,creation_check='owned_full_health',setup_sha256=lp.hashfile(run/'setup.json'),plan_sha256=st['plan_sha256'],receipt_sha256=lp.hashfile(run/'receipt.json'),source=source(x))
 finally:
  mix.make_render=orig;grouped.actor_delta=base
  if old is None:REVISIONS.pop(rule,None)
  else:REVISIONS[rule]=old
 log=(Path(jload(run/'receipt.json')['support'])/'Logs/lua.log').read_text(encoding='utf-8-sig')
 count=audit_stances(log,recs,orders);assert count==sum(x['count']+x['enemy_count']for x in recs)
 traces=physical(log,rows)
 for row,mode in zip(rows,orders,strict=True):row.update(subject_stance=mode[0],opponent_stance=mode[1],stance_proof='per_unit_native_and_effective_getters')
 if gaps==(4,12):
  if not(G/tag/'index.json').exists():seal(tag,rows)
  assert lp.hashfile(G/tag/'rounds.csv')==rawsha(encode_all(rows))
 else:
  (G/tag).mkdir(exist_ok=True);strict(G/tag/'rounds.csv',encode_all(rows));strict(G/tag/'index.json',jsonb(dict(sha=lp.hashfile(G/tag/'rounds.csv'),note='4 cell active and passive delivery diagnostic. No actor or peer credit.')))
 strict(G/tag/'contact.csv',encode_all(traces))
 summary=dict(actor_stances=count,rounds=len(rows),profile_counts=dict(Counter('-'.join(m)for m in orders)),plan=sha,lua_template=lp.hashfile(path),index=lp.hashfile(G/tag/'index.json'),trace=lp.hashfile(G/tag/'contact.csv'),source=lp.hashfile(run/'actor_receipts.json'),provenance=lp.hashfile(run.with_suffix('.provenance.json')),inputs={k:lp.hashfile(folder/k)for k in ['pairs.csv','stances.csv']},expected_hp=hps,gaps=gaps)
 strict(G/tag/'controls.json',jsonb(summary));print(tag,count,summary['profile_counts'])
 return rows
def dune():
 label='dune-01-stock';p=D/label;control=jload(R/(label+'-preflight.json'));variant=jload(R/'dune-01-candidate-plan-preflight.json')
 for key in ['pairs','stances']:assert control[key+'_sha256']==lp.hashfile(p/(key+'.csv'))
 assert variant['changed_hp_sha256']==lp.hashfile(p/'changed-hp.csv')
 a=evaluate(label,label+'-orders',R/(label+'-seed-880701'),R/(label+'-mixed-plan'),'9cece012a2214eb168c8584329987209b67131e000dd38f72b400cc1ea262029','d9bca9e2fa09800d','base',880701)
 if not(R/'dune-01-candidate-seed-880701/actor_receipts.json').is_file():return
 hps={x['actor_id']:(int(x['before_hp']),int(x['after_hp']))for x in readcsv(p/'changed-hp.csv')}
 assert Counter(v for v in hps.values()if v[0]!=v[1])=={(40000,20000):3,(12000,18000):2}
 assert variant['candidate_plan_sha256']=='c178576de9ff881be21bfe4d9dfdd24654656cbdcf3617df16e1692d76961838'
 b=evaluate(label,'dune-01-candidate-orders',R/'dune-01-candidate-seed-880701',R/'dune-01-candidate-mixed-plan',variant['candidate_plan_sha256'],'5a52e590b211eeac','dune-01',880701,hps)
 assert all(grouped.key(x)==grouped.key(y)and x['round']==y['round']for x,y in zip(a,b,strict=True))
 return a,b
if __name__=='__main__':dune()
