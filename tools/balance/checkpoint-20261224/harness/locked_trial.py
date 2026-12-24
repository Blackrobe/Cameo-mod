"""Faction locked repeat of selected ArmyMen probes."""
import json
from pathlib import Path
from types import SimpleNamespace
import time
import arena_batch as h
from army_trial import HERE, RUNTIME, runtime_fingerprint

original_map=h.arena.make_map
original_fixture=h.fixture
original_validate=h.validate
factions=None


def make_map(folder,fs,cases):
    original_map(folder,fs,cases)
    path=folder/'map.yaml'; text=path.read_text(encoding='utf-8')
    for f in set(fs):
        old=f'\t\tFaction: {f}\n'
        h.require(old in text,'Faction missing in map')
        text=text.replace(old,old+'\t\tLockFaction: True\n')
    path.write_text(text,encoding='utf-8')


def fixture(r): return original_fixture(r)+list(factions)


def render(cases,rooms=1):
    h.require(rooms==1,'Serial only')
    return (HERE/'arena_locked.lua').read_text(encoding='utf-8').replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))


def validate(args):
    out=args.out.resolve() if hasattr(args,'out') else args.run.resolve()
    receipt=h.load(out/'receipt.json'); setup=h.load(out/'setup.json')
    plan,_=h.read_plan(args.plan); rows=plan['batches'][setup['batch']]['records']
    log=(Path(receipt['support'])/'Logs'/'lua.log').read_text(encoding='utf-8-sig')
    actual=[s for s in log.splitlines() if s.startswith('OWNER_OK ')]
    expected=[f'OWNER_OK {i},{factions[0]},{factions[1]}' for i in range(1,len(rows)+1)]
    h.require(actual==expected,'Faction proof mismatch')
    original_validate(args)


def prepare():
    for arm in ('baseline','candidate'):
        source,checksum=h.read_plan(HERE/f'army-{arm}-plan')
        b=source['batches'][0]; rows=b['records'][:8]
        h.require(len(rows)==8,'Unexpected source')
        out=HERE/f'locked-{arm}-plan';out.mkdir()
        doc=dict(version=1,budget=source['budget'],source_sha256=checksum,skipped=[],
                 batches=[dict(b,index=0,records=rows,room_safe=False)])
        doc['sha256']=h.digest(doc);h.dump(out/'plan.json',doc)


def run():
    global factions
    h.arena.make_map=make_map;h.fixture=fixture;h.render=render;h.validate=validate
    h.checked_fingerprint=lambda:runtime_fingerprint(h)
    out=HERE/'army-locked-compare';out.mkdir(exist_ok=False)
    for arm in ('baseline','candidate'):
        h.arena.DEV=HERE/('dev-bin' if arm=='baseline' else 'candidate-dev-bin')
        h._fingerprint=h._stat=None
        plan=HERE/f'locked-{arm}-plan';factions=h.read_plan(plan)[0]['batches'][0]['factions']
        h.run(SimpleNamespace(plan=plan,batch=0,seed=871010,out=out/arm,rooms=1))


if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['prepare']: prepare()
    elif sys.argv[1:] == ['run']: run()
    else: raise SystemExit('Use prepare or run')
