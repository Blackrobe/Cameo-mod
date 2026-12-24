"""Join defense inventory to the lead ledger and gated, de-duplicated battle receipts."""
import csv,json,gzip,pathlib,collections
p=pathlib.Path(__file__).resolve().parent
shared=p.parent/'combat-coverage'
def readcsv(f):
    with f.open(encoding='utf-8-sig',newline='') as x:return list(csv.DictReader(x))
lead={r['actor_id']:r for r in readcsv(shared/'actors.csv')}
inventory={r['actor_id']:r for r in readcsv(p/'resolved-roster.csv')}
raw={r['actor_id']:r for r in readcsv(p/'roster.csv')}
decisions={r['actor_id']:r for r in readcsv(p/'decisions.csv')} if (p/'decisions.csv').exists() else {}
evidence=collections.defaultdict(list); runs=[]
for receipt_file in sorted(p.rglob('driver-receipt.json')):
    folder=receipt_file.parent
    rec=json.loads(receipt_file.read_text(encoding='utf8'))
    if rec.get('faction_gate')!='FACTION_OK' and rec['status']=='verified':
        rec['status']='diagnostic_unlocked'
    runs.append(dict(run=folder.relative_to(p).as_posix(),**rec))
    if rec['status']!='verified':continue
    actor_path=folder/'actor_receipts.json'
    if not actor_path.exists():continue
    for r in json.loads(actor_path.read_text(encoding='utf8')):
        result=r['result']
        key=(r['actor_id'],r.get('opponent',''),r.get('role',''),r.get('count',0),r.get('enemy_count',0),
             r.get('gap',0),r.get('orientation',0),r.get('seed',0),rec.get('variant','baseline'),
             json.dumps(result,sort_keys=True,separators=(',',':')))
        evidence[r['actor_id']].append(dict(key=key,run=folder.relative_to(p).as_posix(),opponent=r.get('opponent',''),
            role=r.get('role',''),gap=r.get('gap',''),orientation=r.get('orientation',''),variant=rec.get('variant','baseline'),
            outcome=result.get('outcome',''),rules_hash=r.get('rules_hash','')))
out=[]
for k,r in sorted(inventory.items()):
    l=lead.get(k,{}); d=decisions.get(k,{})
    all_e=evidence[k]; unique={}
    for e in all_e: unique.setdefault(e['key'],e)
    e=list(unique.values())
    arms=json.loads(r['arms']); power=json.loads(raw[k]['power'])
    if r['status']=='conditional':category='conditional'
    elif not arms:category='support'
    elif not any(w['hits'] for w in arms):category='special_or_indirect'
    else:category='direct_combat'
    outcomes=collections.Counter(x['outcome'] for x in e)
    roles=sorted({f"{x['opponent']}:{x['role']}" for x in e})
    out.append(dict(actor_id=k,category=category,lead_kind=l.get('kind',''),job=l.get('job',''),
      factions=r['factions'],cost=r['cost'],hp=r['hp'],power=json.dumps(power,separators=(',',':')),
      evidence='|'.join(sorted({x['run'] for x in all_e})),verified_rounds=len(e),verified_run_rounds=len(all_e),
      role_targets='|'.join(roles),variants='|'.join(sorted({x['variant'] for x in all_e})),outcomes='|'.join(f'{name}:{outcomes[name]}' for name in sorted(outcomes)),
      decision=d.get('decision','unresolved'),reason=d.get('reason','No scoped battle decision yet'),
      retest=d.get('retest',''),source=r['source']))
with (p/'coverage.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
with gzip.open(shared/'resolved.json.gz','rt',encoding='utf8') as f:resolved=json.load(f)['actors']
excluded=[]
for k,a in sorted(resolved.items()):
 if a.get('__kind')=='def' and k not in inventory:
  excluded.append(dict(actor_id=k,reason='not in reachable fixed inventory; inspect acquisition or mobile/deployed state',source=a.get('__source','')))
with (p/'excluded.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['actor_id','reason','source']);w.writeheader();w.writerows(excluded)
(p/'driver-runs.json').write_text(json.dumps(runs,indent=2)+'\n')
print('categories',collections.Counter(x['category'] for x in out),'verified IDs',sum(bool(x['verified_rounds']) for x in out),
      'unique rounds',sum(x['verified_rounds'] for x in out),'run rounds',sum(x['verified_run_rounds'] for x in out),
      'excluded',len(excluded),'runs',len(runs))

