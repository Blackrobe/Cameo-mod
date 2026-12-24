"""Matched ArmyMen batches on private preview-lean runtime copies."""
from pathlib import Path
from types import SimpleNamespace
import time
import locked_more as source
import locked_trial as l
import arena_batch as h

HERE=l.HERE


def run():
    l.h.arena.make_map=l.make_map;h.fixture=l.fixture;h.render=l.render;h.validate=l.validate
    h.checked_fingerprint=lambda:l.runtime_fingerprint(h)
    out=HERE/'army-more-locked-lean-v2';out.mkdir(exist_ok=False)
    plans={a:h.read_plan(HERE/f'more-v2-{a}-plan')[0] for a in ('baseline','candidate')}
    def sig(b):return (b['factions'],[(r['actor_id'],r['opponent'],r['role'],r['count'],r['enemy_count'],r['gap'],r['orientation']) for r in b['records']])
    h.require([sig(b) for b in plans['baseline']['batches']]==[sig(b) for b in plans['candidate']['batches']],'Fixture mismatch')
    cache={};done=[]
    for i,b in enumerate(plans['baseline']['batches']):
        l.factions=b['factions']
        for arm in ('baseline','candidate'):
            h.arena.DEV=HERE/('lean-baseline' if arm=='baseline' else 'lean-candidate')
            h._fingerprint,h._stat=cache.get(arm,(None,None))
            start=time.monotonic()
            h.run(SimpleNamespace(plan=HERE/f'more-v2-{arm}-plan',batch=i,seed=871030+i,
                                  out=out/f'{arm}-batch-{i:02}',rooms=1))
            cache[arm]=(h._fingerprint,h._stat)
            done.append(dict(arm=arm,batch=i,seconds=round(time.monotonic()-start,2)))
            h.dump(out/'progress.json',done)


if __name__=='__main__':run()
