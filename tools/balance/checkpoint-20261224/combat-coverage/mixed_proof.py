"""Read-only replay of serial arenas with multiple native owners per map.
The two wrapper players carry map objectives but never own tested teams.
"""
from locked_proof import *
import re
from itertools import chain
TEMPLATE='f9b9519eb908f0e30ce19f0e39b17bb937ae82365c3469be1543fe240ce81ff5'
known={'mixed-owner-pilot-plan':'77f1c922fb41df7c1349a2f7c75ba28f0453effdf51947475a303ba6fe36e188','wave2-primary-mixed-plan':'98c5348d01ded8e8d8d991712eb0a856d35800529082d16eef2ac34a7da42a1d','wave2-confirmation-mixed-plan':'22a8a57b5a329ada4827e337a62b3a50da6553e336da80296b38cfbc8daf43f6'}
def audit_map(s,owners):
 defs=re.findall(r'^\tPlayerReference@(Arena[AB]_[^:\n]+):\n((?:\t\t[^\n]*\n)+)',s,re.M)
 expected=[{'ArenaA_'+x[0]for x in owners},{'ArenaB_'+x[1]for x in owners}]
 assert set(name for name,_ in defs)==set.union(*expected)and len(defs)==sum(map(len,expected)),'missing or duplicate player'
 for name,raw in defs:
  pieces=[t.strip().split(': ',1)for t in raw.splitlines()]
  assert all(len(x)==2 for x in pieces)and len(pieces)==4,'unexpected map ownership fields'
  fields=dict(pieces);side=0 if name.startswith('ArenaA_')else 1
  assert fields['Name']==name and fields['Faction']==name.split('_',1)[1] and fields['LockFaction']=='True','unlocked owner'
  assert set(fields['Enemies'].split(', '))==expected[1-side] and len(fields['Enemies'].split(', '))==len(expected[1-side]),'hostility gap'
def audit_log(s,owners):
 marks=[x for x in s.splitlines()if x.startswith(('OWNER_','BATCH_'))]
 assert len(marks)==len(owners)*4+1 and marks[-1].startswith('BATCH_CLEAN '),'extra or missing events'
 for i,(a,b)in enumerate(owners):
  start,who,init,end=marks[i*4:i*4+4]
  assert who==f'OWNER_OK {i+1},{a},{b}',('owner proof',i+1)
  assert all(x.startswith(f'{label} {i+1},')for x,label in [(start,'BATCH_CLEAN'),(init,'BATCH_INIT'),(end,'BATCH_END')]),'event order'
def make_fixture(r):
 a,b=r['owner_factions']
 return [r['actor_id'],r['count'],r['opponent'],r['enemy_count'],r['gap'],r['orientation'],ab.lua_kind(r['kind']),ab.lua_kind(r['enemy_kind']),'ArenaA_'+a,'ArenaB_'+b,a,b]
def make_render(cases,rooms=1):
 assert rooms==1 and hashfile(H/'arena_mixed.lua')==TEMPLATE,'unreviewed Lua template'
 return (H/'arena_mixed.lua').read_text(encoding='utf8').replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))
def native_mixed(run,plan):
 setup=ab.load(run/'setup.json');rc=ab.load(run/'receipt.json')
 allb,checksum=ab.read_plan(plan)
 assert known[plan.name]==setup['plan_sha256']==checksum
 b=allb['batches'][setup['batch']]; records=b['records']
 assert b['index']==setup['batch']and b['mixed']and b['factions']==setup['factions']
 assert 0<len(records)<=144 and len(records)%4==0 and setup['rooms']==1
 owners=[r['owner_factions']for r in records]
 assert len(set(chain(*owners)))<=24
 support=Path(rc['support']).resolve()
 assert support.is_relative_to(run.resolve())
 logs=support/'Logs';maps=run/'variants'/ab.arena.VARIANT
 assert set(setup['map_hashes'])=={'map.bin','map.png','map.yaml','rules.yaml','test.lua'}
 audit_map((maps/'map.yaml').read_text(encoding='utf-8-sig'),owners)
 audit_log((logs/'lua.log').read_text(encoding='utf-8-sig'),owners)
 fr,re0=ab.fixture,ab.render
 try:
  ab.fixture=make_fixture;ab.render=make_render
  rows=verify(run,plan)
 finally:ab.fixture=fr;ab.render=re0
 assert len(rows)==len(records)
 raw=hashfile(run/'actor_receipts.json')
 return [dict(**{('unit_'+k if k in ('hp','enemy_hp')else k):v for k,v in x.items()if k not in ('result','owner_factions')},**x['result'],map=run.relative_to(D.parent).as_posix(),owner=fs[0],opponent_owner=fs[1],plan=plan.name,raw_sha256=raw,lua_log=rc['lua_sha256'],ownership_basis='locked_map_reciprocal_enemies_and_per_round_lua')for x,fs in zip(rows,owners)]
