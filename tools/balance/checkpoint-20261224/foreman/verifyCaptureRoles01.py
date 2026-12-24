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

j=f/'capture-verified-01.json'; assert dig(j)=='a3b2a97a73131cec20381ea122681e18ac2a08057eef081ca1e37f07d627fea9'
r=read(j); c=cd/'capture-01';pr=c/'verified-proof.json';proof=read(pr)
for rel,ss in proof['files'].items():assert (cd/rel).resolve().is_relative_to(ev) and dig(cd/rel)==ss
measures={k:v for x in r['scenarios'].values()for k,v in x['measurements'].items()}
claims={u['actor_id']:u for u in rows(cd/'decisions.csv') if u['actor_id']in measures}
d={x['actor']:x for x in rows(c/'verified.csv')};assert set(d)==set(claims)==set(measures)and len(measures)==4
intake=[];cross={}
held={'scrin_assimilator':'Stationary cloak, repairs, field production and alternate targets.','cabal_engineer':'Survives ownership transfer. Verify second use, time to re-use, repair and restrictions on defensive buildings.','ts_gdi_engineer':'Double basic HP and higher queue time. Check extra durability under escort, repairs and alternate targets.','futuretech_engineer':'Check field approach against a second faction, repair and drop-off access.'}
for who,v in measures.items():
 a=d[who];u=claims[who]
 assert u['decision']=='retain' and u['stage']=='operational_capture_only'and u['price_status']=='provisional'
 for k,q in [('cost','cost'),('screen','screen_cost'),('hp','hp'),('death','loss'),('capture','capture'),('left','retained')]:assert int(a[k])==v[q]
 assert v['delay']==[int(a['queue'])]*2 and int(a['after_debit'])==400+2*v['cost']
 cross[who]=dict(measure=v,worker={k:u[k]for k in ['decision','reason','risks','price_status','retest']})
 intake.append(('support',who,'role','Retain paid capture against a TKM yard only. Price, placement and play approval open. '+held[who]))
issue_record(21,'capture-roles','capture-decisions-01.json',dict(source=dig(pr),independent=dig(j),cross=cross,unit='Paid engineers, one defended loss followed by one fresh open capture per type at 12345 start. Initial fixtures provided, each engineer and guards purchased. Unchanged yard hit points, 100 power transferred, 400 foreign order debited. Per-lane outcomes, no valuation by nominal yard cost. No full price or faction approval.'),intake)
