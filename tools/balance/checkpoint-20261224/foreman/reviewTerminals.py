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

tag=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',tag)
trial=f/tag/'trials.json';game=f/tag/'games.json'
entries={u['path']:u.get('phase')or u['classification'] for u in read(trial)+read(game)}
found={};missing=[];bad={}
rx=re.compile(rb"Fatal Lua Error|Uncaught CLR exception|objective ID is out of range|^.*?\[.*?(?:error|failure|aborted)\]|^.*?(?:Exception:|stack traceback:|Script Error:|attempt to index a nil value)",re.I|re.M)
for name,state in list(entries.items()):
 q=ev/name;assert q.resolve().is_relative_to(ev)
 if (q/'receipt.json').exists():
  r=read(q/'receipt.json');z=[p(r['support'])/'Logs/lua.log'] if 'support'in r else list(q.glob('games/**/Logs/lua.log'))
 else:z=list(q.glob('games/**/Logs/lua.log'))
 if not z or not all(a.is_file()for a in z):
  missing.append(name)
  continue
 for zz in z:
  b=zz.read_bytes();key=zz.relative_to(ev).as_posix()
  found[key]=dict(sha=sha(b),state=state)
  hit=rx.search(b)
  if hit:bad[key]=[state,b[hit.start():hit.start()+110].decode('utf-8','replace')]
print('logs',len(found),'missing',len(missing),missing[:4],'bad',len(bad),list(bad.items())[:8])
print(write_one(f/tag/'lua-terminal-review.json',dict(inputs=[dig(trial),dig(game)],scanned=found,missing=missing,flagged=bad)))
