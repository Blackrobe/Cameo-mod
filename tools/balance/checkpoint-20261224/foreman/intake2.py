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
def protected(root,name):
    path=PurePosixPath(name)
    need(path.as_posix()==name and not path.is_absolute() and '..' not in path.parts and re.fullmatch(r'[a-zA-Z0-9_@./+-]+',name) and not any(s.startswith('.') for s in path.parts),'unsafe path')
    need(name.startswith(('mods/cameo/','tools/ai/','tools/balance/','OpenRA.Mods.CA/','OpenRA.Mods.Cameo/','OpenRA.Mods.Cameo.Test/')) and path.suffix.lower() in ('.cs','.py','.yaml','.ftl','.lua','.json','.csv','.md'),'out of scope '+name)
    f=root/name;need(f.resolve().is_relative_to(root.resolve()) and not f.is_symlink() and not f.is_junction(),'indirect path')
    for part in f.parents:
        if part==root:break
        need(not part.is_symlink() and not part.is_junction(),'indirect parent')
    return f
def content(root,name):
    path=protected(root,name)
    return path.read_bytes() if path.is_file() else None
def h(blob):return sha(blob) if blob is not None else None
def write(path,body):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as f:f.write(body)
def jsonfile(path,data):write(path,(json.dumps(data,indent=2,sort_keys=True)+'\n').encode())
def dirty(tree):
    return {line[3:]:line[:2] for line in git(tree,'status','--porcelain=v1','-z','--untracked-files=all').split('\0') if line}
def evidence(tree,files):
    out={}
    for name in files:
        f=tree/name
        need(f.is_file() and f.resolve().is_relative_to(tree.resolve()),'unsupported working-copy change '+name)
        out[name]=sha(f.read_bytes())
    return out
parser=argparse.ArgumentParser()
parser.add_argument('action',choices=['freeze','integrate'])
parser.add_argument('tag')
parser.add_argument('--owner',choices=['mobile','economy','defenses'])
parser.add_argument('--paths',nargs='+')
parser.add_argument('--receipt-sha')
parser.add_argument('--package')
parser.add_argument('--evidence',nargs='+')
opt=parser.parse_args()
need(re.fullmatch('[a-z0-9][a-z0-9-]*',opt.tag),'invalid tag')
d=EV/'foreman'/'intake'/opt.tag
need(sha(base.read_bytes())==ZIP,'baseline zip drift')
index=validated(INTEG,'integration'); marker=sha(index)
if opt.action=='freeze':
    need(opt.paths and opt.owner and not opt.evidence and not opt.receipt_sha,'freeze requires named paths and owner only')
    owner=opt.owner; src=WORK/('balance-20261224-'+owner); validated(src,owner)
    pkg=None
    if opt.package:
        need(re.fullmatch('[a-z0-9][a-z0-9-]*',opt.package),'invalid package')
        pkg=EV/({'mobile':'combat-coverage','economy':'economy','defenses':'defenses'}[owner])/opt.package
        need(pkg.resolve().is_relative_to(EV) and pkg.is_dir(),'package outside evidence')
        endorsed=json.loads((pkg/'receipt.json').read_bytes())
        need(sha((pkg/'change.patch').read_bytes())==endorsed['patch'] and endorsed['head']==HEAD and endorsed['source_zip']==ZIP and endorsed['forward'] and endorsed['reverse'],'package provenance')
        need(set(known for known in endorsed['files'])==set(opt.paths),'unexpected files')
        git(INTEG,'apply','--check','--whitespace=error-all',str(pkg/'change.patch'))
        src=pkg/'after'
    paths=sorted(set(opt.paths))
    if pkg:
        # Use supplied file order after checking the full, exact set. Keep byte checks strict.
        sequence=[z.decode('utf-8') for z in re.findall(rb'(?m)^\+\+\+ b/([^\r\n]+)\r?$',(pkg/'change.patch').read_bytes())]
        need(sorted(sequence)==paths,'patch path mismatch')
        paths=sequence
    need(len(paths)==len(set(x.lower() for x in paths)) and len(paths)==len(opt.paths),'duplicate path')
    data={}; bodies={};patch=[];changed=dirty(INTEG)
    with zipfile.ZipFile(base) as init:
        for name in paths:
            lhs=content(INTEG,name);rhs=content(src,name)
            need(rhs is not None and lhs!=rhs,'missing or no diff '+name)
            if pkg:
                need(sha(rhs)==endorsed['files'][name]['after'] and h(lhs)==endorsed['files'][name]['before'] and content(pkg/'before',name)==lhs,'package byte drift')
            if name in init.namelist(): original=init.read(name)
            elif name in changed:
                previous=[json.loads(ref.read_bytes()) for ref in (d.parent).glob('*/applied.json')]
                matched=[t for t in previous if t['paths'].get(name,{}).get('after')==h(lhs)]
                need(matched,'unrecorded integration change '+name)
                original=lhs
            else:original=lhs
            if lhs!=original:
                matches=[ref for ref in d.parent.glob('*/applied.json') if json.loads(ref.read_bytes())['paths'].get(name,{}).get('after')==h(lhs)]
                need(matches,'unrecorded difference from integrated archive')
            need(not rhs.startswith(b'\xef\xbb\xbf') or bool(lhs and lhs.startswith(b'\xef\xbb\xbf')),'new BOM')
            text=rhs.decode('utf-8'); old=lhs.decode('utf-8') if lhs else ''
            need('\x00' not in text,'nontext')
            patch.extend(difflib.unified_diff(old.splitlines(keepends=True),text.splitlines(keepends=True),fromfile='a/'+name if lhs else '/dev/null',tofile='b/'+name))
            data[name]=dict(before=h(lhs),after=h(rhs));bodies[name]=(lhs,rhs)
    if not pkg:git(src,'diff','--check','--',*paths)
    need(all(content(src,k)==v[1] and content(INTEG,k)==v[0] for k,v in bodies.items()),'files changed during intake')
    d.mkdir(parents=True,exist_ok=False)
    for name,(lhs,rhs) in bodies.items():
        if lhs is not None:write(d/'before'/name,lhs)
        write(d/'after'/name,rhs)
    delta=''.join(patch).encode();write(d/'proposed.patch',delta)
    record=dict(frozen_at=now(),owner=owner,base=HEAD,tag=opt.tag,index=marker,paths=data,patch_sha256=sha(delta))
    if pkg:
        need(record['patch_sha256']==endorsed['patch'],'patch differs from exact bytes')
        record['package']=opt.package
    jsonfile(d/'proposed.json',record)
    print(opt.tag,'frozen only',sha((d/'proposed.json').read_bytes()),len(paths),'paths')
else:
    need(opt.receipt_sha and opt.evidence and not opt.paths and not opt.owner and not opt.package,'explicit frozen hash and private review evidence required')
    doc=(d/'proposed.json').read_bytes()
    need(sha(doc)==opt.receipt_sha and not (d/'applied.json').exists(),'invalid or already applied')
    spec=json.loads(doc);need(spec['base']==HEAD and spec['index']==marker and spec['tag']==opt.tag,'branch or index drift')
    proof={}
    for name in opt.evidence:
        f=EV/name
        need(f.resolve().is_relative_to(EV) and f.is_file() and f.stat().st_size>0,'missing evidence')
        proof[name]=sha(f.read_bytes())
    old_status=dirty(INTEG); before=evidence(INTEG,set(old_status)-set(spec['paths']))
    for name,v in spec['paths'].items():
        need(h(content(INTEG,name))==v['before'] and h(content(d/'after',name))==v['after'] and h(content(d/'before',name))==v['before'],'stale files '+name)
    touched=[]
    for name,v in spec['paths'].items():
        f=protected(INTEG,name); body=content(d/'after',name)
        need(h(content(INTEG,name))==v['before'] and sha(body)==v['after'],'content changed while integrating')
        f.parent.mkdir(parents=True,exist_ok=True)
        if v['before'] is None:write(f,body)
        else:
            with f.open('r+b') as fw:
                need(sha(fw.read())==v['before'],'write race '+name)
                fw.seek(0);fw.write(body);fw.truncate()
        touched.append(name)
        need(h(content(INTEG,name))==v['after'],'read-back failure')
    need(validated(INTEG,'integration')==index,'stage changed')
    check=dirty(INTEG)
    need({k:v for k,v in check.items() if k not in touched}=={k:v for k,v in old_status.items() if k not in touched} and evidence(INTEG,before)==before,'unrelated changed paths')
    git(INTEG,'diff','--check','--',*touched)
    doc=dict(integrated_at=now(),proposed=opt.receipt_sha,proof=proof,paths=spec['paths'],unchanged_count=len(before),index=marker)
    jsonfile(d/'applied.json',doc)
    print('integrated locally',opt.tag,sha((d/'applied.json').read_bytes()),'unchanged paths',len(before))
