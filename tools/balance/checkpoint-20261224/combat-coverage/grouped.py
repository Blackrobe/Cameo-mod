"""Replay native proof, group matched trials, preserve a row for every attempt.
This accepts proof, not unit balance. Only a reviewed, named scope may close a decision.
"""
from role_pairs import *
import locked_proof as lp
from datetime import datetime,timezone
from pathlib import Path
from itertools import groupby
from functools import lru_cache
R=lp.H
G=D/'native'
DLL='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'
REVISIONS={'60346f3b0002576c':'base','d9bca9e2fa09800d':'base','bea1d2d0feb714a6':'army-01','252764c66189166b':'army-01','4f13ecc86dfd677d':'army-02'}
def rawsha(b):return hashlib.sha256(b).hexdigest()
def strict(p,b):
 assert p.resolve().is_relative_to(D)
 p.parent.mkdir(exist_ok=True,parents=True)
 if p.exists():assert p.read_bytes()==b,p
 else:
  with p.open('xb')as f:f.write(b)
def jload(p):return json.loads(p.read_bytes())
def jsonb(x):return (json.dumps(x,indent=1,sort_keys=True,ensure_ascii=False)+'\n').encode()
def now():return datetime.now(timezone.utc).isoformat()
def uint(n):return int(num(n))
def actor_delta(n,revision):
 if n=='army_machinegunner'and revision in ('army-01','army-02'):return 36000,'Plate',560
 return uint(field(A[n],'Health','HP')),field(A[n],'Armor','Type'),price(n)
def tally(x,key='hp_pct',pred=lambda r:True):
 v=[r[key]for r in x if pred(r)]
 return (min(v),round(statistics.median(v),3),max(v))if v else ('','','')
def samples(x,key):return ','.join(str(v[key])for v in x)
def source(r):return '../'+r['map']+'/actor_receipts.json'
def namekey(r):return (r['actor_id'],r['opponent'],r['role'])
def key(r):return (*namekey(r),r['count'],r['enemy_count'],r['gap'],r['orientation'],r['seed'],r['owner'],r['opponent_owner'])
def by(rows,k):
 collect=collections.defaultdict(list)
 for row in rows:collect[k(row)].append(row)
 return collect
def test_native(run,plan,want):
 setup=jload(run/'setup.json')
 if lp.ab.read_plan(plan)[0]['batches'][setup['batch']].get('mixed'):
  from mixed_proof import native_mixed
  rows=native_mixed(run,plan)
  assert rows and len(rows)<=144
 else:
  rows=lp.native(run,plan)
  assert rows and len(rows)<=48
 return verify_rows(rows,setup,run,want)
def verify_rows(rows,setup,run,want):
 first=rows[0]
 assert first['dll_hash']==DLL
 assert REVISIONS[first['rules_hash']]==want
 assert setup['rooms']==1
 for x in rows:
  left,right=x['actor_id'],x['opponent']
  h,armor,cost=actor_delta(left,want);eh,earmor,ecost=actor_delta(right,want)
  assert x['unit_hp']==h and x['unit_enemy_hp']==eh,(left,right,'HP')
  assert x['cost']==cost and x['enemy_cost']==ecost,(left,right,'cost')
  assert 1<=x['count']<=min(16,limit(left)) and 1<=x['enemy_count']<=min(16,limit(right)),(left,right,'cap')
  spent=cost*x['count'];other=ecost*x['enemy_count']
  assert min(spent,other)>0 and 20*abs(spent-other)<=min(spent,other),(left,right,'budget')
  assert x['owner']in fits(left) and x['opponent_owner']in fits(right),(left,right,'eligibility')
  assert x['gap']in (4,12) and x['orientation']in (-1,1)
  assert 0<=x['hp']<=x['survived']*h and 0<=x['enemy_hp']<=x['enemy_survived']*eh,(left,right,'hp bound')
  for a,b in [('first_hurt','first_loss'),('enemy_first_hurt','enemy_first_loss')]:
   assert x[b]<0 or 0<=x[a]<=x[b]
  x.update(revision=want,subject_armor=armor,opponent_armor=earmor,credits=spent,enemy_credits=other,
           creation_check='owned_full_health',setup_sha256=lp.hashfile(run/'setup.json'),plan_sha256=setup['plan_sha256'],
           receipt_sha256=lp.hashfile(run/'receipt.json'),source=x.get('source',source(x)))
 for k,v in by(rows,namekey).items():
  if k[-1]=='control':continue
  assert sorted((r['gap'],r['orientation'])for r in v)==[(4,-1),(4,1),(12,-1),(12,1)],(k,len(v))
  assert len({(r['count'],r['enemy_count'])for r in v})==1
 return rows
def group(rows):
 assert rows
 rows=sorted(rows,key=lambda r:(r['gap'],-r['orientation']))
 x=rows[0];a,b,c=namekey(x)
 assert all((r['map'],namekey(r))==(x['map'],namekey(x))for r in rows)
 w=[r for r in rows if r['outcome']=='won'];l=[r for r in rows if r['outcome']=='lost']
 times=[r for r in rows if r['outcome']=='timeout'];mutual=len(rows)-len(w)-len(l)-len(times)
 lo,med,hi=tally(w);el,em,eh=tally(l,'enemy_hp_pct')
 no_enemy_hits=sum(r['enemy_first_hurt']<0 for r in rows)
 no_subject_hits=sum(r['first_hurt']<0 for r in rows)
 if c=='control':flag='control'
 elif times:flag='stall_no_damage' if no_enemy_hits==no_subject_hits==len(rows) else 'time_limit'
 elif mutual:flag='mutual'
 elif c=='intended':
  if len(w)!=len(rows):flag='intended_loss'
  elif lo<30:flag='thin_primary_margin'
  elif not harms(b,a):flag='no_return_fire_review'
  else:flag='intended_met'
 elif c=='counter':
  if len(l)!=len(rows):flag='counter_leak'
  elif el<20:flag='thin_counter_margin'
  else:flag='counter_met'
 else:flag='peer_observation'
 return dict(actor_id=a,opponent=b,role=c,revision=x['revision'],owner=x['owner'],opponent_owner=x['opponent_owner'],unit_price=x['cost'],enemy_price=x['enemy_cost'],count=x['count'],enemy_count=x['enemy_count'],spend=x['credits'],enemy_spend=x['enemy_credits'],gap_pct=x['spend_gap_pct'],category=x.get('category',''),cases=len(rows),wins=len(w),losses=len(l),draws=mutual,timeouts=len(times),own_min_win_pct=lo,own_median_win_pct=med,own_max_win_pct=hi,enemy_min_win_pct=el,enemy_median_win_pct=em,enemy_max_win_pct=eh,first_in=samples(rows,'first_hurt'),first_out=samples(rows,'enemy_first_hurt'),first_own_death=samples(rows,'first_loss'),first_enemy_death=samples(rows,'enemy_first_loss'),ticks=samples(rows,'ticks'),min_ticks=min(r['ticks']for r in rows),max_ticks=max(r['ticks']for r in rows),rounds=samples(rows,'round'),no_dmg_received=no_subject_hits,no_dmg_dealt=no_enemy_hits,review=flag,seed=x['seed'],rules_hash=x['rules_hash'],raw_sha256=x['raw_sha256'],evidence=x['source'])
def encode_all(data):
 fields=list(dict.fromkeys(k for x in data for k in x))
 return encode([{k:x.get(k,'')for k in fields}for x in data])
def bundle(tag,batches,matched=False):
 assert re.fullmatch(r'[a-z0-9-]+',tag)
 runs=[]
 for run,plan,want in batches:
  runs.extend(test_native(run,plan,want))
 return seal(tag,runs,matched)
def seal(tag,runs,matched=False):
 assert re.fullmatch(r'[a-z0-9-]+',tag)
 assert runs and len({(x['map'],x['round'])for x in runs})==len(runs)
 assert len({(x['revision'],key(x))for x in runs})==len(runs)
 if matched:
  for k,matched_rows in by(runs,key).items():
   assert len(matched_rows)==2 and len({x['revision']for x in matched_rows})==2,k
 stats=[group(g)for g in by(runs,lambda x:(x['map'],namekey(x))).values()]
 out=G/tag
 strict(out/'rounds.csv',encode_all(runs));strict(out/'pairs.csv',encode_all(stats))
 index=dict(rounds=len(runs),pairs=len(stats),matched=matched,actors=sorted({x['actor_id']for x in runs if x['role']!='control'}),revisions=sorted({r['revision']for r in runs}),hashes={f:lp.hashfile(out/f)for f in ['rounds.csv','pairs.csv']},sources=[{'path':a['source'],'receipt_sha256':a['receipt_sha256'],'sha256':a['raw_sha256'],'setup_sha256':a['setup_sha256'],'lua_sha256':a['lua_log'],'plan':a['plan'],'plan_sha256':a['plan_sha256'],'seed':a['seed'],'revision':a['revision'],'rules_hash':a['rules_hash'],'dll_hash':a['dll_hash'],'count':len(v)}for v in by(runs,lambda r:r['map']).values()for a in v[:1]])
 strict(out/'index.json',jsonb(index))
 print(tag,len(runs),len(stats),index['actors'][:10])
 return stats
def army():
 for domain,src,inds in [('owner','army-locked-compare',[None]),('full','army-more-locked-v2',[0]),('lean','army-more-locked-lean-v2',range(5))]:
  for i in inds:
   g=[(R/src/(side if i==None else f'{side}-batch-{i:02}'),R/('locked-'if i==None else 'more-v2-')/(side+'-plan'),rev)for side,rev in (('baseline','base'),('candidate','army-01'))]
   g=[(run,p0.parent.with_name(p0.parent.name+p0.name),rev)for run,p0,rev in g]
   if all((p/'actor_receipts.json').is_file()for p,_,_ in g):bundle('army-'+domain+(''if i==None else f'-{i:02}'),g,True)
if __name__=='__main__':army()
