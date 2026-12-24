"""Derive queue, placement and upgrade evidence pointers from the reviewed field corpus.
Read-only cross checks for batching. No status, price, balance or design verdicts emitted.
"""
from pathlib import Path
import csv, json, hashlib, datetime as dt, sys, re, collections as co, time
here=Path(__file__).resolve().parent
ev=here.parent;cd=ev/'combat-coverage'
def digest(data):return hashlib.sha256(data).hexdigest()
def fh(f):return digest(f.read_bytes())
def rows(f):
 with f.open(encoding='utf-8-sig',newline='')as s:return list(csv.DictReader(s))
def load(f):return json.loads(f.read_bytes())
def minimum(l):return min(l,default=None)
def save(f,item):
 with f.open('x',encoding='utf-8')as s:json.dump(item,s,indent=2)
def write(f,rr):
 assert rr
 with f.open('x',encoding='utf-8',newline='') as stream:
  wr=csv.DictWriter(stream,fieldnames=list(rr[0]))
  wr.writeheader()
  wr.writerows(rr)
 return fh(f)
def split(text):return set(filter(None,text.split('|')))
def fnum(x):return int(x) if x not in ('',None) else None
def visit(field,dest):
 start=time.monotonic()
 assert field.parent==dest.parent==here and not dest.exists()
 idx=load(field/'match-index.json')
 assert not idx.get('rejected')and all(fh(field/k)==v for k,v in idx['files'].items())
 keys=['actors.csv','tech-effects.csv','powers.csv','noncombat-routes.csv']
 input_hash={s:fh(cd/s) for s in keys}
 roster={r['actor_id']:r for r in rows(cd/'actors.csv')}
 assert len(roster)==2205 and sum(1 for x in roster.values()if x['unit_count_scope']=='primary_combat')==797
 sides={(z['uid'],z['seat']):z for z in rows(field/'sides.csv')}
 actors={(z['uid'],z['seat'],z['actor']):z for z in rows(field/'actors.csv')}
 lookup={(z['uid'],z['seat'],z['actor']):z for z in rows(field/'events.csv')}
 links=co.defaultdict(set);types=co.defaultdict(set);groups=co.defaultdict(set)
 for row in rows(cd/'tech-effects.csv'):
  k=row['prerequisite'].lower().lstrip('~!')
  if k not in roster or row['consumer']not in roster:continue
  links[k].add(row['consumer'])
  for effect in split(row['uses']):
   types[k].add(effect.split('@')[0])
  groups[row['consumer']].add(k)
 noted=co.defaultdict(lambda:co.defaultdict(list));raw_hash={}
 for entry in idx['proof']:
  root=ev/entry['source_path'];uid=entry['uid'];assert root.resolve().is_relative_to(ev)
  path,=root.glob('games/**/Logs/cameo-ai-unit-queue-*.jsonl')
  assert fh(path)==entry['sources']['unit-queue-']
  raw_hash[uid]=fh(path)
  with path.open(encoding='utf-8-sig')as stream:
   for line in stream:
    if not line.strip():continue
    r=json.loads(line)
    assert r['game_uid']==uid and r['kind'] in ('requested','queued','ready') and (uid,r['seat'])in sides
    noted[uid,r['seat'],r['type'].lower()][r['kind']].append(int(r['tick']))
 assert set(noted)<=set(lookup)
 evidence=[]; by=co.defaultdict(list); controls=co.defaultdict(list)
 for k in sorted(set(lookup)|set(actors)):
  uid,seat,act=k
  side=sides[uid,seat];fac=side['faction'];r=roster.get(act)
  if not r:continue
  own=fac in split(r['factions']);producer=fac in split(r['producer_factions'])
  item=lookup.get(k,{});actor=actors.get(k,{})
  data=noted[k];queued=sorted(data['queued']);ready=sorted(data['ready']);req=sorted(data['requested'])
  assert (minimum(queued),minimum(ready),len(queued),len(ready))==(fnum(item.get('first_queued')),fnum(item.get('first_ready')),int(item.get('queued_events',0)),int(item.get('ready_events',0)))
  placed=fnum(item.get('first_placed'))
  order=minimum(queued);first=minimum(ready)
  # Strict ordering plus an unmatched-completion flag. Ready can also be an unpaid grant.
  after=minimum(t for t in ready if order is not None and t>order)
  early=first is not None and (order is None or first<=order)
  later_bodies=fnum(actor.get('earliest_above_start_count'))
  actor_after=bool(after is not None and later_bodies is not None and later_bodies>=after)
  physical=bool(placed is not None and own)
  ordinary=bool(own and producer and after is not None and not early)
  effect=[]
  for mod in sorted(groups[act]):
   event=lookup.get((uid,seat,mod))
   if not event:continue
   t=minimum(x for x in (fnum(event['first_placed']),fnum(event['first_ready']))if x is not None)
   if t is not None:effect.append((t,mod))
  cutoff=minimum(t for t,m in effect)
  rec=dict(uid=uid,seat=seat,map=side['map'],faction=fac,opponent=side['opponent'],id=act,scope=r['unit_count_scope'],route=r['test_route'],own=int(own),source_possible=int(producer),requested=minimum(req),queued=order,ready=first,ready_before_queue=int(early),ready_after_queue=after,placed=placed,ordered=int(ordinary),placed_in_faction=int(physical),above_starts=later_bodies,seen_later=int(ordinary and actor_after),first_related_change=cutoff,possible_before_change=int(ordinary and actor_after and (cutoff is None or later_bodies<cutoff)),potential_changes='|'.join(str(x)+'@'+str(t)for t,x in sorted(effect)),insurance_pct=side['insurance_pct'],spent=side['spent'],combat_credit=actor.get('combat_kill_credit',''),created=actor.get('created',''),lost=actor.get('lost',''),ticks=side['ticks'],result=side['outcome'])
  by[act].append(rec);evidence.append(rec)
  if own and (ordinary or physical):controls[uid,seat].append(rec)
 checks=[]
 for (uid,seat),cc in controls.items():
  dic={z['id']:z for z in cc}
  for mod,z in dic.items():
   if z['route']!='upgrade' or mod not in links:continue
   when=z['ready_after_queue'] if z['ordered'] else z['placed']
   for u in links[mod]&dic.keys():
    other=dic[u];tm=other['ready_after_queue'] if other['ordered'] else other['placed']
    checks.append(dict(uid=uid,seat=seat,faction=z['faction'],opponent=z['opponent'],map=z['map'],research=mod,research_tick=when,consumer=u,consumer_tick=tm,order='choice before unit' if when<tm else 'unit already signaled',relevant_types='|'.join(sorted(types[mod])),scope='same-seat coincidence only'))
 listing=[]
 for k,r in sorted(roster.items()):
  xx=by[k];use=[z for z in xx if z['ordered']or z['placed_in_faction']]
  roster_item=dict(id=k,kind=r['unit_count_scope'],route=r['test_route'],job=r['job'],price=r['cost'],access=r['acquisition'],factions=r['factions'],possible_consumers=len(links[k]),possible_related=len(groups[k]),presence=len({z['uid']for z in xx}),ordered_or_placed=len({z['uid']for z in use}),own_placements=sum(z['placed_in_faction']for z in xx),early_ready=sum(z['ready_before_queue']for z in xx),recovered_later=sum(1 for z in xx if z['own'] and z['source_possible'] and z['ready_before_queue'] and z['ready_after_queue'] is not None),different_maps=len({z['map']for z in use}),opponents=len({z['opponent']for z in use}),possible_stock_observations=sum(z['possible_before_change']for z in use),stock_maps=len({z['map']for z in use if z['possible_before_change']}),stock_opponents=len({z['opponent']for z in use if z['possible_before_change']}),source=r['source'])
  listing.append(roster_item)
 summary={}
 for key in sorted({r['kind'] for r in listing}|{'upgrade'}):
  subset=[r for r in listing if (r['route']=='upgrade' if key=='upgrade'else r['kind']==key)]
  summary[key]=dict(scope=len(subset),any_signal=sum(bool(r['presence'])for r in subset),ordered_or_placed=sum(bool(r['ordered_or_placed'])for r in subset),two_opponents=sum(r['opponents']>=2 for r in subset),two_opponents_and_maps=sum(r['opponents']>=2 and r['different_maps']>=2 for r in subset),above_starts_before_named_modifiers=sum(r['possible_stock_observations']>0 for r in subset),two_opponents_before_named_modifiers=sum(r['stock_opponents']>=2 for r in subset))
 assert input_hash=={s:fh(cd/s)for s in keys}
 dest.mkdir();outputs={}
 for file,table in [('review-signals.csv',listing),('appearances.csv',evidence),('upgrade-overlap.csv',sorted(checks,key=lambda x:(x['research'],x['consumer'],x['uid'],x['seat'])))]:
  outputs[file]=write(dest/file,table)
 proof=dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),seconds=round(time.monotonic()-start,3),source=fh(Path(__file__)),field=field.name,field_sha256=fh(field/'match-index.json'),inputs=input_hash,queue_inputs=raw_hash,seen_seats=len(sides),outputs=outputs,by_scope=summary,choices_with_related_unit=len({r['research']for r in checks}),overlaps=len(checks),limits='Triage only. No creation, spend, activation, ability, effect, damage, rank, retention or price verdict is assigned by this report. Ordered requires own-faction producer eligibility and first readiness after a queue acceptance. Even a later ready event could come from a grant. A placed building is a separate seat placement. Modifier caution uses direct prerequisite strings, including exclusions, and can overstate or miss a real change. Check native rules and original traces before decisions. All fixtures retain their actual bot subsidies. The upgrade row is a subset of other.')
 save(dest/'proof.json',proof)
 print(dest.name,fh(dest/'proof.json'),proof['seconds'],len(checks),proof['choices_with_related_unit'])
 for k,v in summary.items():print(k,*v.values())
if __name__=='__main__':
 assert len(sys.argv)==3 and all(re.fullmatch(r'[a-zA-Z0-9_-]+',z)for z in sys.argv[1:])
 visit(here/sys.argv[1],here/sys.argv[2])
