"""Compare distinct runtime gameplay input sets excluding unrelated map directories, never alter a runtime."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,sys,os,re
EV=Path(__file__).resolve().parents[1]
H=EV/'harness'
def ensure(ok,why):
    if not ok:raise ValueError(why)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checksum(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def full(folder):
    out={};dl={}
    ensure(folder.is_relative_to(EV),'path')
    for f in folder.glob('OpenRA*.dll'):dl[f.name]=sha(f)
    for part in ['cameo','cameo-dev','common']:
        base=folder/'mods'/part
        ensure(base.is_dir(),str(base))
        for current,dirs,files in os.walk(base,followlinks=True):
            location=Path(current)
            if location==base:dirs[:]=[s for s in dirs if s.lower()!='maps']
            if not location.resolve().is_relative_to(EV):
                raise ValueError(str(current))
            for name in files:
                if not name.lower().endswith(('.yaml','.yml','.ftl','.lua','.json','.ini','.manifest','.txt','.cs')):continue
                f=location/name
                if f.is_symlink():ensure(f.resolve().is_relative_to(EV),name)
                out[f.relative_to(folder).as_posix()]=sha(f)
    return out,dl
def report(name,old,new):
    x,dx=full(old);y,dy=full(new)
    changes=sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k))
    print(name,'inputs',len(x),len(y),len(changes),changes[:8],'dlls',len(dy),dx==dy)
    return dict(arm=name,base=str(old.relative_to(EV)),lean=str(new.relative_to(EV)),inputs=[len(x),len(y)],changed=changes,data_sha256=[checksum(x),checksum(y)],dll_sha256=[checksum(dx),checksum(dy)],assembly_count=len(dy))
rows=[]
for key,x,y in [('base',H/'dev-bin',H/'lean-baseline'),('candidate',H/'candidate-dev-bin',H/'lean-candidate'),('defense',EV/'defenses/runtime',EV/'defenses/runtime-lean-paired'),('economy',EV/'economy/runtime',EV/'economy/runtime-lean')]:
    if x.exists() and y.exists():rows.append(report(key,x,y))
dest=EV/'foreman'/'lean-comparison.json'
with dest.open('x',encoding='utf-8') as f:json.dump(dict(at=datetime.now(timezone.utc).isoformat(),checks=rows),f,indent=2)