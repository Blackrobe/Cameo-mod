"""Prepare and run the isolated ArmyMen candidate comparison."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'combat-coverage'/'army-01'
RUNTIME=HERE/'candidate-dev-bin'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare():
    receipt=__import__('json').loads((BASE/'receipt.json').read_text())
    if sha(BASE/'change.patch') != '2274943a42e7cc29190109d8324f2f2689e8b1dd9b05dcaf2a7748910a3086c6':
        raise ValueError('Candidate patch hash mismatch')
    for rel, hashes in receipt['files'].items():
        dest=RUNTIME/rel
        if sha(dest)!=hashes['before'] or sha(BASE/'after'/rel)!=hashes['after']:
            raise ValueError(f'Unexpected candidate input {rel}')
        shutil.copyfile(BASE/'after'/rel,dest)
        if sha(dest)!=hashes['after']: raise ValueError(f'Copy failed {rel}')
    import arena_batch as h
    actors=h.read_actors(HERE/'actors-d3b167a46a47.csv')
    with (BASE/'subject-overrides.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            for k in ('hp','armor','cost'): actors[r['actor_id']][k]=r[k]
    with (HERE/'army-candidate-actors.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(next(iter(actors.values()))));w.writeheader();w.writerows(actors.values())
    with (BASE/'pairs.csv').open(encoding='utf-8-sig',newline='') as src, (HERE/'army-pairs.csv').open('x',encoding='utf-8',newline='') as dst:
        w=csv.DictWriter(dst,fieldnames=['actor_id','opponent','role','subject_count','opponent_count']);w.writeheader()
        for r in csv.DictReader(src):
            w.writerow(dict(actor_id=r['actor_id'],opponent=r['opponent'],role=r['role'],subject_count=r['na'],opponent_count=r['nb']))
    for arm,ledger in [('baseline',HERE/'actors-d3b167a46a47.csv'),('candidate',HERE/'army-candidate-actors.csv')]:
        h.plan(SimpleNamespace(out=HERE/f'army-{arm}-plan',actors=ledger,ids=None,ids_file=BASE/'ids.txt',
            pairs=HERE/'army-pairs.csv',exclude_runs=None,roles=['intended','counter','peer'],budget=3000,no_controls=False))


def runtime_fingerprint(h):
    if h._fingerprint is None:
        import hashlib
        y=hashlib.sha256(); mod=h.ROOT/'mods'/'cameo'
        for source in sorted(mod.rglob('*.yaml')):
            rel=source.relative_to(mod)
            if rel.parts[0]=='maps': continue
            y.update(rel.as_posix().encode()+b'\0'+(h.arena.DEV/'mods'/'cameo'/rel).read_bytes())
        d=hashlib.sha256()
        for f in sorted(h.arena.DEV.glob('OpenRA*.dll')):
            d.update(f.name.encode()+b'\0'+f.read_bytes())
        h._fingerprint=(y.hexdigest()[:16],d.hexdigest());h._stat=h.runtime_stat()
    h.require(h.runtime_stat()==h._stat,'Runtime changed')
    return h._fingerprint


def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','run','validate','compare'])
    p.add_argument('--arm',choices=['baseline','candidate']);p.add_argument('--batch',type=int,default=0)
    p.add_argument('--seed',type=int,default=871010);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.command=='prepare': prepare();return
    if a.arm=='candidate': os.environ['CAMEO_ARENA_DEV']=str(RUNTIME)
    import arena_batch as h
    h.checked_fingerprint=lambda:runtime_fingerprint(h)
    def render(cases,rooms=1):
        h.require(rooms==1,'Serial only')
        return (HERE/'arena_safe.lua').read_text(encoding='utf-8').replace('FIXTURES',h.json.dumps(cases).replace('[','{').replace(']','}'))
    h.render=render
    if a.command=='compare':
        import time
        h.require(a.out is not None and not a.out.exists(),'Choose a new output directory')
        a.out.mkdir(parents=True)
        plans={arm:h.read_plan(HERE/f'army-{arm}-plan')[0] for arm in ('baseline','candidate')}
        def signature(b):
            return (b['factions'],[(r['actor_id'],r['opponent'],r['role'],r['count'],r['enemy_count'],r['gap'],r['orientation']) for r in b['records']])
        h.require([signature(b) for b in plans['baseline']['batches']]==[signature(b) for b in plans['candidate']['batches']],
                  'Arm fixtures differ')
        cache={}; results=[]
        for batch in range(len(plans['baseline']['batches'])):
            for arm in ('baseline','candidate'):
                h.arena.DEV=HERE/('dev-bin' if arm=='baseline' else 'candidate-dev-bin')
                h._fingerprint,h._stat=cache.get(arm,(None,None))
                leaf=a.out/f'{arm}-batch-{batch:02d}'
                start=time.monotonic()
                h.run(SimpleNamespace(plan=HERE/f'army-{arm}-plan',batch=batch,seed=a.seed+batch,out=leaf,rooms=1))
                cache[arm]=(h._fingerprint,h._stat)
                results.append(dict(arm=arm,batch=batch,seed=a.seed+batch,seconds=round(time.monotonic()-start,2)))
                h.dump(a.out/'comparison-progress.json',results)
        return
    args=SimpleNamespace(plan=HERE/f'army-{a.arm}-plan',batch=a.batch,seed=a.seed,out=a.out,run=a.out,rooms=1)
    if a.command=='run':h.run(args)
    else:h.validate(args)


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,IndexError) as exc:sys.exit(str(exc))
