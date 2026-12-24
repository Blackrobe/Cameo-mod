"""Freeze two lead-owned wave2 pair sets for the locked generic harness."""
import csv
from pathlib import Path
from types import SimpleNamespace
import arena_batch as h

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent/'combat-coverage'

def convert(src,dst):
    with src.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    with dst.open('x',encoding='utf-8',newline='') as f:
        fields=['actor_id','opponent','role','subject_count','opponent_count']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:
            w.writerow(dict(actor_id=r['actor_id'],opponent=r['opponent'],role=r['role'],
                            subject_count=r['subject_count'],opponent_count=r['opponent_count']))

def main():
    for name in ('wave2-primary','wave2-confirmation'):
        source=ROOT/f'{name}.csv'; pairs=HERE/f'{name}-normalized.csv';convert(source,pairs)
        h.plan(SimpleNamespace(actors=HERE/'actors-d3b167a46a47.csv',ids=None,ids_file=ROOT/f'{name}.ids',
            pairs=pairs,exclude_runs=None,roles=['intended','counter'],budget=3000,no_controls=False,
            out=HERE/f'{name}-plan'))

if __name__=='__main__':main()
