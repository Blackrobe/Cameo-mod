"""Re-run the exact locked baseline fixtures and seed on preview-lean for parity."""
from pathlib import Path
from types import SimpleNamespace
import json
import locked_trial as l
import arena_batch as h

def run():
    h.arena.DEV=l.HERE/'lean-baseline'
    l.factions=h.read_plan(l.HERE/'locked-baseline-plan')[0]['batches'][0]['factions']
    h.arena.make_map=l.make_map;h.fixture=l.fixture;h.render=l.render;h.validate=l.validate
    h.checked_fingerprint=lambda:l.runtime_fingerprint(h)
    h.run(SimpleNamespace(plan=l.HERE/'locked-baseline-plan',batch=0,seed=871010,
                          out=l.HERE/'army-lean-parity',rooms=1))
    before=h.load(l.HERE/'army-locked-compare'/'baseline'/'actor_receipts.json')
    after=h.load(l.HERE/'army-lean-parity'/'actor_receipts.json')
    h.require(len(before)==len(after)==8,'Wrong parity row count')
    equal=[]
    for a,b in zip(before,after):
        h.require((a['actor_id'],a['opponent'],a['role'],a['gap'],a['orientation'],a['count'],a['enemy_count'])==
                  (b['actor_id'],b['opponent'],b['role'],b['gap'],b['orientation'],b['count'],b['enemy_count']), 'Fixture mismatch')
        equal.append(a['result']==b['result'])
    report=dict(seed=871010,rules_full=before[0]['rules_hash'],rules_lean=after[0]['rules_hash'],
                identical_rounds=sum(equal),rounds=len(equal),per_round=equal,
                full_seconds=h.load(l.HERE/'army-locked-compare'/'baseline'/'receipt.json')['active_seconds'],
                lean_seconds=h.load(l.HERE/'army-lean-parity'/'receipt.json')['active_seconds'])
    h.dump(l.HERE/'army-lean-parity'/'parity.json',report)
    print(report)

if __name__=='__main__':run()
