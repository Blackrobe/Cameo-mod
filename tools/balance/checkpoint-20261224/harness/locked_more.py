"""Continue faction-locked ArmyMen trials, prioritizing the machinegunner."""
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import time
import locked_trial as l
import arena_batch as h


def prepare():
    completed=Path(__file__).resolve().parent/'army-locked-compare'/'baseline'/'actor_receipts.json'
    prior=set()
    if completed.exists():
        prior={(r['actor_id'],r['opponent'],r['role'],r['gap'],r['orientation']) for r in h.load(completed)}
    for arm in ('baseline','candidate'):
        source,checksum=h.read_plan(l.HERE/f'army-{arm}-plan')
        grouped=defaultdict(list)
        for b in source['batches']:
            for i in range(0,len(b['records']),4):
                rows=b['records'][i:i+4]; r=rows[0]
                if r['role']!='control':
                    rows=[x for x in rows if (x['actor_id'],x['opponent'],x['role'],x['gap'],x['orientation']) not in prior]
                if not rows: continue
                priority=0 if r['actor_id']=='army_machinegunner' else 1
                grouped[(priority,tuple(b['factions']))].extend(rows)
        batches=[]
        for (priority,fs),rows in sorted(grouped.items()):
            for i in range(0,len(rows),48):
                batches.append(dict(index=len(batches),factions=list(fs),terrain='land',room_safe=False,records=rows[i:i+48]))
        out=l.HERE/f'more-v2-{arm}-plan';out.mkdir()
        doc=dict(version=1,budget=source['budget'],source_sha256=checksum,skipped=[],batches=batches)
        doc['sha256']=h.digest(doc);h.dump(out/'plan.json',doc)
        print(arm,len(batches),'batches',sum(len(b['records']) for b in batches),'rounds')


def run():
    l.h.arena.make_map=l.make_map;h.fixture=l.fixture;h.render=l.render;h.validate=l.validate
    h.checked_fingerprint=lambda:l.runtime_fingerprint(h)
    out=l.HERE/'army-more-locked-v2';out.mkdir()
    plans={a:h.read_plan(l.HERE/f'more-v2-{a}-plan')[0] for a in ('baseline','candidate')}
    def sig(b): return (b['factions'],[(r['actor_id'],r['opponent'],r['role'],r['count'],r['enemy_count'],r['gap'],r['orientation']) for r in b['records']])
    h.require([sig(b) for b in plans['baseline']['batches']]==[sig(b) for b in plans['candidate']['batches']],'Fixture mismatch')
    cache={}; done=[]
    for i,b in enumerate(plans['baseline']['batches']):
        l.factions=b['factions']
        for arm in ('baseline','candidate'):
            h.arena.DEV=l.HERE/('dev-bin' if arm=='baseline' else 'candidate-dev-bin')
            h._fingerprint,h._stat=cache.get(arm,(None,None))
            start=time.monotonic()
            h.run(SimpleNamespace(plan=l.HERE/f'more-v2-{arm}-plan',batch=i,seed=871020+i,out=out/f'{arm}-batch-{i:02}',rooms=1))
            cache[arm]=(h._fingerprint,h._stat)
            done.append(dict(arm=arm,batch=i,seconds=round(time.monotonic()-start,2)))
            h.dump(out/'progress.json',done)


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['run']:run()
    else:raise SystemExit('Use prepare or run')
