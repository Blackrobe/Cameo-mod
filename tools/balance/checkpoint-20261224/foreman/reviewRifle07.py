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

nf=f/'rules-reader'
key='rifle-escort-07';q=cd/key
pv=f/(key+'-read-only/read-only-proof.json');d=read(pv);rc=q/'receipt.json';packet=read(rc)
assert dig(pv)=='34552a097db3b057ba9d7be6c1e01a0044deb64c637408b8ad214db5a64b5e55' and d['inputs']==dig(rc) and packet['files']==d['delta'] and packet['forward']and packet['reverse']
assert dig(q/'change.patch')==packet['patch']=='10fe79800c3347d3b99ddad462ff88a8050231823fc1818bf434a598d60ead32'
assert all(dig(q/'before'/k)==v['before'] and dig(q/'after'/k)==v['after']for k,v in d['delta'].items())
assert d['before'].startswith('d9bca9e2fa09800d')and d['after'].startswith('69359e7e90f31c57')
proof={};arms={};base='rifle-escort-'
for n,code in [('04','b3857f5c9bf385d4'),('05','11699b081c1ec6a7'),('06','df134eda10292538')]:
 z=f/(base+n+'-native-crosscheck.json');a=read(z);b=nf/(base+n+'.json')
 assert dig(z).startswith(code)and dig(b)==a['native']and a['before']==d['before']
 proof[n]=a;arms[n]=read(b)
curr=nf/(key+'.json');assert dig(curr)=='d3af1078b3e182502c95c6dbd3a64db03f0156160f15a93af8994f3be048fd6f'
arm=read(curr);p4=arms['04'];p5=arms['05'];p6=arms['06']
new=set(p6['weapons'])-set(p5['weapons']);assert len(new)==1
w,=new;v='ts_gdi_wolverine'
assert len(arm['rules'])==4522 and len(arm['weapons'])==3646
assert arm['rules']=={**p4['rules'],v:p6['rules'][v]}and arm['weapons']=={**p4['weapons'],w:p6['weapons'][w]}
assert w in p6['rules'][v] and w not in p4['weapons']
assert [k for k in p4['rules']if p4['rules'][k]!=arm['rules'][k]]==[v]
assert len(d['delta'])==13 and set(d['delta'])==set(proof['06']['delta'])
all_new=set(p6['weapons'])-set(arm['weapons']);assert len(all_new)==6
assert all('Heavy: 16\n' not in arm['weapons'][k].split('Warhead@EnemyVehicle:')[-1].split('\nWarhead')[0]for k in set(arm['weapons'])-set(p6['weapons']))
out=dict(preflight=dig(pv),native=dig(curr),stock=proof['04']['stock'],prior={k:v['native']for k,v in proof.items()},packet=dig(rc),patch=packet['patch'],delta=d['delta'],before=d['before'],after=d['after'],actors=proof['06']['actors'],old_weapons=3639,added=7,combined=w,scope='All native resolved actor and weapon values equal 04 plus the single Wolverine branch from 06. Newly composed trial. No broad Heavy trim, no simulation acceptance and no integration.')
print(write_one(f/(key+'-native-crosscheck.json'),out),w,d['after'])
