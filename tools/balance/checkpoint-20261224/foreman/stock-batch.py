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

# Independently validate stock batches. Reuse only completed evidence with exact immutable inputs.
import time,functools,copy
begin=time.monotonic()
assert __debug__
files={'curated24.py':'d1c34ddc44d15f54feebd8a4a1134b2255ee9ecd07e41826c8f9329a4e70ebda','review_receipts10.py':'09287545058497f4c52d31cb66f3b300bc3eb0d2259822f951ea9fba4aedc31e','review_receipts11.py':'6d8c1b49d3588de3501863f027f22b1c3c32111e86710c6c6fa4e7b6c45a422c'}
assert all(dig(f/n)==v for n,v in files.items())
numbers=[int(i)for i in sys.argv[1:]];sys.argv=['stock','external']
import curated24 as cu
stock='d9bca9e2fa09800d'
dll='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'
inspect=cu.inspect
cu.inspect=functools.lru_cache(maxsize=1)(inspect)
def strict_pair(v,ex):
 a,b=v['actor_id'],v['opponent']
 assert (a,b,v['role']) in ex and v['subject_stance']==v['opponent_stance']=='AttackAnything'
 assert v['orientation'] in (-1,1) and v['gap'] in (4,12)
 for k,l,o in [(a,'',0),(b,'enemy_',1)]:
  s=scope_rows[k]; assert v['owner_factions'][o] in s['factions'].split('|'),(k,v['owner_factions'],s['factions'])
  if k=='light_inf':assert v['owner_factions'][o]=='atreides'
  assert v[l+'cost']==int(s['cost'])>0 and v[l+'hp']==int(s['hp'])>0
  assert 0<v[l+'count']<=min(int(s['build_limit'] or 16) or 16,16)
 va,vb=v['cost']*v['count'],v['enemy_cost']*v['enemy_count']
 assert abs(va-vb)*100<=min(va,vb)*5,(a,b,va,vb)
 assert [va,vb]==[int(ex[(a,b,v['role'])][k+'_spend']) for k in ('subject','opponent')]
def spec(i):
 key=f'wave3-{i:02d}';stage=cd/key;deps=[]
 if 19<=i<=22:
  b=f/'wave19-22-preflight-v2.json';assert dig(b)=='026e7bcbf97a9aa379aa5f4d5e484c1a1088a42b14be51980cc33f9956eff4e2'
  x=read(b)['subjects'][key]; source=x['source'];plan=x['packed'];packed=hh/(key+'-mixed-plan-v2');seed=x['seed'];deps=[b]
 else:
  assert i>=23
  choices=[]
  for rc in hh.glob('wave3-*-queue-preflight-v*.json'):
   obj=read(rc)
   for x in obj.get('batches',[]):
    if x['name']==key and obj.get('baseline')==stock:choices.append((rc,x))
  if i in (23,24):choices=[x for x in choices if dig(x[0])=='d531e98f9eeed35a2a4ada87a9d1661167deec33a8520667644b131d09177e05']
  assert len(choices)==1,(i,len(choices))
  b,x=choices[0];source=x['input_hashes'];packed=p(x['plan']);plan=x['packed_plan_sha256'];seed=x['seed']
  ref=stage/'required-inputs.json';assert x['required_inputs_sha256']==dig(ref)
  release=stage/'release.json';r=read(release);assert r['baseline']==stock and all(r['files'][k]==v for k,v in source.items())
  assert x['rounds']==4*x['pairs']==144 and x['pair_file_sha256']==source['pairs.csv']
  deps=[b,ref,release]
  if i in (23,24):
   ref=cd/'driver-buffer-23-24.csv'; assert dig(ref)=='a79147816a4407ca61ec25498d569cb08d613f1e38eaaa278e1165589d452485'
   one,=[a for a in rows(ref) if int(a['batch'])==i]
   assert one['pair_hash']==source['pairs.csv'] and one['checks']==x['required_inputs_sha256']
   deps.append(ref)
 assert seed==880503+i and packed.parent==hh and re.fullmatch(key+'-mixed-plan-v[0-9]+',packed.name)
 for k,v in source.items():
  assert (stage/k).parent==stage and dig(stage/k)==v
  deps.append(stage/k)
 file=packed/'plan.json';deps.append(file)
 cfg=read(file);assert cfg.pop('sha256')==cu.canonical(cfg)==plan and len(cfg['batches'])==1 and not cfg['skipped']
 def keys(x):return x['actor_id'],x['opponent'],x['role']
 pairs=rows(stage/'pairs.csv');ds=rows(stage/'stances.csv');ex={keys(x):x for x in ds}
 assert len(ds)==len(pairs)==len(ex)==36 and set(ex)==set(map(keys,pairs))
 trials=cfg['batches'][0]['records']
 assert len(trials)==144 and co.Counter(map(keys,trials))==co.Counter({x:4 for x in ex})
 for v in trials:strict_pair(v,ex)
 cu.ARM11[key]=(packed.name,source['pairs.csv'],source['stances.csv'],plan,seed)
 cu.CONFIG[key]=(source['pairs.csv'],plan,None)
 runs=hh/(key+'-seed-'+str(seed))
 return key,runs,seed,plan,deps,ex,trials
def proof(r,pr,seed,plan):
 assert r['status']=='ok' and r['exit_code']==0
 assert pr['seed']==seed and pr['plan_sha256']==plan and pr['rules_hash']==stock and pr['dll_hash']==dll
def verify(i):
 key,q,seed,plan,deps,ex,trials=spec(i);dest=f/('w3-%02d'%i);mark=dest/'validated-source.json'
 if not (q/'actor_receipts.json').exists() or not (q/'receipt.json').exists():
  print(key,'preflight only');return
 r=read(q/'receipt.json');pr=read(q/'setup.json');proof(r,pr,seed,plan);run=p(r['support'])
 assert run.is_relative_to(q) and not list(run.rglob('exception*.log')) and not list(run.rglob('fatal*.log'))
 deps+=[f/n for n in files]+[ev/'roster-start-d3b167a46a47.csv',q.with_suffix('.provenance.json'),run/'Logs/lua.log',run/'Logs/debug.log']
 deps+=[q/n for n in ('receipt.json','setup.json','actor_receipts.json','fixtures.json','stance-validation.json')]+list((q/'variants').glob('*/*'))
 assert dig(run/'Logs/lua.log')==r['lua_sha256']
 def bind():return {v.relative_to(ev).as_posix():dig(v)for v in deps}
 sig=bind()
 if mark.is_file():
  c=read(mark);assert c['inputs']==sig and c['proof']==dig(dest/'proof.json');snapshot(dest.name);print(key,'unchanged');return
 assert not dest.exists()
 cu.main(key,q.name,dest.name,'stance')
 z=read(dest/'proof.json');assert z['source']==key and z['log']==r['lua_sha256'] and z['seed']==seed and z['rules']==stock and z['engine']==dll and not z['file_delta']
 assert len(snapshot(dest.name))==36 and sig==bind()
 print(key,'bound',len(sig),'dependencies',write_one(mark,dict(inputs=sig,proof=dig(dest/'proof.json')))[:12])
for i in numbers: verify(i)
print('elapsed',round(time.monotonic()-begin,3))
