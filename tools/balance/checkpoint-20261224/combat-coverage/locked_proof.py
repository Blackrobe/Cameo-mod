"""Read-only cross-check. No game process and no receipt writes."""
from batchcheck import *
import locked_trial as locked
def native(run,plan):
 setup=ab.load(run/'setup.json');rc=ab.load(run/'receipt.json')
 desc=ab.read_plan(plan)[0];batch=desc['batches'][int(setup['batch'])]
 assert setup['factions']==batch['factions']
 fs=setup['factions']
 assert len(fs)==2 and all(fs)
 g=Path(rc['support']).resolve()
 assert g.is_relative_to(run.resolve()) and (g/'Logs').is_dir()
 s=(g/'Logs/lua.log').read_text(encoding='utf-8-sig')
 assert [x for x in s.splitlines()if x.startswith('OWNER_OK ')]==[f'OWNER_OK {i},{fs[0]},{fs[1]}'for i in range(1,len(batch['records'])+1)]
 assert not any(x.startswith(('BATCH_FAIL','OWNER_FAIL'))for x in s.splitlines())
 maps=(run/'variants'/ab.arena.VARIANT/'map.yaml').read_text(encoding='utf-8-sig')
 assert all(maps.count(f'\t\tFaction: {f}\n\t\tLockFaction: True\n')>=fs.count(f)for f in fs)
 meta=[json.loads(s)for f in (g/'Logs').glob('cameo-ai-players-*.jsonl')for s in f.read_text(encoding='utf-8-sig').splitlines() if s.strip()]
 assert {s['faction']for s in meta if s.get('seat')=='seat_4'}=={fs[0]},'telemetry mismatch'
 fr=ab.fixture;re=ab.render;lf=locked.factions
 try:
  locked.factions=fs;ab.fixture=locked.fixture;ab.render=locked.render
  rows=verify(run,plan)
 finally:
  ab.fixture=fr;ab.render=re;locked.factions=lf
 assert all(x['seed']==setup['seed'] for x in rows)
 return [dict(**{('unit_'+k if k in ('hp','enemy_hp')else k):v for k,v in x.items()if k!='result'},**x['result'],map=run.relative_to(D.parent).as_posix(),owner=fs[0],opponent_owner=fs[1],plan=plan.name,raw_sha256=hashfile(run/'actor_receipts.json'),lua_log=rc['lua_sha256'])for x in rows]
if __name__=='__main__':
 for a in ('baseline','candidate'):
  run=H/'army-locked-compare'/a
  if not (run/'actor_receipts.json').is_file():continue
  data=native(run,H/f'locked-{a}-plan')
  print(a,len(data));summary(data)
