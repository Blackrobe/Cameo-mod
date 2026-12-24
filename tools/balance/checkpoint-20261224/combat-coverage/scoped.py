"""Narrow worktree delta tools for the mobile owner only. Writes no Git metadata."""
from pathlib import Path
import hashlib,json,os,difflib,subprocess,zipfile,sys,re
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
base=ROOT.parent
mobile=Path.home()/'repo/Cameo-mod-worktrees/balance-20261224-mobile'
assert mobile.resolve()==mobile
expect=(base/'worktree-mobile.txt').read_text(encoding='utf-8-sig').splitlines()
assert Path(expect[0])==mobile
def h(b):return hashlib.sha256(b).hexdigest()
def read(c):return c.read_bytes()
def git(*a):
 return subprocess.run(['git','--no-optional-locks','-c','core.fsmonitor=false','-C',str(mobile),*a],capture_output=True,check=True).stdout
def canon(b):return b.replace(b'\r\n',b'\n')
assert git('rev-parse','HEAD').decode().strip()==expect[1]=='e87c9d173bd161b57a1ec050a7f05d2f0078f037'
assert git('branch','--show-current').decode().strip()=='codex/20261224-balance-mobile'
assert h(read(base/'integrated-59.zip'))==expect[2]
arc=zipfile.ZipFile(base/'integrated-59.zip');assert len(arc.namelist())==59
def status():return {x[3:].decode():x[:2].decode()for x in git('status','--porcelain=v1','-uall','-z').split(b'\0') if x}
def pathsafe(p):
 path=mobile/p
 assert p.startswith('mods/cameo/')and p.endswith('.yaml') and '..'not in Path(p).parts and path.resolve()==path and path.is_relative_to(mobile)and path.is_file()
 return path
def baseline(p):
 return arc.read(p) if p in arc.namelist()else git('show',expect[1]+':'+p)
def before_check():
 st=status()
 assert not git('diff','--cached','--name-only')
 return st
def time():return datetime.now(timezone.utc).isoformat()
def write_new(p,b):
 if p.exists():assert read(p)==b,p
 else:
  with p.open('xb')as f:f.write(b)
def put(p,b):
 with p.open('r+b') as f:f.seek(0);f.write(b);f.truncate()
def save_delta(batch,changes,prior=None):
 old=before_check()
 assert all(p in old and h(read(mobile/p))==h(arc.read(p)) for p in arc.namelist()if not prior or p not in prior),[p for p in arc.namelist() if h(read(mobile/p))!=h(arc.read(p))]
 assert set(old)-set(arc.namelist())<=set(prior or {})
 raw={p:read(pathsafe(p)) for p in changes}
 assert all((h(raw[p])==prior[p] if prior and p in prior else canon(raw[p])==canon(baseline(p)))for p in changes)
 idx=h(git('ls-files','-s','-z'))
 out=ROOT/batch;out.mkdir(exist_ok=True)
 assert not (out/'receipt.json').exists()
 check={};patch=b'';prospect={}
 for p,t in changes.items():
  oldbytes=raw[p];eol=b'\r\n'if oldbytes.count(b'\r\n')>oldbytes.count(b'\n')/2 else b'\n'
  new=t.encode('utf-8').replace(b'\n',eol)
  assert oldbytes!=new and (b'\r\r'not in new)
  prospect[p]=new
  for label,value in [('before',oldbytes),('after',new)]:
   dest=out/label/p;dest.parent.mkdir(parents=True,exist_ok=True);write_new(dest,value)
  check[p]={'before':h(oldbytes),'after':h(new)}
  patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,canon(oldbytes).splitlines(keepends=True),canon(new).splitlines(keepends=True),('a/'+p).encode(),('b/'+p).encode()))
 write_new(out/'change.patch',patch)
 git('apply','--check','--whitespace=error',str(out/'change.patch'))
 assert old==status() and all(read(pathsafe(p))==raw[p]for p in changes)
 for p in changes:
  assert read(pathsafe(p))==raw[p];put(pathsafe(p),prospect[p])
 assert all(read(pathsafe(p))==prospect[p]for p in changes)
 assert set(status())==set(old)|set(changes)and idx==h(git('ls-files','-s','-z'))
 git('apply','--check','--reverse',str(out/'change.patch'))
 git('diff','--check','--',*changes.keys())
 report={'at':time(),'head':expect[1],'source_zip':expect[2],'patch':h(patch),'files':check,'original_status':old,'index':idx,'index_unmodified':True,'reverse_check':True,'forward':True,'reverse':True,'git_diff_check':True}
 write_new(out/'receipt.json',json.dumps(report,sort_keys=True,indent=1).encode())
 print(batch,report['patch'],[Path(x).name for x in changes])
def part(t,who,updates):
 mat=re.search(r'(?ms)^'+re.escape(who)+r':\s*\n.*?(?=^[^\s#]|\Z)',t);assert mat,who
 a=mat[0]
 for orig,repl in updates:
  assert a.count(orig)==1,(who,orig)
  a=a.replace(orig,repl)
 return t[:mat.start()]+a+t[mat.end():]
def text(p):return canon(read(pathsafe(p))).decode('utf-8')
