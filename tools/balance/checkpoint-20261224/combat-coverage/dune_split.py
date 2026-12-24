"""Isolate the two $300 launchers. Check both directions in their own evidence snapshots, leaving mobile untouched."""
from dune_sizing import *
import subprocess
which='dune-01-ixord'
folder=D/which
def package(selected=(I,Q)):
 src=D/'dune-01';old=jload(src/'receipt.json');stock=jload(D/'dune-01-stock/receipt.json')
 assert old['source_zip']==stock['source_zip']==mc.expect[2] and old['head']==mc.expect[1]
 assert old['patch']==lp.hashfile(src/'change.patch')
 assert set(picks)==set(keys.values())
 report={}
 delta=b''
 for path,n in keys.items():
  if n not in selected:continue
  data=old['files'][path];assert stock['files'][path]==data
  assert mc.h(mc.read(mc.pathsafe(path)))==data['after']
  for state in ('before','after'):
   b=mc.read(src/state/path)
   assert data[state]==mc.h(b)==lp.hashfile(D/'dune-01-stock'/state/path)
   if state=='before':assert mc.canon(mc.baseline(path))==mc.canon(b)
   dst=folder/state/path
   if not dst.exists():mc.save_copy(folder,state,path,b)
   assert dst.read_bytes()==b
  s,t=(mc.read(folder/f/path)for f in ('before','after'))
  assert mc.eol_like(s,edit(mc.canon(s).decode(),n))==t
  assert mc.eol_like(t,edit(mc.canon(t).decode(),n,True))==s
  part=b''.join(difflib.diff_bytes(difflib.unified_diff,mc.canon(s).splitlines(True),mc.canon(t).splitlines(True),('a/'+path).encode(),('b/'+path).encode()))
  assert part in (src/'change.patch').read_bytes()
  report[path]=data;delta+=part
 assert len(report)==len(selected)==delta.count(b'\n-\t\tHP: 12000\n')==delta.count(b'\n+\t\tHP: 18000\n')
 patch=folder/'change.patch';strict(patch,delta)
 for state,rev in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','--no-optional-locks','apply','--check','--whitespace=error',*rev,str(patch)],cwd=folder/state,check=True)
 mc.git('apply','--check','--reverse',str(patch))
 dest=folder/'receipt.json'
 stamp=jload(dest)['at'] if dest.exists()else mc.time()
 notes='Two HP lines only. Forward and reverse checked on exact local snapshots, reverse also on current mobile. No new mobile edit, no change to 200-credit houses. The five-actor test used these exact files. No 2-only replay claimed.' if len(selected)==2 else 'Only the named HP line at unchanged cost. Forward and reverse checked from local snapshots and reverse on mobile. Exact bytes from the joint test. No new mobile edit or single-house replay.'
 strict(dest,jsonb(dict(at=stamp,files=report,head=mc.expect[1],source_zip=mc.expect[2],patch=mc.h(delta),forward=True,reverse=True,reverse_check=True,index_unmodified=True,from_mobile=lp.hashfile(src/'receipt.json'),from_trial=lp.hashfile(D/'dune-01-stock/receipt.json'),notes=notes)))
 print(which,lp.hashfile(dest),mc.h(delta),flush=True)
def verify(selected=(I,Q)):
 from scoped_resolution import resolve,emit
 rs,delta=resolve(which,list(selected))
 assert delta['actor_changes']=={n:{'/Health/HP':['12000','18000']}for n in selected}
 emit(which,delta)
 print(lp.hashfile(folder/'resolved.json'))
def ixian():
 global which,folder
 which='dune-01-ixian';folder=D/which
 package((I,));verify((I,))
if __name__=='__main__':
 import sys
 if 'ixian'in sys.argv:ixian()
 else:package();verify()
