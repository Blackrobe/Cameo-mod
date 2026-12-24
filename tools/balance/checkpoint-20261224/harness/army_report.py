"""Compare completed matching ArmyMen receipts; retain incomplete pairs as pending."""
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from arena_batch import dump, load, require
from army_trial import BASE, sha

HERE=Path(__file__).resolve().parent
ROOT=HERE/'army-compare'
games=[]; data={}; hashes={}
for folder in ROOT.glob('*-batch-*'):
    f=folder/'actor_receipts.json'
    if not f.exists(): continue
    arm=folder.name.split('-')[0]; setup=load(folder/'setup.json'); receipt=load(folder/'receipt.json')
    hashes.setdefault(arm,set()).add(setup['rules_hash'])
    rows=load(f)
    games.append(dict(arm=arm,batch=setup['batch'],seed=setup['seed'],started_utc=setup['started_utc'],
                      ended_utc=receipt['ended_utc'],active_seconds=receipt['active_seconds'],folder=str(folder),
                      roles=dict(Counter(r['role'] for r in rows)),
                      subjects=len({r['actor_id'] for r in rows if r['role']!='control'})))
    for r in rows:
        key=(r['batch'],r['seed'],r['actor_id'],r['opponent'],r['role'],r['gap'],r['orientation'])
        require((arm,key) not in data,'Duplicate comparison row')
        data[arm,key]=r
require(all(len(v)==1 for v in hashes.values()),'Mixed rule versions')
keys=sorted({key for _,key in data}); output=[]
for key in keys:
    b=data.get(('baseline',key)); c=data.get(('candidate',key))
    if not b or not c: continue
    require((b['count'],b['enemy_count'])==(c['count'],c['enemy_count']),'Unequal groups')
    row=dict(zip(('batch','seed','actor_id','opponent','role','gap','orientation'),key))
    for arm,r in [('baseline',b),('candidate',c)]:
        for field in ('outcome','ticks','hp_pct','enemy_hp_pct','first_hurt','enemy_first_hurt'):
            row[f'{arm}_{field}']=r['result'][field]
    output.append(row)
if output:
    with (ROOT/'paired-results.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
    groups=defaultdict(list)
    for r in output:
        groups[(r['actor_id'],r['opponent'],r['role'],r['gap'])].append(r)
    stats=[]
    for key,rows in sorted(groups.items()):
        s=dict(zip(('actor_id','opponent','role','gap'),key),samples=len(rows))
        for arm in ('baseline','candidate'):
            outcomes=Counter(r[f'{arm}_outcome'] for r in rows)
            for outcome in ('won','lost','mutual','timeout'): s[f'{arm}_{outcome}']=outcomes[outcome]
            for metric in ('ticks','hp_pct','enemy_hp_pct'):
                s[f'{arm}_{metric}']=round(sum(r[f'{arm}_{metric}'] for r in rows)/len(rows),2)
        stats.append(s)
    with (ROOT/'paired-summary.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(stats[0]));w.writeheader();w.writerows(stats)
with (BASE/'subject-overrides.csv').open(encoding='utf-8-sig',newline='') as f:
    overrides=list(csv.DictReader(f))
files=load(BASE/'receipt.json')['files']; actual={}
for rel,expected in files.items():
    actual[rel]={arm:sha(HERE/folder/rel) for arm,folder in [('before','dev-bin'),('after','candidate-dev-bin')]}
    require(actual[rel]==expected,'Runtime file provenance mismatch')
games.sort(key=lambda g:g['started_utc']);blocked=0;prev=None
for g in games:
    start=datetime.fromisoformat(g['started_utc']);end=datetime.fromisoformat(g['ended_utc'])
    g['blocked_seconds']=round(max(0,(start-prev).total_seconds()),2) if prev else 0
    blocked+=g['blocked_seconds'];prev=end
dump(ROOT/'report.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),rules_hashes={k:list(v) for k,v in hashes.items()},
                            patch_sha256=sha(BASE/'change.patch'),
                            changed_files=actual,
                            subject_overrides=overrides,
                            completed_games=games,paired_rounds=len(output),unpaired_rounds=len(data)-2*len(output),
                            active_seconds=round(sum(g['active_seconds'] for g in games),2),blocked_seconds=round(blocked,2),
                            next_action='Complete remaining matched batches; review role and control outcomes'))
print(f'{len(games)} games, {len(output)} paired rounds')
