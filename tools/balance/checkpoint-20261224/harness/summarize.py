"""Summarize validated wave receipts without treating missing or timed out rounds as wins."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from arena_batch import load, read_actors, read_plan, require


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--actors', type=Path, required=True)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--runs', type=Path, nargs='+', required=True)
    p.add_argument('--out', type=Path, required=True)
    a=p.parse_args()
    actors=read_actors(a.actors)
    plan, checksum=read_plan(a.plan)
    expected=defaultdict(list)
    for batch in plan['batches']:
        for r in batch['records']:
            if r['role']!='control': expected[r['actor_id']].append((r['opponent'],r['role']))
    skipped=defaultdict(set)
    for r in plan['skipped']: skipped[r['actor_id']].add(r['reason'])
    observed=defaultdict(list); rounds=[]; seen=set(); builds=set()
    for root in a.runs:
        for f in sorted(root.rglob('actor_receipts.json')):
            setup=load(f.parent/'setup.json')
            require(setup['plan_sha256']==checksum, f'Wrong plan: {f}')
            builds.add((setup['rules_hash'],setup['dll_hash']))
            for r in load(f):
                k=(r['batch'],r['seed'],r['result']['round'])
                require(k not in seen, f'Duplicate result: {k}'); seen.add(k)
                result=r['result']; key=r['actor_id']
                require(key in actors, f'Unknown actor {key}')
                observed[key].append(r)
                rounds.append(dict(actor_id=key,opponent=r['opponent'],role=r['role'],
                                   batch=r['batch'],seed=r['seed'],gap=r['gap'],orientation=r['orientation'],
                                   spend=r['cost']*r['count'],enemy_spend=r['enemy_cost']*r['enemy_count'],
                                   **result))
    require(len(builds)<=1, 'Mixed builds')
    summary=[]
    for key in sorted(actors):
        rows=observed[key]; outcomes=Counter(r['result']['outcome'] for r in rows)
        real=[r for r in rows if r['role']!='control']
        n=len(real); pct=lambda field: round(sum(r['result'][field] for r in real)/n,2) if n else ''
        summary.append(dict(actor_id=key,status='sampled' if n else 'planned' if expected[key] else 'excluded',
                            planned_pairs=len(expected[key]),samples=n,controls=len(rows)-n,
                            won=sum(r['result']['outcome']=='won' for r in real),
                            lost=sum(r['result']['outcome']=='lost' for r in real),
                            mutual=sum(r['result']['outcome']=='mutual' for r in real),
                            timeout=sum(r['result']['outcome']=='timeout' for r in real),
                            hp_pct=pct('hp_pct'),enemy_hp_pct=pct('enemy_hp_pct'),
                            planned='|'.join(sorted({f'{role}:{opp}' for opp,role in expected[key]})),
                            tested='|'.join(sorted({f"{r['role']}:{r['opponent']}" for r in real})),
                            exclusions='|'.join(sorted(skipped[key]))))
    a.out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('actors.csv',summary),('rounds.csv',rounds)]:
        if not rows: continue
        with (a.out/name).open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f'{len(rounds)} rounds; {sum(r["status"]=="sampled" for r in summary)} sampled subjects')


if __name__=='__main__': main()
