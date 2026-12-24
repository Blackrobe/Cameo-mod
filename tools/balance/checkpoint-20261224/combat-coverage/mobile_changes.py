"""Read the staged evidence chain without staging Git files. Compare exact source snapshots before each edit."""
from scoped import *
def prior_hashes(*labels):
 prior={}
 for label in labels:
  receipt=json.loads(read(ROOT/label/'receipt.json'))
  for p,v in receipt['files'].items():
   if p in prior:assert v['before']==prior[p]
   prior[p]=v['after']
 assert all(h(read(pathsafe(p)))==v for p,v in prior.items())
 return prior
def eol_like(ref,candidate):
 return candidate.encode().replace(b'\n',b'\r\n'if ref.count(b'\r\n')>ref.count(b'\n')/2 else b'\n')
def save_copy(folder,phase,path,b):
 dest=folder/phase/path;dest.parent.mkdir(exist_ok=True,parents=True);write_new(dest,b)
def casefile(folder,rows):
 from ledger import encode
 assert rows and all(x and float(x['gap_pct'])<=5 for x in rows)
 assert len({(x['actor_id'],x['opponent'],x['role'])for x in rows})==len(rows)
 write_new(folder/'pairs.csv',encode(rows))
 write_new(folder/'ids.txt',('\n'.join(sorted({x['actor_id']for x in rows}))+'\n').encode())
 print(len(rows),'pairs',h(read(folder/'pairs.csv')))
def cumulative(labels):
 changed={};final={}
 for label in labels:
  for p,e in json.loads(read(ROOT/label/'receipt.json'))['files'].items():
   if p in final:assert h(final[p])==e['before']
   if p not in changed:changed[p]=read(ROOT/label/'before'/p)
   final[p]=read(ROOT/label/'after'/p)
   assert h(final[p])==e['after']
 return changed,final
