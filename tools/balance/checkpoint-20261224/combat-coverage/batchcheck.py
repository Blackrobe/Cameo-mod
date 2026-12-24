"""Re-read strong receipts without rewriting any runtime evidence."""
import json,collections,sys,io,contextlib,hashlib,csv
from pathlib import Path
from types import SimpleNamespace
D=Path(__file__).resolve().parent
H=D.parent/'harness'
sys.path.insert(0,str(H))
import arena_batch as ab
def hashfile(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def verify(folder,p,safe=False):
 seen=[]
 def compare(path,rows):
  assert path==folder/'actor_receipts.json'
  assert ab.load(path)==rows,'recorded rounds disagree with replayed validator'
  seen.extend(rows)
 old=ab.dump;oldrender=ab.render;ab.dump=compare
 if safe:
  def safe_template(cases,rooms=1):
   if rooms!=1:raise ValueError('non-serial safe fixture')
   return (H/'arena_safe.lua').read_text(encoding='utf-8').replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))
  ab.render=safe_template
 try:
  with contextlib.redirect_stdout(io.StringIO()):ab.validate(SimpleNamespace(run=folder,plan=p))
 finally:ab.dump=old;ab.render=oldrender
 assert seen
 return seen
def runs():
 plans={ab.load(p)['sha256']:p.parent for p in H.glob('*/plan.json')if 'sha256'in ab.load(p)}
 for f in sorted(H.glob('*/batch-*/actor_receipts.json')):
  d=f.parent
  s=ab.load(d/'setup.json');p=plans.get(s['plan_sha256'])
  if p:yield d,p
def results():
 aggreg=[];issues=[]
 for d,p in runs():
  try:
   entries=verify(d,p)
  except Exception as e:issues.append((d.parent.name,d.name,str(e)));continue
  for e in entries:
   aggreg.append({**{k:v for k,v in e.items()if k!='result'},**e['result'],'source':(d/'actor_receipts.json').relative_to(D.parent).as_posix(),'map':d.relative_to(D.parent).as_posix(),'plan':p.name})
 return aggreg,issues
def summary(rows):
 groups=collections.defaultdict(list)
 for x in rows:
  if x['role']=='control':continue
  groups[(x['actor_id'],x['opponent'],x['role'],x['map'])].append(x)
 for k,grp in groups.items():
  a,b,role,src=k
  print(a,b,role[:2],''.join(x['outcome'][0]for x in grp),round(min(x['hp_pct']for x in grp),1),round(min(x['enemy_hp_pct']for x in grp),1))
if __name__=='__main__':
 rr,err=results()
 print('verified',len(rr),'errors',err[:4])
 summary(rr[:135])
