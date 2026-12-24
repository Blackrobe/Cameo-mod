"""Support review of verified evidence. No win-only classifications and no roster overwrites."""
from grouped import *
import functools
@functools.lru_cache(None)
def read_bundle(tag):
 p=G/tag;index=jload(p/'index.json')
 for f,h in index['hashes'].items():assert lp.hashfile(p/f)==h
 for item in index['sources']:assert lp.hashfile(D/item['path'])==item['sha256']
 rows=readcsv(p/'pairs.csv')
 assert sum(int(x['cases'])for x in rows)==index['rounds']
 return rows
def select(tags,n,revision=None):
 return [dict(x,group_id=t)for t in tags for x in read_bundle(t)if x['actor_id']==n and x['role']!='control' and (not revision or x['revision']==revision)]
def summarize(v):
 out=[]
 for x in v:
  words=[x['opponent']+' '+x['wins']+'/'+x['cases']]
  if int(x['timeouts']):words.append(x['timeouts']+' timed out')
  if x['own_min_win_pct']:words.append('own min '+x['own_min_win_pct']+'%')
  if x['enemy_min_win_pct']:words.append('enemy min '+x['enemy_min_win_pct']+'%')
  out.append(', '.join(words))
 return '|'.join(out)
def write_event(n,seq,data,prior=None):
 assert n in eligible and data['decision']in ('retain','change','unresolved')
 f=D/'decisions'/f'{n}-{seq:03}.json'
 ev=dict(data)
 if prior is not None:
  old=jload(D/'decisions'/f'{n}-{prior:03}.json')
  assert old['actor_id']==n and prior<seq
  ev['supersedes']=old['event']
 if f.exists():ev['at_utc']=jload(f)['at_utc']
 else:ev['at_utc']=now()
 ev.update(event=f.stem,actor_id=n)
 assert all(ev.get(k) for k in ('technical_scope','reason','stage','proof','blocker','retest','risks','price_basis','integration','owner_acceptance'))
 if ev['scope_verification']=='native_verified':
  assert ev['owner_proof']=='confirmed'and ev['primary_cases']>0 and ev['counter_cases']>0
  assert ev['case_count']>=ev['primary_cases']+ev['counter_cases']
  assert ev['decision']in ('retain','change')
 for part in ev['proof'].split('|'):
  assert (D/part.split('#')[0]).is_file(),part
 strict(f,jsonb(ev));print(ev['event'],data['decision'],ev['scope_verification'],ev.get('case_count',''))
 return ev
def draft(n,rows,other,peers,extra_proof=()):
 assert rows and len({(x['opponent'],x['role'])for x in rows})==len(rows)
 assert all(x['actor_id']==n and int(x['cases'])==4 for x in rows)
 assert all(fits(n) and q in eligible and q!=n for q in peers)
 tags=sorted({x['group_id']for x in rows+other})
 proof=[f'native/{tag}/pairs.csv#actor_id={n}'for tag in tags]+[f'native/{tag}/index.json'for tag in tags]+list(extra_proof)
 ph=rawsha(jsonb({s:lp.hashfile(D/s.split('#')[0])for s in proof}))
 def obj(role):return many(x['opponent']for x in rows if x['role']==role)
 def cnt(role):return sum(int(x['cases']) for x in rows if x['role']==role)
 z=dict(case_count=sum(int(x['cases'])for x in rows),primary_cases=cnt('intended'),counter_cases=cnt('counter'),peer_cases=cnt('peer'),comparison_cases=sum(int(x['cases'])for x in other),credit_validation='Both player factions asserted. Starting HP, altitude, orders, two cleanup samples, stated seed, costs, caps and <=5% lower-spend gap checked for each round.',decision='unresolved',evidence_hash=ph,integration='pending',measured=summarize(rows),owner_acceptance='pending',owner_proof='confirmed',price=price(n),prior_credit=False,proof=many(proof),same_job_peer=many(peers),scope_verification='native_review',source=A[n].get('__source',''),tested_counters=obj('counter'),tested_intended=obj('intended'),tested_peers=obj('peer'),tested_subject=True,validated_revision=many(x['rules_hash']for x in rows),owner_seat=many(x['owner']for x in rows),acquisition=field(A[n],'Buildable','Queue'),gates=field(A[n],'Buildable','Prerequisites'),measured_control=summarize(other),control_revision=many(x['rules_hash']for x in other))
 if not z['source']:z['source']=next(row['source']for row in readcsv(D/'actors.csv')if row['actor_id']==n)
 return z
