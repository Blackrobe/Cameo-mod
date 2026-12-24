"""One opt-in read pass over completed native batches. Stable summaries and no launcher."""
from decisionio import *
import mixed_proof as mix
def assert_bad(f,*args):
 try:f(*args)
 except (AssertionError,KeyError,IndexError):return True
 raise AssertionError('negative control accepted')
def pilot():
 t='mixed-owner-pilot';run=R/t;plan=R/(t+'-plan')
 bundle(t,[(run,plan,'base')])
 vv=lp.ab.read_plan(plan)[0]['batches'][0]['records']
 owners=[r['owner_factions']for r in vv]
 text=(run/'variants'/lp.ab.arena.VARIANT/'map.yaml').read_text(encoding='utf-8-sig')
 log=(Path(jload(run/'receipt.json')['support'])/'Logs/lua.log').read_text(encoding='utf-8-sig')
 for bad in (text.replace('LockFaction: True','LockFaction: False'),text.replace('Enemies: ArenaA_armymen','Enemies: Neutral'),text.replace('Name: ArenaA_armymen','Name: Player'),text.replace('Faction: armymen','Faction: scrin')):
  assert_bad(mix.audit_map,bad,owners)
 for bad in (log.replace('OWNER_OK 1,','OWNER_OK 2,'),log.replace('OWNER_OK 1','NO PROOF 1'),log.replace('OWNER_OK 1,armymen','OWNER_OK 1,cabal'),log.replace('BATCH_CLEAN 2','BATCH_CLEAN 4'),log+'\nOWNER_OK 9,armymen,td_gdi'):
  assert_bad(mix.audit_log,bad,owners)
 ctrl=R/'army-more-locked-lean-v2'
 pilot=jload(run/'actor_receipts.json')
 results=[]
 for i in (0,1):
  s=jload(ctrl/f'baseline-batch-{i:02}'/'actor_receipts.json')[:4]
  m=pilot[4*i:4*i+4]
  assert [{k:z[k]for k in ('actor_id','opponent','role','count','enemy_count','orientation','gap')} for z in s]==[{k:z[k]for k in ('actor_id','opponent','role','count','enemy_count','orientation','gap')} for z in m]
  assert [x['result']['outcome']for x in s]==[x['result']['outcome']for x in m]
  same=m[0]['seed']==s[0]['seed']
  if same:assert [x['result']for x in m]==[x['result']for x in s]
  results.append(dict(pair=[s[0]['actor_id'],s[0]['opponent']],serial_seed=s[0]['seed'],mixed_seed=m[0]['seed'],compared=4,identical_results=4 if same else 'not claimed',same_outcomes=True))
 strict(G/t/'controls.json',jsonb(dict(mutations_rejected=9,test_cases=results,role_credit=0,scope='Template and ownership controls. Same seed for GDI only. No duplicate actor credit.')))
def forecast(kind0):
 name='wave2-'+kind0;inner=R/(name+'-mixed-plan')
 p,cs=lp.ab.read_plan(inner);orig,osum=lp.ab.read_plan(R/(name+'-plan'))
 assert cs==mix.known[inner.name] and p['source_sha256']==osum and not p['skipped']
 rows=[x for b in p['batches']for x in b['records']]
 assert [dict(x,owner_factions=b['factions'])for b in orig['batches']for x in b['records']]==rows
 supplied={namekey(r):r for r in readcsv(D/(name+'.csv'))}
 assert len(supplied)==366 and len(rows)==1572 and len(p['batches'])==12
 matched={}
 for k,v in by(rows,namekey).items():
  assert sorted((x['gap'],x['orientation'])for x in v)==[(4,-1),(4,1),(12,-1),(12,1)]
  if k[-1]=='control':continue
  a,b,role=k;r=supplied[k]
  assert all([x['count']==int(r['subject_count']) and x['enemy_count']==int(r['opponent_count'])for x in v])
  assert all(x['owner_factions'][0]in fits(a) and x['owner_factions'][1]in fits(b)for x in v)
  assert all(x['hp']==actor_delta(a,'base')[0]and x['enemy_hp']==actor_delta(b,'base')[0]for x in v)
  assert all(x['cost']==price(a)and x['enemy_cost']==price(b)for x in v)
  assert all(0<x['count']<=min(16,limit(a)) and 0<x['enemy_count']<=min(16,limit(b))for x in v)
  assert all(x['spend_gap_pct']<=5 for x in v)
  matched[k]=r
 assert set(matched)==set(supplied)
 return p,matched
def process(name,code,seed_base):
 p,annotations=forecast(name); output=[]
 folder=R/('wave2-'+name+'-mixed')
 for i,b in enumerate(p['batches']):
  if (code=='p'and i in (3,7,9))or(code=='c'and i in (0,3,4,6,7,8,9,10)):
   tag=f'w2-{code}-{i:02}-prefix'
   if code=='p'and i==9 and (G/'w2-p-09-replay/checks.json').is_file():
    tag='w2-p-09-replay'
    rc=jload(G/tag/'checks.json')
    assert rc['source_index']==lp.hashfile(G/tag/'index.json')and rc['rounds']==80
    assert rc['review']==lp.hashfile(D.parent/'foreman/harkonnen-replay-80/receipt.json')
    assert all(x['rules_hash']=='4c902589461a0dec' and x['revision']=='harkonnen-death-01'for x in read_bundle(tag))
   if (G/tag/'index.json').is_file():
    for x in read_bundle(tag):
     if x['role']=='control':continue
     note=annotations[namekey(x)]
     output.append(dict(x,group_id=tag,category=note['category'],case=note['case'],hypothesis=note['prediction'],player_source=note['basis']))
   continue
  runs=[f/f'batch-{i:04d}-seed-{seed_base+i}'for f in (folder,folder.with_name(folder.name+'-continuation'))]
  done=[s for s in runs if (s/'actor_receipts.json').is_file()]
  if not done:continue
  assert len(done)==1
  run=done[0]
  assert jload(run/'setup.json')['seed']==seed_base+i and jload(run/'setup.json')['batch']==i
  tag=f'w2-{code}-{i:02}'
  if not (G/tag/'index.json').is_file():bundle(tag,[(run,R/(folder.name+'-plan'),'base')])
  for x in read_bundle(tag):
   if x['role']=='control':continue
   note=annotations[namekey(x)]
   output.append(dict(x,group_id=tag,category=note['category'],case=note['case'],hypothesis=note['prediction'],player_source=note['basis']))
 return output
def preflight():
 report={}
 for k in ['primary','confirmation']:
  p,r=forecast(k);report[k]=dict(plan=mix.known['wave2-'+k+'-mixed-plan'],packs=len(p['batches']),sha256=lp.hashfile(D/('wave2-'+k+'.csv')),rows=sum(len(b['records'])for b in p['batches']),paired=len(r),ids=len({j[0]for j in r}))
 strict(G/'mixed-forecast.json',jsonb(report));print(report)
def advance():
 a=process('primary','p',876000)+process('confirmation','c',877000)
 if not a:return
 assert len({namekey(x)for x in a})==len(a)
 save(G/'wave2-evidence.csv',encode_all(a))
 print(len(a),'pairs',collections.Counter(x['review']for x in a),len({x['actor_id']for x in a}))
def gunner():
 src=R/'army-02-candidate';install=R/'army-02-install.json'
 if not install.exists():return
 receipt=jload(install);previous=jload(D/'army-02/provenance.json')
 row=next(x for path,x in previous['files'].items()if path.endswith('/weapons.yaml'))
 assert receipt['installed']and receipt['new_sha256']==row['candidate']and receipt['old_sha256']==row['current']
 for i in (0,1):
  run=src/f'candidate-batch-{i:02}'
  if not (run/'actor_receipts.json').is_file():continue
  pred=R/'army-more-locked-lean-v2'/f'candidate-batch-{i:02}'
  tag=f'army-02-{i:02}'
  if not (G/tag/'index.json').is_file():bundle(tag,[(pred,R/'more-v2-candidate-plan','army-01'),(run,R/'more-v2-candidate-plan','army-02')],True)
  print(summarize(select([tag],'army_machinegunner','army-02')))
if __name__=='__main__':
 if '--preflight'in sys.argv:pilot();preflight()
 gunner();advance()
