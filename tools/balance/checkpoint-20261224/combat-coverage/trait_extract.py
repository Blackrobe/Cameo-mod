"""Resolve the frozen pre-edit baseline once for dependent-use and role checks."""
from scoped import *
from common import A,W,traits,D,field,acq,eligible
from extract import flat,reduced
import gzip
from functools import lru_cache
@lru_cache(maxsize=None)
def refpath(f):
 ref=Path(f).resolve()
 return ref.relative_to(original if ref.is_relative_to(original)else mobile).as_posix()
sys.path.insert(0,str(mobile/'tools/audit'))
from miniyaml import Ruleset
original=ROOT/'army-01'/'before'
class Frozen(Ruleset):
 def _merge_files(self,paths):
  if paths is self.manifest.sequences:return {}
  filtered=[]
  for p in paths:
   alt=original/p.relative_to(mobile)
   filtered.append(alt if alt.is_file()else p)
  return Ruleset._merge_files(filtered)
rs=Frozen(mobile);items={};headers={}
for n,old in A.items():
 r=rs.resolve(n)
 assert reduced(r)=={k:v for k,v in old.items()if not k.startswith('__')},n
 data={}
 for c in r.children:
  # Include all source keys for inherited behavior. Do not treat names as conditions.
  path=refpath(c.file)
  data[c.key]=flat(c)
  headers.setdefault(n,{})[c.key]=path+':'+str(getattr(c,'line',''))
 items[n]=data
for w,old in W.items():
 assert flat(rs.resolve_weapon(w))=={k:v for k,v in old.items()if not k.startswith('__')},w
print(len(items),len(W),len(headers))
with gzip.open(ROOT/'actor-traits.json.gz','wt',encoding='utf8',compresslevel=1)as f:json.dump({'hash':acq['hash'],'traits':items,'sources':headers},f,separators=(',',':'))
print('saved',(ROOT/'actor-traits.json.gz').stat().st_size)
