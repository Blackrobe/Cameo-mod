"""Review a frozen role trial only after serialized setup, receipts, exact rule fingerprints and controls verify."""
from mixed_review import *
checks={'calibration-01':'c7e1ea6fc895315aa82a9859efff1503c5fb1e74e476f50f4f4b9b5970a6c812',
'calibration-02':'08da5897ed5f1ee1aede1f58ba3ec661bd9d172bd503614b119a2b8d68a2a823',
'corrino-01':'dbfe6aa732918a6a3aa6a8408a53b385905c2aac2b11c2d3aa035e2561137681',
'td-scout-01':'78c2a1c64c000ddbdec23a023eff3c8fcd5f06f3a075d5005a1452fee1c7b0a8'}
def audit(name):
 plan=R/(name+'-mixed-plan');p,checksum=lp.ab.read_plan(plan)
 assert checksum==checks[name]
 mix.known[plan.name]=checksum
 assert p['source_sha256']==lp.ab.read_plan(R/(name+'-source-plan'))[1]and len(p['batches'])==1 and not p['skipped']
 expected={namekey(r):r for r in readcsv(D/name/'pairs.csv')}
 actual=p['batches'][0]['records'];m=by(actual,namekey)
 assert len(actual)==len(m)*4==len(expected)*4 and set(expected)==set(m)
 assert len(set(frozenset([x[0],x[1]])for x in m))==len(m)
 hazards={r['actor_id']for path in ['product-tint-paths','product-terrain-paths']for r in readcsv(D/'hazards'/(path+'.csv'))}
 for key,g in m.items():
  n,b,role=key
  assert not ({n,b}&hazards)
  assert sorted((x['gap'],x['orientation'])for x in g)==[(4,-1),(4,1),(12,-1),(12,1)]
  row=expected[key]
  for x in g:
   assert (x['count'],x['enemy_count'])==(int(row['subject_count']),int(row['opponent_count']))
   assert x['owner_factions'][0]in fits(n)and x['owner_factions'][1]in fits(b)
   assert (x['hp'],x['enemy_hp'])==(actor_delta(n,'base')[0],actor_delta(b,'base')[0])
   assert x['cost']==price(n)and x['enemy_cost']==price(b)and x['spend_gap_pct']<=5
   assert x['count']<=limit(n) and x['enemy_count']<=limit(b)
 receipt=dict(pairs=len(m),rounds=len(actual),plan=checksum,actors=len({k[0]for k in m}),inputs=lp.hashfile(D/name/'pairs.csv'),groups=dict(collections.Counter(r['category']for r in expected.values())),hazards='No active CreateResource or CreateTintedCells actor or product path',scope='planned only')
 if name in ['corrino-01','td-scout-01']:
  native=D.parent/'foreman'/(name+'-native.json');proof=jload(native)
  assert proof['patch']==lp.hashfile(D/name/'change.patch')==jload(D/name/'receipt.json')['patch']
  assert (proof.get('worker_receipt')or proof.get('receipt'))==lp.hashfile(D/name/'receipt.json')
  receipt['patch']=proof['patch'];receipt['native_hash']=lp.hashfile(native)
 strict(G/(name+'-checks.json'),jsonb(receipt))
 return plan,expected
def file_run(name,k='baseline'):
 leaves=[p for p in R.glob(name+'-'+k+'-seed-*')if p.is_dir()and (p/'actor_receipts.json').is_file()]
 assert len(leaves)<=1,name
 if not leaves:return
 run=leaves[0];rc=jload(run/'setup.json');pr=jload(run.with_suffix('.provenance.json'))
 assert all(pr[x]==rc[x]for x in ('seed','plan_sha256','rules_hash','dll_hash','batch'))
 assert rc['seed']==int(run.name.split('-')[-1])
 if k=='baseline':assert rc['rules_hash']=='d9bca9e2fa09800d'
 return run
def calibration(name):
 plan,expected=audit(name);run=file_run(name)
 if not run:return
 tag=name+'-base';record=G/tag
 if not (record/'index.json').exists():bundle(tag,[(run,plan,'base')])
 rows=read_bundle(tag);assert set(map(namekey,rows))==set(expected)
 print(name,len(rows),collections.Counter(x['review']for x in rows))
def paired(name,rule):
 plan,expected=audit(name)
 a=file_run(name);b=file_run(name,'candidate')
 if not(a and b):return
 assert jload(a/'setup.json')['seed']==jload(b/'setup.json')['seed']
 assert rule==jload(b/'setup.json')['rules_hash']and rule not in REVISIONS
 REVISIONS[rule]=name
 tag=name+'-pair';record=G/tag
 if not (record/'index.json').exists():bundle(tag,[(a,plan,'base'),(b,plan,name)],True)
 rows=read_bundle(tag);assert set(map(namekey,rows))==set(expected)
 print(name,len(rows),collections.Counter(x['review']for x in rows))
if __name__=='__main__':
 for k in checks:audit(k)
 for k in ['calibration-01','calibration-02']:calibration(k)
