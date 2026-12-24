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

ids=['04','05','06'];bound={};pack={};metric={};summary={};checks={}
for k in ids:
 fld=f/('compact'+k);r=read(fld/'proof.json');assert r['seed']==880918
 snapshot(fld.name);lookup=ev/r['pack']['path']
 s=next(lookup.glob('games/**/Logs/lua.log'))
 assert dig(s)==r['log']
 lines=s.read_text(encoding='utf-8-sig').splitlines()
 init={};last={}
 for line in lines:
  if line.startswith(('BATCH_INIT ','BATCH_END ')):
   a,rest=line.split(' ',1);n,*v=map(int,rest.split(','));target=init if a=='BATCH_INIT' else last;assert n not in target;target[n]=v
 assert set(range(1,69))==set(init)==set(last)
 raw={int(x['round']):x for x in rows(fld/'rounds.csv')};assert set(raw)==set(last)
 data={};groups=co.defaultdict(list)
 for n,row in raw.items():
  a,b,t,u,v=last[n][:5];assert a==int(row['ticks'])
  assert 0<=t<=init[n][1]and 0<=v<=init[n][3]
  ident=row['actor_id'];opp=row['opponent'];key='other'
  if opp=='ts_gdi_wolverine':key='wolverine_defending'
  if opp=='td_gdi_battletank' and ident!='army_bazooka':key='heavy_defending'
  data[n]=dict(who=ident,target=opp,outcome=row['outcome'],ticks=a,cost=[int(row['spend']),int(row['opponent_spend'])],gap=int(row['gap']),orientation=int(row['orientation']),init=init[n],end=last[n],a=round(100*t/init[n][1],4),b=round(100*v/init[n][3],4))
  groups[key].append(n)
 if k!='04':
  assert all(pack['04'][z]==r[z]for z in ['map','fixtures','questions','plan','engine','seed'])
  assert groups==metric['04']
  assert all(all(data[n][field]==bound['04'][n][field]for field in ('who','target','cost','gap','orientation','init'))for n in raw)
 summary[k]={}
 for key,nn in groups.items():
  arr=[data[i]for i in nn];scope=dict(co.Counter(x['outcome']for x in arr))
  summary[k][key]=dict(attacker=scope,win_min_hp=min((x['b']for x in arr if x['outcome']=='lost'),default=None),timeout_end=[[x['who'],x['a'],x['b']] for x in arr if x['outcome']=='timeout'])
  print(k,key,scope,summary[k][key]['win_min_hp'])
 bound[k]=data;pack[k]=r;metric[k]=groups
 checks[k]=dig(fld/'proof.json')
for u,v in [('04','05'),('05','06')]:
 changed=[i for i in range(1,69)if bound[u][i]!=bound[v][i]];flips=[i for i in changed if bound[u][i]['outcome']!=bound[v][i]['outcome']]
 print(u,v,'drift',min(changed),len(changed),'first_flip',min(flips),len(flips),[(n,bound[u][n]['who'],bound[u][n]['target'])for n in flips if n not in metric[u]['heavy_defending']+metric[u]['wolverine_defending']])
ts=summary['05']['heavy_defending']['timeout_end'];print('timeouts',min(x[1] for x in ts),max(x[1] for x in ts),min(x[2]for x in ts),max(x[2]for x in ts))
payload=dict(proofs=checks,groups=summary,rounds=bound,indices=metric['04'],time=dt.datetime.now(dt.timezone.utc).isoformat(),limits='04–05 adds a Heavy reduction. 05–06 adds the Wolverine Flak change. Shared generator sequence diverges after the first interaction. No new combination in stock 04 or unmodified rifle pressure settings. Do not combine different armor fields or weights from these runs into a verified release balance.')
print(write_one(f/'compact-04-06-checked.json',json.loads(json.dumps(payload))))
