"""Snapshot of pace against the owner's deadlines. Manual only.
Checks reviewed outcomes against one canonical roster. No inferred approvals or invented deadlines."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from collections import Counter
import argparse,csv,json,hashlib,re,statistics
ev=Path(__file__).resolve().parents[1]
src=ev/'combat-coverage'
here=ev/'foreman'
start=datetime.fromisoformat('2026-12-24T00:26:23+00:00')
zone=timezone(timedelta(hours=7))
def local(now):return now.astimezone(zone).isoformat(timespec='seconds')
def read(f):return json.loads(f.read_bytes())
def hashfile(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def csvrows(f):
    with f.open(encoding='utf-8-sig',newline='') as fd:return list(csv.DictReader(fd))
def validate(q,reason):
    if not q:raise ValueError(reason)
p=argparse.ArgumentParser()
p.add_argument('tag')
a=p.parse_args()
validate(re.fullmatch(r'[A-Za-z0-9_-]+',a.tag),'tag')
out=here/a.tag
summary=read(out/'summary.json')
moment=datetime.fromisoformat(summary['until'])
actual=(moment-start).total_seconds()/3600
roster=csvrows(src/'actors.csv')
validate(hashfile(src/'actors.csv')==summary['roster_sha256'],'roster changed during snapshot, repeat')
keys={x['actor_id']:x for x in roster}
validate(len(keys)==len(roster),'duplicate actor')
powers=csvrows(src/'powers.csv')
factions=csvrows(src/'factions.csv')
verifysets={'power':{x['power_id'] for x in powers},'faction':{x['faction'] for x in factions}}
for r in roster:verifysets.setdefault(r['unit_count_scope'],set()).add(r['actor_id'])
validate(len(verifysets['power'])==len(powers) and len(verifysets['faction'])==len(factions),'duplicate cap')
covered={};closed=Counter();ht=Counter();focus=Counter();roles=Counter();times={}
# A review can aggregate many independent traces. A reopen explicitly removes its prior credit.
for f in sorted((here/'verified').glob('*.json')):
    doc=read(f)
    for item in doc['items']:
        kind=item['kind'];identity=item['id']
        validate(identity in verifysets[kind],('roster drift',identity))
        key=(kind,identity)
        stamp=datetime.fromisoformat(item['asof'])
        if stamp>moment or stamp<start:continue
        if key in covered and stamp<=covered[key][0]:continue
        trace=(ev/item['proof']).resolve()
        validate(trace.is_relative_to(ev) and hashfile(trace)==item['sha256'],'evidence changed '+identity)
        validate(item['state'] in ('open','role','technical','integrated','owner-accepted'),'state')
        covered[key]=stamp,item['state']
for (kind,identity),(stamp,state) in covered.items():
    if state=='open':continue
    roles[kind]+=1
    if state=='role':continue
    focus[kind]+=1
    if state in ('integrated','owner-accepted'):closed[kind]+=1
    if state=='owner-accepted':ht[kind]+=1
metrics={}
for kind,ids in verifysets.items():
    n=len(ids);complete=closed[kind];remaining=n-complete;rate=complete/actual
    metrics[kind]=dict(scope=n,role_checked=roles[kind],role_per_wall_hour=round(roles[kind]/actual,3),technical=focus[kind],integrated=complete,accepted=ht[kind],left=remaining,integrated_per_wall_hour=round(rate,3),required_72h=round(remaining/(72-actual),3) if actual<72 else None,required_168h=round(remaining/(168-actual),3) if actual<168 else None,constant_rate_projection=local(moment+timedelta(hours=remaining/rate)) if rate else None)
events=csvrows(src/'decisions.csv')
n=len(events)
mature=[r for r in events if r['decision'] in ('retain','change')]
games=read(out/'games.json'); trials=read(out/'trials.json')
sample=[s['seconds'] for s in games if s['classification']=='decisive']
locked=[t for t in trials if not t['flags'] and t['phase'] not in ('diagnostic','repeat control')]
nrot=sum(t['rounds']for t in locked)
locked_secs=sum(t['seconds'] for t in locked)
result=dict(at=local(moment),start=local(start),target=local(start+timedelta(hours=72)),strategy_review=local(start+timedelta(hours=168)),elapsed=round(actual,4),baseline=summary['roster_sha256'],by_kind=metrics,diagnostic_decisions=dict(Counter(q['decision'] for q in events)),provenance=dict(Counter(q.get('scope_verification','unknown') for q in mature)),full_game_sample=len(sample),full_game_med_s=statistics.median(sample) if sample else None,full_game_span_s=[min(sample),max(sample)] if sample else None,locked_rounds=nrot,comparable_rounds=summary.get('eligible_comparisons'),locked_seconds=round(locked_secs,1),slot_seconds=summary['slot_seconds'],games=summary['economic_games_by_kind'],owner_review_duration_hours=None,expected_finish=None)
with (out/'pace.json').open('x',encoding='utf-8') as fd:json.dump(result,fd,indent=2)
print(json.dumps({k:v for k,v in result.items() if k not in ('by_kind','baseline')}))
print([(k,v['scope'],v['integrated'],v['required_72h'],v['required_168h'])for k,v in metrics.items()])
