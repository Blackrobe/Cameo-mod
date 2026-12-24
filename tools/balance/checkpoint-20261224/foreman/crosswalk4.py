"""Read-only crosswalk for Foreman review. Explicit upstream decisions are the only source of statuses."""
from pathlib import Path
import csv, hashlib, json, collections as co, sys, re, datetime as dt
here=Path(__file__).resolve().parent
ev=here.parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rows(p):
 with p.open(encoding='utf-8-sig',newline='')as io:return list(csv.DictReader(io))
def dump(p,data):
 assert data
 with p.open('x',encoding='utf-8',newline='') as io:
  tab=csv.DictWriter(io,fieldnames=list(data[0]))
  tab.writeheader();tab.writerows(data)
 return digest(p)
def main(route,folder,maxpack):
 for n in (route,folder):assert re.fullmatch('[a-zA-Z0-9_-]+',n)
 start=dt.datetime.now(dt.timezone.utc)
 dest=here/folder;assert not dest.exists()
 route=here/route
 signal=route/'review-signals.csv'
 focus={r['id']:r for r in rows(signal)}
 base=ev/'roster-start-d3b167a46a47.csv'
 ref={r['actor_id']:r for r in rows(base)}
 assert len(focus)==2205 and set(ref)==set(focus)
 live=ev/'combat-coverage/actors.csv'
 orig=digest(live);led={r['actor_id']:r for r in rows(live)}
 assert len(led)==2205 and set(led)==set(ref) and digest(live)==orig
 for k,r in led.items():
  assert focus[k]['kind']==r['unit_count_scope']and ref[k]['cost']==r['cost']
 signature={'decisions':{},'arms':{},'raw':{'source':digest(signal),'baseline':digest(base),'current':orig,'scope':digest(route/'proof.json')}}
 status={}; records={}
 for p in sorted((here/'verified').glob('*.json')):
  signature['decisions'][p.stem]=digest(p)
  for r in load(p)['items']:
   src=ev/r['proof'];assert src.resolve().is_relative_to(ev)and digest(src)==r['sha256']
   k=r['id']
   if records.get(k,{}).get('asof','') < r['asof']:status[k]=r['state'];records[k]=r
 graph=co.defaultdict(list);counterparts=co.defaultdict(list)
 audit=[];seen=set()
 layers={'army-cabal-trial':('cabal-autotarget-02','736e68b19583aa94',{'cabal_dissolver','cabal_rocketcyborg'}),'dune-candidate':('dune-ixian-01','5a52e590b211eeac',{'ixian_rockettrooper'})}
 transferred=set().union(*(v[-1]for v in layers.values()));signature['transfers']={}
 def group(name):
  w=here/name;pr=load(w/'proof.json')
  if name.startswith('w3-'):assert pr['source']=='wave3-'+name[3:]
  assert digest(w/'rounds.csv')==pr['rounds']and digest(w/'pairs.csv')==pr['pairs']
  # Only evidence used by earlier independent verification. Never remap arms based on actor names.
  if name in layers:
   intake,needed,allowed=layers[name];tag=here/'intake'/intake/'applied.json';applied=load(tag)
   assert pr['rules']==needed and len(applied['paths'])==1 and all(pr['file_delta'][k]==v for k,v in applied['paths'].items())
   signature['transfers'][name]=dict(applied=digest(tag),subjects=sorted(allowed),rule=needed)
  else:assert pr['rules']=='d9bca9e2fa09800d' or (name in ('w3-07','w3-12')and pr['rules']=='4c902589461a0dec') or (name in ('corrino01-extended','w3-13')and pr['rules']=='37089fc4e67837f9')
  signature['arms'][name]=digest(w/'proof.json')
  bundles=co.defaultdict(list)
  for j in rows(w/'rounds.csv'):
   assert j['log_sha256']==pr['log']
   bundles[j['actor_id'],j['opponent'],j['role']].append(j)
  assert len(bundles)==len(rows(w/'pairs.csv'))
  for (k,x,asked),tt in bundles.items():
   if name in layers:
    if k not in allowed:continue
    assert x not in transferred and x.startswith(('td_','ts_','asianalliance_'))
   elif k in transferred or x in transferred:continue
   for j in tt:
    idx=j['log_sha256'],int(j['round']);assert idx not in seen;seen.add(idx)
   assert len(tt)==4 and {(int(r['gap']),int(r['orientation']))for r in tt}=={(4,-1),(4,1),(12,-1),(12,1)}
   costs={(int(i['spend']),int(i['opponent_spend']))for i in tt};assert len(costs)==1
   cost,ocost=costs.pop()
   assert cost>0 and ocost>0 and cost%int(ref[k]['cost'])==0 and ocost%int(ref[x]['cost'])==0
   values=co.Counter(r['outcome']for r in tt)
   margins=[float(r['margin_pct'])for r in tt]
   starts={r.get('subject_stance','Defend')+'/'+r.get('opponent_stance','Defend')for r in tt}
   assert len(starts)==1
   profile=starts.pop()
   observed=dict(pack=name,build=pr['rules'],seed=pr['seed'],first=min(int(j['round'])for j in tt),last=max(int(j['round'])for j in tt),who=k,against=x,role=asked,orders=profile,spend=cost,opposing=ocost,won=values['won'],lost=values['lost'],timed=values['timeout'],both=values['mutual'],least=min(margins),best=max(margins),late_incoming=sum(int(r['first_hit_received'])>=200 for r in tt),delayed_or_absent=sum(not 0<=int(r['first_hit_inflicted'])<200 for r in tt),file=pr['rounds'])
   assert sum(observed[v]for v in ('won','lost','both','timed'))==4
   audit.append(observed)
   graph[k].append(observed);counterparts[x].append(observed)
 for name in list(layers)+['calibration01-baseline','calibration02-baseline','default01-stance','dune-stock','escort01-stock','td02-stock','corrino01-extended','joint02-stock','rifle04-stock']+['w3-%02d'%i for i in range(1,int(maxpack)+1)]:group(name)
 signals=[]
 for k in sorted(focus):
  z=focus[k]
  if z['kind']!='primary_combat':continue
  allj=graph.get(k,[]);outs=counterparts.get(k,[])
  two=[r for r in allj if r['orders']=='AttackAnything/AttackAnything']
  targets=[r for r in two if r['role']=='intended']
  contras=[r for r in two if r['role']=='counter']
  peers=[r for r in two if r['role']=='peer']
  vals=[r['least']for r in targets]
  def codes(items):return '|'.join(sorted(set(t['against']for t in items)))
  positive={t['against']for t in targets if t['won']==4}
  negative={t['against']for t in contras if t['lost']==4}
  bad=[r for r in targets if r['won']<4]
  review=records.get(k,{})
  signals.append(dict(id=k,status=status.get(k,'open'),team=led[k]['decision'],job=led[k]['job'],description=led[k].get('effective_player_description')or led[k]['player_description'],price=led[k]['cost'],gate=led[k]['prerequisites'],field_opponents=z['opponents'],field_maps=z['different_maps'],before_modifiers=z['stock_opponents'],before_maps=z['stock_maps'],primary_questions=len(allj),opposing_questions=len(outs),pursuit_questions=len(two),job_tests=len(targets),clean_targets=len(positive),weakest_win_pct=min(vals) if vals and not bad else '',counter_tests=len(contras),clean_counters=len(negative),price_peers=len({x['against']for x in peers}),targets=codes(targets),counter=codes(contras),peer=codes(peers),failed_targets=codes(bad),mixed_counter=codes([r for r in contras if r['lost']<4]),deferred_duration=sum(x['timed']for x in two),source_arms='|'.join(sorted({x['pack']for x in allj})),reverse_arms='|'.join(sorted({x['pack']for x in outs})),proof=review.get('proof',''),hold=review.get('open','')or led[k]['blocker'],exception=led[k]['role_exception']))
 assert len(signals)==797
 dest.mkdir()
 signature['files']={'questions.csv':dump(dest/'questions.csv',audit),'combat.csv':dump(dest/'combat.csv',signals)}
 signature['statistics']=dict(primary=len(graph),reverse=len(counterparts),total_unique=len(set(graph)|set(counterparts)),rounds=len(seen),groups=len(audit),states=dict(co.Counter(v['status']for v in signals)))
 signature['limits']='Questions are pre-trial hypotheses. A clean set is 4/4 within a named pair. It is not a rating or price. Do not infer a reverse verdict or credit a second opponent. Includes only curated packs, excludes mass predictions, disabled target experiments and all other treatments. CABAL targeting and Ixian HP trials include only the transferred actors versus unaffected controls. Replaced their prior questions in either orientation. Never apply these results to stock units lacking those changes. W3-07 used a verified crash fix and Corrino extension used isolated blade repairs. Unassisted, manual, upgrade, gate, armor and access checks remain distinct. Field counts are scheduling signals.'
 signature['checked_at']=start.isoformat()
 with (dest/'proof.json').open('x') as io:json.dump(signature,io,indent=2)
 print(dest.name,digest(dest/'proof.json'),signature['statistics'])
 assert len(graph)==len({q['who']for q in audit}) and len(counterparts)==len({q['against']for q in audit})
 print('Priority review',[(s['id'],s['status'],s['clean_targets'],s['clean_counters'],s['failed_targets'])for s in signals if s['clean_targets']>=2 and s['clean_counters']>=1 and s['status']=='open'and not s['failed_targets']][:28])
if __name__=='__main__':main(*sys.argv[1:])
