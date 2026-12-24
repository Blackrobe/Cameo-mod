import pathlib as pl, json, os, zipfile, hashlib, subprocess as sp, re, collections as co,csv,datetime as dt,shutil,sys
p=pl.Path;home=p.home();repos=home/'repo';root=repos/'Cameo-mod';wts=repos/'Cameo-mod-worktrees';eng=repos/'OpenRA';h=home/'BALANCE_LAB';ev=h/'main-integration-20261224-0710';f=ev/'foreman';cd=ev/'combat-coverage';hh=ev/'harness';eco=ev/'economy';defe=ev/'defenses'
def git(d,*args,bin=False):
 r=sp.check_output(['git','-c','core.safecrlf=false','-C',str(d),*args]); return r if bin else r.decode('utf-8').strip('\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def state(d):return {s[3:]:s[:2] for s in git(d,'status','--porcelain=v1','--untracked-files=all','-z').split('\0') if s}
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 with z.open('x',encoding='utf-8')as oo:json.dump(x,oo,indent=2)
 assert read(z)==x
 return dig(z)
def snapshot(name):
 folder=f/name;d=read(folder/'proof.json')
 for u in ('rounds','pairs'):assert d[u]==dig(folder/(u+'.csv'))
 return rows(folder/'pairs.csv')
def issue_record(seq,what,proofname,payload,items):
 out=f/proofname
 at=dt.datetime.now(dt.timezone.utc).isoformat()
 body=dict(at=at,**payload)
 encoded=json.loads(json.dumps(body))
 sign=write_one(out,encoded);records=[]
 for roster_kind,actor,status,conditions in items:
  assert status in ('role','technical','integrated','open') and actor==actor.lower()and conditions.strip()and actor in scope_rows
  records.append(dict(id=actor,kind=roster_kind,state=status,asof=at,proof=out.relative_to(ev).as_posix(),sha256=sign,open=conditions))
 new=f/'verified'/('%04d-%s.json'%(seq,what))
 print(out.name,sign,new.name,write_one(new,{'items':records}))
scope_rows={r['actor_id']:r for r in rows(ev/'roster-start-d3b167a46a47.csv')}

import statistics as st,itertools,time
def when(s):return dt.datetime.fromisoformat(s).timestamp()
def summary(v):
 v=sorted(v)
 if not v:return dict(n=0)
 return dict(n=len(v),total=round(sum(v),2),median=round(st.median(v),2),min=round(min(v),2),max=round(max(v),2))
def journal(file,doc):
 with file.open('x',encoding='utf-8',newline='') as o:
  w=csv.DictWriter(o,fieldnames=list(doc[0]));w.writeheader();w.writerows(doc)
 return dig(file)
tag,outname=sys.argv[1:];assert all(re.fullmatch('[a-z0-9-]+',k)for k in [tag,outname])
tiny=time.perf_counter()
base=f/tag; cw=f/('crosswalk'+tag); rt=f/('routes'+tag); dest=f/outname;assert not dest.exists()
frozen=read(base/'summary.json');t0=when(frozen['since']);t1=when(frozen['until']);hrs=(t1-t0)/3600
bank=read(cw/'proof.json');check=read(base/'utilization.json');clock=read(base/'rate-projections.json')
assert check['summary']==dig(base/'summary.json')and check['projections']==dig(base/'rate-projections.json')
for k,v in bank['files'].items():assert dig(cw/k)==v
evid=co.defaultdict(list);order={'open':0,'role':1,'technical':2,'integrated':3,'accepted':4};decisions=bank['decisions']
for k,sig in decisions.items():
 receipt=f/'verified'/(k+'.json');assert dig(receipt)==sig
 for x in read(receipt)['items']:
  if x['kind']!='primary_combat':continue
  assert dig(ev/x['proof'])==x['sha256']
  evid[x['id']].append((when(x['asof']),x['state']))
leader={k:max(v)[1]for k,v in evid.items()}
subjects={};encounters={}
for x in rows(base/'seen.csv'):
 if x['source']!='harness' or x['purpose']in ('repeat control','diagnostic')or scope_rows.get(x['subject'],{}).get('class')!='combat':continue
 subjects.setdefault(x['subject'],set()).add(x['path']);encounters.setdefault(x['path'],set()).add(x['subject'])
assert len(subjects)==frozen['distinct_nonpilot_subjects']
trials=read(base/'trials.json');runs={x['path']:x for x in trials}
times={k:min(when(runs[x]['end_utc'])for x in q)for k,q in subjects.items()}
levels=['role','technical','integrated']
delays={key:[]for key in levels};steps=co.Counter();stages={}
for k in subjects:
 E=sorted(evid[k]);cursor=times[k];results={}
 for stg in levels:
  hit=[t for t,s in E if order[s]>=order[stg]]
  if not hit:continue
  lag=(min(hit)-cursor)/60
  if lag>=0:delays[stg].append(lag)
  cursor=min(hit);results[stg]=round(lag,2)
 stages[k]=dict(current=leader.get(k,'open'),minutes=results);steps[leader.get(k,'open')]+=1
collected=co.Counter();w3arms={};validations=[]
for name,sha0 in bank['arms'].items():
 z=f/name/'proof.json';assert dig(z)==sha0
 q=read(z);path0=q['pack']['path'];row=runs[path0];pr=when(q['asof'])-when(row['end_utc'])
 if pr>0:validations.append(pr/60)
 m=re.fullmatch(r'w3-([0-9]+)',name)
 if m:
  part=int(m[1]);w3arms[part]=dict(source=name,ids=encounters.get(path0,set()),path=path0,elapsed=float(row['seconds']),a=when(row['start_utc']),b=when(row['end_utc']),turnaround=pr)
def block(first,last):
 bunch=[w3arms[j] for j in range(first,last+1)]
 window=bunch[-1]['b']-bunch[0]['a'];secs=sum(z['elapsed']for z in bunch);people=set.union(*(t['ids']for t in bunch));games=sum(runs[r['path']]['rounds']for r in bunch)
 overlap=sum(max(0,min(bunch[-1]['b'],when(r['end_utc']))-max(bunch[0]['a'],when(r['start_utc'])))for r in trials if r['owner']=='harness'and r['path']not in {x['path']for x in bunch})
 return dict(actors=len(people),starts=games,seconds=round(window,1),completed=round(secs,1),other_harness_runs=round(overlap,1),starts_per_hour=round(games*3600/window,1),setup_gaps=[round(r['a']-l['b'],1)for l,r in zip(bunch,bunch[1:])],delivery_lag_minutes=summary([x['turnaround']/60 for x in bunch]))
blocks={k:block(*v) for k,v in [('initial',(1,3)),('prebuffer',(7,11)),('buffered',(14,18))]}
seen={};repeated=[];table=rows(cw/'questions.csv');frames={}
for m in table:
 if m['pack']not in frames:
  file=f/m['pack']/'proof.json';pr=read(file);frames[m['pack']]=(when(runs[pr['pack']['path']]['start_utc']),pr['pack']['seconds'],pr['pack']['n'])
def code(m):
 return tuple(m[t]for t in ('build','who','against','orders','spend','opposing'))
def result(m):return tuple(int(m[x])for x in ['won','lost','timed','both'])
for r in sorted(table,key=lambda r:(frames[r['pack']][0],int(r['first']))):
 sig=code(r)
 if sig in seen:
  old=seen[sig];l=result(old);w=result(r)
  rs=dict(build=r['build'],actor=r['who'],target=r['against'],orders=r['orders'],spend=r['spend'],opposing=r['opposing'],first_pack=old['pack'],repeat_pack=r['pack'],first_seed=old['seed'],repeat_seed=r['seed'],first='-'.join(map(str,l)),repeat='-'.join(map(str,w)),same_outcomes=l==w,clean_both_same=l==w and max(w[:2])==4,role_same=r['role']==old['role'],label=r['role'],prorated_seconds=round(4*frames[r['pack']][1]/frames[r['pack']][2],3))
  repeated.append(rs)
 seen[sig]=r
total_slots=frozen['slot_seconds']['capacity'];total_harness=frozen['observed_driver_lower_bounds']['harness']['observed_seconds']
counted=['won','lost','timed','both']
dupe=dict(questions=len(table),signatures=len(seen),excess=len(repeated),different_seed=sum(v['first_seed']!=v['repeat_seed']for v in repeated),changed_counts=sum(not v['same_outcomes']for v in repeated),clean_same=sum(v['clean_both_same']for v in repeated),stable_prorated_seconds=round(sum(x['prorated_seconds']for x in repeated if x['clean_both_same']),2),all_prorated_seconds=round(sum(x['prorated_seconds']for x in repeated),2),exact_controls=sum(t['repeat_rounds']for t in trials),control_seconds=round(sum(t['seconds']for t in trials if t['phase']=='repeat control'),2),note='Build, ordered actors and spend, orders held equal. Outcomes compare four-start totals, not per-seed, first-hit or margin parity. Cross-pack layout, seed, intervention controls and exposures may differ. Pro-rated time includes fixed costs and overstates savings from dropping only a few cases. Controls are not all dispensable.')
active=check['interval'];rat=clock['categories']['primary_combat']['integrated']
capacity={}
for label,win in [('gross','all'),('interval','since')]:
 owner=check[label]['owners']['harness'];k=owner['observed_pct']/100
 capacity[win]={}
 for use in [k,.7,.8,1.]:
  speed=use/k;pace=speed*rat[win]['rate']
  capacity[win][str(use)]=dict(factor=round(speed,3),throughput=round(pace,3),combat_days=round(rat[win]['remaining']/pace/24,2))
review={t:summary(q)for t,q in delays.items()}
aging_open=summary([(t1-times[k])/60 for k in subjects if leader.get(k,'open')=='open'])
assert sum(1 for x in subjects if order[leader.get(x,'open')]>=3)==rat['all']['net']
print('handoff',len(subjects),steps,'minutes',review,'unresolved minutes',aging_open)
print('blocks',blocks);print('repeat',dict((k,v)for k,v in dupe.items()if k!='note'));print('pace',capacity)
dest.mkdir()
output=dict(through=frozen['until'],inputs={k:dig(z)for k,z in dict(check=base/'utilization.json',roster=cw/'proof.json',trials=base/'trials.json',scope=base/'seen.csv',clock=base/'rate-projections.json').items()},exclusive=dict(steps),all=len(subjects),handoff_minutes=review,unresolved_age=aging_open,independent_audit_lag_minutes=summary(validations),blocks=blocks,repeats=dupe,gap_scenarios=capacity,prior=check['prior'],interval=active,drivers=check['gross'],notes='First contact is the first nonpilot subject test in a completed run with eligible input. Delays are elapsed overlapping windows and include technical work, score, other tasks and waiting. These are not worker CPU, nor proof all open decisions are close. Filling gaps alone is a what-if, holding decision yield constant; it is not a projection for the whole game. Clock records remain authoritative.',repeat_table=journal(dest/'repeated.csv',repeated),first_contact=write_one(dest/'decisions.json',stages),seconds=round(time.perf_counter()-tiny,3))
print(write_one(dest/'results.json',output))
