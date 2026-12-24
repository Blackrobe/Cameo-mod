from curated1 import *
from datetime import datetime,timezone
def main():
 a=HAR/'wave2-primary-mixed-continuation/batch-0009-seed-876009'
 b=HAR/'harkonnen-death-01-candidate-80-seed-876009';pre=load(HERE/'harkonnen-crash-02.json')
 require(pre['seed']==876009 and fh(a/'setup.json')==pre['snapshot'] and fh(EV/pre['path'])==pre['exception_hash'],'drift')
 plan=load(HAR/'harkonnen-death-01-80-plan/plan.json')
 require(plan.pop('sha256')==canonical(plan)=='e12cc9bf58aed8f816a0559d6c9ca35d672f5704e3af25fbec3b8dc281a15dc8','replay')
 original=load(HAR/'wave2-primary-mixed-plan/plan.json')
 require(original.pop('sha256')==canonical(original)==plan['source_sha256']==VERSIONS['wave2-primary']['packed_sha'],'original')
 pre0=original['batches'][9]['records'];post0=plan['batches'][0]['records']
 require(post0==pre0[:80] and len(post0)==80 and pre0[80]['opponent']=='td_nod_apacheattackhelicopter','pre-registered cutoff mismatch')
 runs=[load(x/'setup.json')for x in (a,b)]
 for k in ('seed','factions','dll_hash','rooms'):require(runs[0][k]==runs[1][k],k)
 for k in ('map.png','map.bin','rules.yaml'):require(runs[0]['map_hashes'][k]==runs[1]['map_hashes'][k],k)
 require(runs[0]['rules_hash']=='d9bca9e2fa09800d'and runs[1]['rules_hash']=='4c902589461a0dec','unexpected runtime')
 proof=load(HAR/(b.name+'.provenance.json'));dev=Path(proof['runtime'])
 baseline,dll0,files0=inspect(HAR/'lean-baseline');candidate,dll,files=inspect(dev)
 require(candidate==runs[1]['rules_hash']and baseline==runs[0]['rules_hash']and dll==dll0==runs[0]['dll_hash'],'runtime drift')
 delta={k:dict(before=files0.get(k),after=files.get(k))for k in files.keys()|files0.keys()if files0.get(k)!=files.get(k)}
 require(delta==load(HERE/'intake/harkonnen-death-01/proposed.json')['paths'],'extraneous change')
 require(load(a/'fixtures.json')[:80]==load(b/'fixtures.json') and load(b/'fixtures.json')[72]==pre['failed_round'],'order or fixture mismatch')
 paths=[next(s.rglob('lua.log'))for s in (a,b)]
 logs=[text(path).splitlines()for path in paths]
 require(fh(paths[0])==pre['lua'],'old log changed')
 require(logs[0][-1].startswith('BATCH_INIT 73,') and len(logs[0])==291 and logs[0]==logs[1][:291],'deterministic prefix changed')
 results,n,cav,ov,ex,dup=arena(b,'harness',actors,set())
 require(n==80 and len(results)==80 and not any((cav,ov,ex,dup)),'invalid')
 wanted=SRC/'wave2-primary.csv'
 require(fh(wanted)==SOURCES['primary'],'question drift')
 questions={(q['actor_id'],q['opponent'],q['role']):q for q in rows(wanted)}
 r=load(b/'receipt.json')
 checks,meta=meters(b,dict(path=str(b.relative_to(EV)),rounds=n,seconds=r['active_seconds'],end_utc=r['ended_utc']),plan,questions,'primary',candidate)
 require(len(checks)==80 and checks[72]['actor_id']=='harkonnen_sardaukar','missing trial')
 for row in checks:row['batch']=9
 target=HERE/'harkonnen-replay-80';target.mkdir()
 csvdump(target/'verified-rounds.csv',checks);meta.update(idx=9)
 corrected=load(b/'actor_receipts.json')[72]['result']
 dump(target/'receipt.json',dict(at=datetime.now(timezone.utc).isoformat(),plan=canonical(plan),parent=canonical(original),sha=fh(target/'verified-rounds.csv'),delta=delta,prefix_lines=len(logs[0]),logs=[fh(x)for x in paths],original_crash=pre['exception_hash'],metadata=meta,crash_round=corrected,limits='Identical complete logged prefix through round 73 initialization. Same seed, map terrain, order, units, prices and owners. Cut after 80 to avoid Apache. Players unique to the unused tail omitted. Only active rule change is Harkonnen death. No credit for original crashed game or unrun tail.'))
 print('80 verified',corrected,meta['seconds'])
if __name__=='__main__':main()
