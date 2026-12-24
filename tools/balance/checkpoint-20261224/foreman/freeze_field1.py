"""Build a byte-verified YAML overlay from approved isolated receipts only. Never change a runtime or checkout."""
"""Freeze a named worker delta, then on explicit acceptance apply it to the isolated integration worktree only.
Read-only intake may run while the assigned worker continues. No Git publication or game launches."""
from pathlib import Path,PurePosixPath
import argparse
from datetime import datetime,timezone
import hashlib,subprocess,json,re,shutil,os,difflib,zipfile
EV=Path(__file__).resolve().parents[1]
WORK=Path.home()/'repo/Cameo-mod-worktrees'
INTEG=WORK/'balance-20261224-integration'
HEAD='e87c9d173bd161b57a1ec050a7f05d2f0078f037'
ZIP='f3f35b5115d84ac8dd0507904ef50b615b2388e46a5abcdee730873cffac8888'
base=EV/'integrated-59.zip'
def need(x,m):
    if not x:raise RuntimeError(m)
def sha(data):return hashlib.sha256(data).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def git(tree,*args,raw=False):
    c=subprocess.run(['git','--no-optional-locks','-c','core.safecrlf=false','-C',str(tree),*args],capture_output=True)
    if c.returncode:raise RuntimeError(str(c.stderr[:250])+' '+str(c.stdout[:500]))
    return c.stdout if raw else c.stdout.decode('utf-8').rstrip('\n')
def validated(tree,owner):
    need(tree.parent.resolve()==WORK.resolve() and tree.name=='balance-20261224-'+owner and not tree.is_symlink() and not tree.is_junction(),'unsafe tree')
    need(git(tree,'rev-parse','HEAD')==HEAD and git(tree,'branch','--show-current')=='codex/20261224-balance-'+owner,'branch or base changed')
    need(not git(tree,'diff','--cached','--name-only'),'index changed')
    return git(tree,'ls-files','--stage','-z',raw=True)

import sys
def digest(f):return sha(f.read_bytes())
def load(f):return json.loads(f.read_bytes())
def save(f,doc):
    with f.open('x',encoding='utf-8') as fp:json.dump(doc,fp,sort_keys=True,indent=2)
    need(load(f)==doc,'record mismatch')
fieldid=sys.argv[1]; tags=sys.argv[2:]
need(re.fullmatch('[a-z0-9-]+',fieldid) and tags and all(re.fullmatch('[a-z0-9-]+',t)for t in tags),'tags')
here=EV/'foreman'; dst=here/fieldid; run=EV/'economy/runtime'
need(not dst.exists() and digest(base)==ZIP and len(set(tags))==len(tags),'base')
idx=sha(validated(INTEG,'integration'))
status=git(INTEG,'status','--porcelain=v1','--untracked-files=all','-z',raw=True).decode().strip('\0').split('\0')
need(not git(INTEG,'diff','--check'),'unsafe diff')
with zipfile.ZipFile(base) as z:initial={k:sha(z.read(k))for k in z.namelist()}
need(len(initial)==59,'baseline changed')
by_path={};receipts={};testing={}
for tag in tags:
    f=here/'intake'/tag/'applied.json'; pr=f.parent/'proposed.json'
    a=load(f);q=load(pr); need(idx==a['index']==q['index'] and a['proposed']==digest(pr) and q['base']==HEAD and q['tag']==tag and a['paths']==q['paths'],tag)
    for key,v in a['proof'].items():need((EV/key).resolve().is_relative_to(EV) and digest(EV/key)==v,'proof changed '+key)
    for key,v in a['paths'].items():
        need(key.startswith('mods/cameo/') and key.endswith('.yaml') and key in [s[3:] for s in status],'out of scope')
        if key not in by_path:
            origin=initial[key] if key in initial else sha(git(INTEG,'show','HEAD:'+key,raw=True))
            need(origin==digest(run/key)==v['before'],'base drift '+key)
            by_path[key]={'before':origin,'after':origin,'approvals':[]}
        r=by_path[key];need(r['after']==v['before'],'overlap')
        r['after']=v['after'];r['approvals'].append(tag)
    receipts[tag]=digest(f)
need(set(s[3:]for s in status)==set(initial)|set(by_path),'unreviewed file')
for k,v in initial.items():
    if k not in by_path:need(digest(INTEG/k)==v,'unexpected '+k)
dll=hashlib.sha256()
for f in sorted(run.glob('OpenRA*.dll')):dll.update(f.name.encode()+b'\0'+f.read_bytes())
need(dll.hexdigest()=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9','engine')
eb=hashlib.sha256();ea=hashlib.sha256(); payload={}
for q in sorted((INTEG/'mods/cameo').rglob('*.yaml')):
    rel=q.relative_to(INTEG/'mods/cameo')
    if rel.parts[0]=='maps':continue
    path=q.relative_to(INTEG).as_posix()
    b=(run/path).read_bytes();a=q.read_bytes()
    if b!=a:
        need(path in by_path and by_path[path]['after']==sha(a) and by_path[path]['before']==sha(b),path)
        payload[path]=a
    testing[path]=sha(a)
    eb.update(rel.as_posix().encode()+b'\0'+b);ea.update(rel.as_posix().encode()+b'\0'+a)
need(len(testing)==779 and eb.hexdigest().startswith('d9bca9e2fa09800d') and payload.keys()==by_path.keys(),'unexpected runtime')
need(sha(validated(INTEG,'integration'))==idx,'staged change')
dst.mkdir()
for k,v in payload.items():
    f=dst/'after'/k;f.parent.mkdir(exist_ok=True,parents=True)
    with f.open('xb') as fp:fp.write(v)
    need(digest(f)==by_path[k]['after'],'write check')
save(dst/'expected-yaml.json',testing)
save(dst/'manifest.json',dict(asof=now(),head=HEAD,baseline_zip=ZIP,reference='economy/runtime',fieldid=fieldid,receipts=receipts,order=tags,paths=by_path,baseline_yaml=eb.hexdigest(),candidate_yaml=ea.hexdigest(),dll=dll.hexdigest(),files=len(testing),manifest_sha256=digest(dst/'expected-yaml.json'),note='Approved local test inputs only. Check each source and output independently. No release or balance signoff.'))
print(fieldid,len(by_path),'paths',ea.hexdigest(),digest(dst/'manifest.json'))