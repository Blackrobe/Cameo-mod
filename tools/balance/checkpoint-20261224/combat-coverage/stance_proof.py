"""Recompute the mixed trace, require actual unit-level stance receipts, then audit battle rows."""
from curated import *
from stance_audit import attrs
from collections import Counter,defaultdict
TEMPLATE='d26796c3b2e89e680626c5b7b1b293d5e300acb1c0155b80c0cc62338476d81a'
DEF='be353067ecbc39957030f3addf109508c2d74715befbcbd13a74294712171d74'
def audit_stances(log,records,modes):
 actual=[x for x in log.splitlines() if x.startswith(('TRACE_STANCE ','TRACE_NATIVE_STANCE ','BATCH_INIT ','BATCH_END '))]
 count=0;it=iter(actual)
 for i,(r,(sa,sb)) in enumerate(zip(records,modes,strict=True),1):
  assert next(it).startswith(f'BATCH_INIT {i},')
  for side,n,c,stance in [('A',r['actor_id'],r['count'],sa),('B',r['opponent'],r['enemy_count'],sb)]:
   if stance=='fixed':assert side=='B'and mix.ab.lua_kind(r['enemy_kind'])=='fixed';continue
   ai=attrs(n)['ai'];assert ai!='absent'
   for j in range(1,c+1):
    assert next(it)==f'TRACE_NATIVE_STANCE {i},{side},{j},{ai}',(i,side,j,n,ai)
    assert next(it)==f'TRACE_STANCE {i},{side},{j},{ai},{stance}',(i,side,j,n,stance)
    count+=1
  assert next(it).startswith(f'BATCH_END {i},')
 assert next(it,None)is None
 return count
def physical(log,rows):
 times=defaultdict(list);dmg=defaultdict(list);positions=defaultdict(list);close=defaultdict(list)
 for l in log.splitlines():
  if l.startswith('TRACE_TIME '):
   i,phase,*v=l.split(' ',1)[1].split(',');times[int(i)].append((phase,*map(int,v)))
  if l.startswith('TRACE_DMG '):
   i,t,s,amt,surv=l.split(' ',1)[1].split(',');assert int(amt)>0;dmg[int(i),s].append(int(t))
  if l.startswith('TRACE_POS '):
   i,phase,t,s,idx,x,y,z,hp,maxhp=l.split(' ',1)[1].split(',');positions[int(i),phase,s].append((int(idx),int(t),int(hp),int(maxhp)))
  if l.startswith('TRACE_CLOSE '):
   i,phase,t,ai,bi,dist,cells,x,y,z,u,v,w,h,k=l.split(' ',1)[1].split(',')
   assert abs(float(cells)-int(dist)/1024)<=0.00051
   close[int(i)].append((phase,int(t),float(cells)))
 out=[]
 for i,row in enumerate(rows,1):
  assert i==row['round']
  phase,t,*v=times[i][-1];assert t==row['ticks']and phase in ('END','TIMEOUT')
  assert v==[row[k]for k in ['first_hurt','enemy_first_hurt','first_loss','enemy_first_loss']]
  for s,pref in [('A',''),('B','enemy_')]:
   ds=dmg[i,s]
   assert row[pref+'first_hurt']==(ds[0]if ds else-1),(i,s,row[pref+'first_hurt'],ds[:3])
   pos=positions[i,phase,s]
   assert len(pos)==len({a[0]for a in pos})==row[pref+'survived']
   assert sum(a[2]for a in pos)==row[pref+'hp']
   assert all(a[1]==t and a[3]==row['unit_'+pref+'hp'] for a in pos)
  out.append(dict(round=i,phase=phase,subject=row['actor_id'],opponent=row['opponent'],ticks=t,subject_hit_ticks=len(dmg[i,'B']),enemy_hit_ticks=len(dmg[i,'A']),last_hurt=dmg[i,'A'][-1]if dmg[i,'A']else-1,last_enemy_hurt=dmg[i,'B'][-1]if dmg[i,'B']else-1,last_damage=max(dmg[i,'A']+dmg[i,'B'],default=-1),last_observed_distance_cells=close[i][-1][2]if close[i]else'',last_distance_tick=close[i][-1][1]if close[i]else'',final_observed_distance_cells=close[i][-1][2]if close[i]and close[i][-1][1]==t else''))
 return out
def trace(name,tag,run,plan,rule,sha,ref=None,corrino=False):
 if not(run/'actor_receipts.json').is_file():print(name,'pending');return
 path=R/'arena_mixed_pursuit.lua'
 assert lp.hashfile(path)==TEMPLATE
 p,checksum=lp.ab.read_plan(plan);assert checksum==sha
 mix.known[plan.name]=checksum
 rec=p['batches'][0]['records'];assert len(p['batches'])==1 and not p['skipped']
 inputs={namekey(x):x for x in readcsv(D/name/'pairs.csv')}
 if corrino:modes=[('AttackAnything','Defend')for r in rec]
 else:
  orders={namekey(x):x for x in readcsv(D/name/'stances.csv')}
  modes=[(orders[namekey(r)]['subject_stance'],orders[namekey(r)]['opponent_stance'])for r in rec]
  assert all((r['subject_stance'],r['opponent_stance'])==m for r,m in zip(rec,modes))
 assert len(rec)==4*len(inputs)
 assert all((r['count'],r['enemy_count'])==(int(inputs[namekey(r)]['subject_count']),int(inputs[namekey(r)]['opponent_count']))for r in rec)
 def render(cases,rooms=1):
  assert rooms==1 and cases==[mix.make_fixture(r)for r in rec]
  full=[c+list(m)for c,m in zip(cases,modes,strict=True)]
  return path.read_text(encoding='utf8').replace('FIXTURES',json.dumps(full).replace('[','{').replace(']','}'))
 setup=jload(run/'setup.json');pro=jload(run.with_suffix('.provenance.json'))
 if name.startswith('wave3-') and 'batch' not in pro:
  assert len(p['batches'])==1 and p['batches'][0]['index']==setup['batch']==0
  assert Path(pro['plan_dir']).resolve()==plan.resolve() and pro['rounds']==len(rec)==144 and pro['rng_orders_added'] is False
  assert setup['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'
  pro={**pro,'batch':p['batches'][0]['index']}
 assert setup['rules_hash']==rule and all(setup[k]==pro[k]for k in ('rules_hash','dll_hash','plan_sha256','seed','batch'))
 if ref:
  base=jload(ref/'setup.json')
  for k in ('fixtures_sha256','seed','rules_hash','plan_sha256','dll_hash','factions'):assert setup[k]==base[k]
  assert all(setup['map_hashes'][f]==base['map_hashes'][f]for f in ['map.bin','map.png','rules.yaml','map.yaml'])
 orig=mix.make_render;old=REVISIONS.get(rule);revision='corrino-01'if corrino else 'base'
 mix.make_render=render;REVISIONS[rule]=revision
 try:rows=test_native(run,plan,revision)
 finally:
  mix.make_render=orig
  if old is None:REVISIONS.pop(rule)
  else:REVISIONS[rule]=old
 log=(Path(jload(run/'receipt.json')['support'])/'Logs/lua.log').read_text(encoding='utf-8-sig')
 count=audit_stances(log,rec,modes)
 traces=physical(log,rows)
 for q,m in zip(rows,modes):
  q.update(subject_stance=m[0],opponent_stance=m[1],stance_proof='per_unit_native_and_effective_getters')
 if not(G/tag/'index.json').is_file():seal(tag,rows)
 assert lp.hashfile(G/tag/'rounds.csv')==rawsha(encode_all(rows))
 strict(G/tag/'contact.csv',encode_all(traces))
 summary=dict(actor_stances=count,rounds=len(rows),profile_counts=dict(Counter('-'.join(m)for m in modes)),plan=sha,lua_template=TEMPLATE,per_unit='Full sequence of native and applied stances from the real map. Final live-unit health sums match the raw results.',index=lp.hashfile(G/tag/'index.json'),trace=lp.hashfile(G/tag/'contact.csv'),source=lp.hashfile(run/'actor_receipts.json'),reference=lp.hashfile(ref/'actor_receipts.json')if ref else '',provenance=lp.hashfile(run.with_suffix('.provenance.json')))
 strict(G/tag/'controls.json',jsonb(summary));print(name,count,summary['profile_counts'])
def defaults():
 trace('default-01','default-01-orders',R/'default-01-candidate-seed-880301',R/'default-01-mixed-plan-v2','d9bca9e2fa09800d',DEF,R/'default-01-baseline-seed-880301')
def corrino():
 trace('corrino-01','corrino-01-orders',R/'corrino-01-candidate-pursuit-seed-880201',R/'corrino-01-mixed-plan','37089fc4e67837f9',checks['corrino-01'],R/'corrino-01-candidate-seed-880201',True)
if __name__=='__main__':defaults();corrino()
