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

pr=cd/'capture-01/verified-02.json';table=read(pr)
for name,hh1 in table['files'].items():assert (cd/name).resolve().is_relative_to(ev)and dig(cd/name)==hh1
z=f/'capture-verified-02.json';assert dig(z)=='5b316933adbba16fe614887c56e173d4949f071b3562a95954040d865dabc78e'
sc,=list(read(z)['scenarios'].values());assert sc['measurements']==table['measurements']
inputs={r['actor_id']:r for r in rows(cd/'decisions.csv')if r['actor_id']in table['measurements']}
assert set(inputs)=={'asianalliance_engineer','ts_nod_engineer','tkm_engineer'}
cross={};items=[]
for who,u in inputs.items():
 assert u['decision']=='retain'and u['price_status']=='provisional'and u['stage']=='operational_capture_only'
 m=sc['measurements'][who]; other='TS GDI'if who=='tkm_engineer'else'TKM'
 assert m['cost']==int(scope_rows[who]['cost'])and m['retained']==0 and m['power_shift']==100 and m['foreign_debit']==(500 if other=='TS GDI'else 400)
 assert str(m['loss'])in u['reason'] and str(m['capture'])in u['reason']
 cross[who]=dict(value=m,other=other,worker={k:u[k]for k in ('decision','reason','price_status','retest','risks')})
 items.append(('support',who,'role','Retain tested paid capture against one '+other+' yard. Repair and special duties, price, actual follow-up placement, diverse opponents and human operation still open.'))
issue_record(22,'engineer-capture','capture-decisions-02.json',dict(verified=dig(z),worker=dig(pr),events=cross,prior=dig(f/'capture-decisions-01.json'),pilot_ratio=read(z)['case_rate_ratio'],scope='Second set of three, paid and defeated before the guarded yard. Fresh paid open capture consumed each unit, moved a full-health yard plus 100 power and charged a foreign plant. Position and starting owner evidence are per lane. No placement credit.'),items)
