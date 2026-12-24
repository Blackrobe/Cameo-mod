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

q=cd/'army-04';o=cd/'army-03';n=f/'rules-reader';a=read(n/'army-03.json');b=read(n/'army-04.json')
p1=f/'army-03-read-only/read-only-proof.json';p2=f/'army-04-read-only/read-only-proof.json';before=read(p1);after=read(p2)
assert dig(p1).startswith('f16331f6f18fdc70') and dig(p2).startswith('fd3ebba3dfcc9bdf')
assert before['inputs']==dig(o/'receipt.json') and after['inputs']==dig(q/'receipt.json')
assert dig(n/'army-03.json').startswith('22167749be38dbcf') and dig(n/'army-04.json').startswith('91d6dd5073193abe')
assert dig(q/'from-03.patch')==read(q/'receipt.json')['increment']
who='army_machinegunner';native=f/'army-03-mobile-qa/army_machinegunner.yaml';assert (a['rules'][who]+'\r\n').encode()==native.read_bytes()
assert a['weapons']==b['weapons'] and len(a['weapons'])==3640 and a['rules'].keys()==b['rules'].keys() and len(a['rules'])==4522
assert [k for k in b['rules'] if b['rules'][k]!=a['rules'][k]]==[who]
old=a['rules'][who];new=b['rules'][who];assert old.count('\n\tHP: 36000\n')==1 and old.replace('\n\tHP: 36000\n','\n\tHP: 54000\n')==new
assert re.search(r'(?m)^Valued:\n\tCost: 560$',old)and '\tType: Plate'in old
assert rows(q/'subject-overrides.csv')==[dict(actor_id=who,hp='54000',armor='Plate',cost='560')]
cases=rows(q/'pairs.csv');assert len(cases)==14 and len({r['opponent'] for r in cases})==14
for r,t in zip(cases,rows(q/'stances.csv'),strict=True):
 assert r['actor_id']==who and all(r[k]==t[k] for k in ('actor_id','opponent','role'))
 assert t['subject_stance']==t['opponent_stance']=='AttackAnything'
 one=int(r['subject_spend']);two=int(r['opponent_spend']);assert abs(one-two)*100<=5*min(one,two)
 assert 560*int(r['subject_count'])==one and int(scope_rows[r['opponent']]['cost'])*int(r['opponent_count'])==two
 assert r['opponent']!='td_nod_apacheattackhelicopter'
data=dict(before=before['after'],after=after['after'],delta03=before['delta'],delta04=after['delta'],source03=dig(p1),source04=dig(p2),pairs=dig(q/'pairs.csv'),orders=dig(q/'stances.csv'),active_cli=dig(native),active03=dig(n/'army-03.json'),active04=dig(n/'army-04.json'),actual_change={who:[36000,54000]},limit='Change relative to Army 03 trial only. No proposal to integrate either. No shared weapon, rifle, CABAL or pricing change.')
out=f/'army04-isolation.json'
if out.exists():assert data==read(out)
else:write_one(out,data)
print(dig(out))
