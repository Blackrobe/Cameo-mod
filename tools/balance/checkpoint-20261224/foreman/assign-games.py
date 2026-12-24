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

"""Minimize additional openings to see every faction on both terrain layouts and vs two distinct rivals.
Use actual acquisitions to prefer games likely to exercise plausible matchups, with holds for unavailable economies."""
import itertools,statistics as st,time,warnings
for lib in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[lib]='1'
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
stamp,dest,first,committed=sys.argv[1:];first=int(first)
assert re.fullmatch('[0-9]+',stamp)and re.fullmatch('[a-z0-9-]+',dest)
started=time.perf_counter();out=f/dest;existing=f/('field'+stamp);routes=f/('routes'+stamp);base=f/('crosswalk'+stamp);fp=read(routes/'proof.json')
for k,h0 in fp['outputs'].items():assert dig(routes/k)==h0
assert dig(base/'questions.csv')==read(base/'proof.json')['files']['questions.csv']
dep=[existing/'sides.csv',routes/'review-signals.csv',routes/'appearances.csv',base/'questions.csv',f/stamp/'games.json']
T=sorted({t for u in scope_rows.values() for t in u['factions'].split('|')if t});assert len(T)==33
openings=rows(dep[0]);real=co.defaultdict(set);maps=co.defaultdict(set);otherpart=co.defaultdict(set);sighted=co.defaultdict(set);jobs=co.defaultdict(set)
names={'A Nuclear Winter':'_ra_a-nuclear-winter.oramap','Border Duel':'Border Duel.oramap'}
def add(u,v,m):
 assert v in T and u in T and m in names
 if u!=v:real[u].add(v);maps[u].add(m)
for x in openings:add(x['faction'],x['opponent'],x['map'])
def enough(i):return len(real[i])>=2 and len(maps[i])>=2
before={i:dict(opponents=sorted(real[i]),maps=sorted(maps[i]))for i in T}
credited=sum(enough(i)for i in T)
some=[]
if committed!='none':
 assert re.fullmatch('[A-Za-z0-9-]+',committed)
 z=eco/committed/'launch-manifest.json';a=read(z);fixed=a['map_pairs'];some=[dict(faction=t['faction'],opponent=t['opponent'],map=t['map'],seed=t['seed'])for t in fixed]
 for x in fixed:
  k,=[n for n,w in names.items()if x['map']==w]
  add(x['faction'],x['opponent'],k);add(x['opponent'],x['faction'],k)
for row in rows(dep[2]):
 if row['scope']!='primary_combat' or row['own']not in ('True','1') or row['ordered']not in ('True','1'):continue
 i=row['faction'];sighted[i].add(row['id']);jobs[i].add(scope_rows[row['id']]['job'])
allpairs={(x['who'],x['against']) for x in rows(dep[3])if x['role']in ('counter','intended')}
priority={r['id']for z in sorted((f/'verified').glob('*.json'))for r in read(z)['items'] if r['kind']=='primary_combat'and r['state']in('role','technical')}
def link(a,b):
 return sorted((k+'>'+m) for k,m in allpairs if k in sighted[a]and m in sighted[b])
def optimize(suitable):
 opts=[]
 for a,b in itertools.combinations(suitable,2):
  if a in real[b]:continue
  edges=link(a,b)+link(b,a);hits=len((sighted[a]|sighted[b])&priority)
  for m in names:
   if all(m in maps[t]and len(real[t])>=2 for t in (a,b)):continue
   if all(enough(t)for t in (a,b)):continue
   new=sum(m not in maps[t]for t in (a,b));opp=sum(len(real[t])<2 for t in (a,b))
   score=round((min(24,len(edges))*2+hits+len(jobs[a]^jobs[b])+new*2+opp)/100,3)
   opts.append(dict(a=a,b=b,map=m,links=edges,history_hits=hits,score=score,net=new+opp))
 if not opts:return []
 rows0=[];lo=[];hi=[]
 for k in suitable:
  if len(real[k])<2:
   rows0.append([int(k in (v['a'],v['b'])) for v in opts]);lo.append(2-len(real[k]));hi.append(3)
  for m in names:
   if m not in maps[k]:
    rows0.append([int(k in (v['a'],v['b']) and m==v['map'])for v in opts]);lo.append(1);hi.append(3)
 # Need two different rivals. Each candidate is a new matchup. No pair across two maps counts twice.
 for a,b in itertools.combinations([k for k in suitable if len(real[k])==0],2):
  v=[int((a,b)==(x['a'],x['b']))for x in opts]
  if sum(v)>1:rows0.append(v);lo.append(0);hi.append(1)
 L=np.array(rows0,dtype=float);ref=np.array([1000-x['score'] for x in opts])
 with warnings.catch_warnings():
  warnings.simplefilter('ignore',RuntimeWarning)
  opt=milp(ref,integrality=np.ones(len(opts)),bounds=Bounds(0,1),constraints=LinearConstraint(L,lo,hi),options={'threads':1,'time_limit':10,'mip_rel_gap':0})
 assert opt.success,opt.message
 chosen=[x for x,j in zip(opts,opt.x)if j>.5]
 assert len({(x['a'],x['b'])for x in chosen})==len(chosen)
 for a in suitable:
  neighbors=real[a]|{(v['a']if v['b']==a else v['b'])for v in chosen if a in (v['a'],v['b'])}
  fields=maps[a]|{v['map']for v in chosen if a in (v['a'],v['b'])}
  assert len(neighbors)>=2 and fields==set(names)
 return sorted(chosen,key=lambda x:(-x['net'],-x['score'],x['a'],x['b']))
blocked={k for k in T if not before[k]['opponents']};a=optimize([t for t in T if t not in blocked]);b=optimize(T)
games=[x for x in read(dep[4])if x['classification']=='decisive'];wall=[x['seconds']for x in games]
def package(items):
 info=[]
 for i,q in enumerate(items):
  seed=2026122400+first+2*i
  info.append(dict(first=first+i*2,seed=seed,a=q['a'],b=q['b'],map=q['map'],fresh=q['net'],linked_questions=len(q['links']),historical_overlap=q['history_hits'],examples='|'.join(q['links'][:12]),cli=','.join([q['a'],q['b'],names[q['map']],str(seed),'both'])))
 return info
out.mkdir(exist_ok=True);assert not list(out.iterdir())
memo=dict(sources={z.relative_to(ev).as_posix():dig(z)for z in dep},captured=before,already_observed=credited,scheduled_uncredited=some,hold=sorted(blocked),conditional_after_scheduled=sum(enough(k)for k in T),directed_edges=len(allpairs),min_if_all_accessible=len(b),min_for_working_economies=len(a),hours_for_working_at_mean=round(2*len(a)*st.mean(wall)/3600,2),mean_game=round(st.mean(wall),2),all_assuming_access=package(b),ready=package(a),limitations='No approval, launch, causal or credit claim. Coverage constraints are minimal diversity screens. Scheduled pairs conditional on valid play. No same-opponent round-robin. Prior counter signals guide selection. Route exceptions, ship and objective environments, humans, imbalances and final regressions require additional games.')
if a:
 with (out/'ranked.csv').open('x',newline='',encoding='utf8') as fh:
  w=csv.DictWriter(fh,fieldnames=list(memo['ready'][0]));w.writeheader();w.writerows(memo['ready'])
 memo['order']=dig(out/'ranked.csv')
print(write_one(out/'plan.json',memo)[:16],len(T),credited,sorted(blocked),len(a),len(b),memo['hours_for_working_at_mean'],round(time.perf_counter()-started,3))
for v in memo['ready']:print(v['first'],v['a'],v['b'],v['map'][0],v['linked_questions'])
