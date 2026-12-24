"""Validate each complete group before a terrain-producing case. Never make up a missing receipt."""
from mixed_review import *
from full_reach import out as hz
from pathlib import Path
def protected_names():
 return {r['actor_id']for r in readcsv(hz/'wave2-route.csv')if r['route']=='hold_from_first_case'}
def prefix_read(folder,plan,run,limit,source):
 ab=lp.ab;setup=jload(run/'setup.json');rc=jload(run/'receipt.json')
 allb,checksum=ab.read_plan(plan)
 assert mix.known[plan.name]==setup['plan_sha256']==checksum
 b=allb['batches'][setup['batch']];records=b['records'];hazard=protected_names()
 assert b['index']==setup['batch']and b['mixed']and b['factions']==setup['factions']
 assert 0<len(records)<=144 and len(records)%4==0 and setup['rooms']==1
 assert limit>0 and limit%4==0 and limit==next(i for i,r in enumerate(records)if hazard&{r['actor_id'],r['opponent']})
 owners=[r['owner_factions']for r in records];assert len(set(mix.chain(*owners)))<=24
 support=Path(rc['support']).resolve()
 assert support.is_relative_to(run.resolve())and rc['status']=='ok'and rc['exit_code']==0
 logs=support/'Logs';maps=run/'variants'/ab.arena.VARIANT
 assert set(setup['map_hashes'])=={'map.bin','map.png','map.yaml','rules.yaml','test.lua'}
 assert all(lp.hashfile(maps/k)==h for k,h in setup['map_hashes'].items())
 assert not any(logs.glob('exception-*.log'))and lp.hashfile(logs/'lua.log')==rc['lua_sha256']
 assert set(re.findall(r'DEV SEED pinned - RandomSeed=(\d+)\b',(logs/'server.log').read_text(encoding='utf-8-sig')))=={str(setup['seed'])}
 cases=[mix.make_fixture(r)for r in records]
 assert cases==jload(run/'fixtures.json')and ab.digest(cases)==setup['fixtures_sha256']
 assert (maps/'test.lua').read_text(encoding='utf8')==mix.make_render(cases)
 mix.audit_map((maps/'map.yaml').read_text(encoding='utf-8-sig'),owners)
 text=(logs/'lua.log').read_text(encoding='utf-8-sig');mix.audit_log(text,owners)
 lines=[l for l in text.splitlines()if l.startswith(('BATCH_','OWNER_'))]
 slice0='\n'.join(lines[:limit*4+1]);mix.audit_log(slice0,owners[:limit])
 data=ab.parse_events(slice0,records[:limit])
 raw=[dict(meta,result=v,seed=setup['seed'],batch=setup['batch'],rules_hash=setup['rules_hash'],dll_hash=setup['dll_hash'])for meta,v in zip(records,data)]
 assert len(raw)==limit
 if source is None:
  source=logs/'lua.log'
  assert lp.hashfile(source)==rc['lua_sha256']
 else:assert raw==jload(source)
 sha=lp.hashfile(source)
 rows=[dict(**{('unit_'+k if k in ('hp','enemy_hp')else k):v for k,v in x.items()if k not in ('result','owner_factions')},**x['result'],map=run.relative_to(D.parent).as_posix(),owner=fs[0],opponent_owner=fs[1],plan=plan.name,raw_sha256=sha,lua_log=rc['lua_sha256'],ownership_basis='locked_reciprocal_map_and_lua_before_first_terrain_source',source=os.path.relpath(source,D).replace('\\','/'))for x,fs in zip(raw,owners)]
 return verify_rows(rows,setup,run,'base')
def primary3():
 folder=R/'wave2-primary-batch03-prefix-104'
 plan=R/'wave2-primary-mixed-plan';run=R/'wave2-primary-mixed/batch-0003-seed-876003'
 rows=prefix_read(folder,plan,run,104,folder/'prefix_actor_receipts.json')
 assert {x['seed']for x in rows}=={876003}
 seal('w2-p-03-prefix',rows)
def primary7():
 plan=R/'wave2-primary-mixed-plan';run=R/'wave2-primary-mixed-continuation/batch-0007-seed-876007'
 rows=prefix_read(None,plan,run,112,None)
 assert {x['seed']for x in rows}=={876007}
 seal('w2-p-07-prefix',rows)
if __name__=='__main__':primary3();primary7()
