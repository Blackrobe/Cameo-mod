"""Write a compact progress receipt from completed games in one plan and run folder."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from arena_batch import dump, load, read_plan, require


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--runs',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--next',default='Continue pending batches')
    a=p.parse_args()
    plan,checksum=read_plan(a.plan)
    games=[]; subjects=set(); counts=Counter(); seen=set(); last=None
    for f in a.runs.rglob('actor_receipts.json'):
        setup=load(f.parent/'setup.json'); receipt=load(f.parent/'receipt.json')
        require(setup['plan_sha256']==checksum,'Mixed plan')
        key=(setup['batch'],setup['seed']); require(key not in seen,'Duplicate game'); seen.add(key)
        rows=load(f); roles=Counter(r['role'] for r in rows)
        ids={r['actor_id'] for r in rows if r['role']!='control'}
        start=datetime.fromisoformat(setup['started_utc']); end=datetime.fromisoformat(receipt['ended_utc'])
        games.append(dict(batch=key[0],seed=key[1],started_utc=start.isoformat(),ended_utc=end.isoformat(),
                          active_seconds=receipt['active_seconds'],roles=dict(roles),distinct_subjects=len(ids),
                          rooms=setup.get('rooms',1),folder=str(f.parent)))
        subjects.update(ids); counts.update(roles)
    games.sort(key=lambda g:g['started_utc'])
    blocked=0
    for g in games:
        start=datetime.fromisoformat(g['started_utc']); end=datetime.fromisoformat(g['ended_utc'])
        g['blocked_seconds_since_previous']=round(max(0,(start-last).total_seconds()),2) if last else 0
        blocked+=g['blocked_seconds_since_previous']; last=end
    series=load(a.runs/'series.json') if (a.runs/'series.json').exists() else {}
    report=dict(updated_utc=datetime.now(timezone.utc).isoformat(),plan_sha256=checksum,
                planned_games=len(plan['batches']),completed_games=len(games),failed=series.get('failed',[]),
                distinct_subjects=len(subjects),roles=dict(counts),active_seconds=round(sum(g['active_seconds'] for g in games),2),
                blocked_seconds_between_games=round(blocked,2),folder=str(a.runs),next_action=a.next,games=games)
    dump(a.out,report)
    print(f'{len(games)} games, {len(subjects)} subjects, {dict(counts)}')


if __name__=='__main__': main()
