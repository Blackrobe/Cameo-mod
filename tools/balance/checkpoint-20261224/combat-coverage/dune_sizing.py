"""Isolate hit points at their current prices. The private tree preserves both accepted earlier files."""
import mobile_changes as mc
from corrino_trial import prior_names
from wave3 import *
from price_first import A0
import json,difflib
previous=[*prior_names,'corrino-01','op2-crate-01','td-scout-01','ornistrike-01']
parents={'harkonnen-death-01':'harkonnen-death-01','corrino-01':'corrino-01-local'}
picks={A0:(40000,20000),H:(40000,20000),CR:(40000,20000),I:(12000,18000),Q:(12000,18000)}
keys={r[n]['source'].rsplit(':',1)[0]:n for n in picks}
assert len(keys)==5 and all('/D2k/'in k and k.endswith('/infantry.yaml')for k in keys)
def edit(text,n,rev=False):
 x,y=picks[n]
 if rev:x,y=y,x
 return mc.part(text,n,[(f'\t\tHP: {x}\n',f'\t\tHP: {y}\n')])
def team():
 rows=[];orders=[];refs=[]
 for n in [*picks,K]:
  vs=[(GT,'intended'),(T,'intended'),(O,'intended'),(GL,'counter'),(L,'counter'),(S1,'peer'),(U,'peer')]if n!=K else[(T,'intended')]
  for b,role in vs:
   assert attrs(n)['ai']==attrs(b)['ai']=='AttackAnything'
   assert lock(n,b) and (lock(b,n)or b==O),(n,b)
   question='Unchanged $200 stock comparison. Track later RNG separately.'if n==K else'Keep strike, price, owner, numbers, position and seed fixed. Trade spent HP for credible stock armor, air and rifle margins. No upgrades.'
   row=matchrow(n,b,role,question,'both_ai','hp-only'if n!=K else'negative-control')
   assert row and float(row['gap_pct'])<=5,(n,b)
   rows.append(row)
   old,new=picks.get(n,(int(A[n]['Health']['HP']),)*2)
   refs.append(dict(actor_id=n,opponent=b,before_hp=old,after_hp=new,cost=price(n),before_total_hp=old*int(row['subject_count']),after_total_hp=new*int(row['subject_count']),gate=r[n]['prerequisites'],source=r[n]['source'],stock_weapon=row['subject_hit'],risk='Any relative health change also changes casualty, prone, rank and offensive uptime. Check replacements before using promotion or pricing.'))
   orders.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='matched_frozen_stock',rounds='',control_sha256='',control_seed='',subject_spend=row['subject_spend'],opponent_spend=row['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
 assert len(rows)==36
 return rows,orders,refs
def writepack(which):
 folder=D/which;folder.mkdir(exist_ok=True)
 rows,orders,refs=team()
 mc.casefile(folder,rows);strict(folder/'stances.csv',encode(orders));strict(folder/'changed-hp.csv',encode(refs))
def stock():
 label='dune-01-stock';folder=D/label;files={};patch=b''
 for path,n in keys.items():
  assert int(A[n]['Health']['HP'])==picks[n][0] and price(n)==(200 if picks[n][0]==40000 else 300)
  source=mc.baseline(path)
  present=mc.read(mc.pathsafe(path))
  before=source if mc.canon(source)!=mc.canon(present)else present
  if mc.canon(source)!=mc.canon(present):
   parent=next((D/k/'before'/path for k in parents if (D/k/'before'/path).is_file()))
   before=parent.read_bytes();assert mc.canon(before)==mc.canon(source)
  new=mc.eol_like(before,edit(mc.canon(before).decode(),n))
  assert edit(mc.canon(new).decode(),n,True)==mc.canon(before).decode()
  for name,data in [('before',before),('after',new)]:mc.save_copy(folder,name,path,data)
  files[path]=dict(before=mc.h(before),after=mc.h(new))
  patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,mc.canon(before).splitlines(True),mc.canon(new).splitlines(True),('a/'+path).encode(),('b/'+path).encode()))
 strict(folder/'change.patch',patch)
 strict(folder/'receipt.json',jsonb(dict(files=files,head=mc.expect[1],patch=mc.h(patch),source_zip=mc.expect[2],scope='Frozen 59-file combat control only. Not for intake. Use dune-01 after both earlier fixes.')))
 writepack(label)
def inspect_stock():
 from scoped_resolution import resolve,emit
 which='dune-01-stock'
 _,delta=resolve(which,list(picks))
 for n,x in delta['actor_changes'].items():assert x=={'/Health/HP':list(map(str,picks[n]))},(n,x)
 emit(which,delta)
def mobile():
 folder=D/'dune-01'
 static=jload(D/'dune-01-stock/resolved.json')
 assert set(static['actor_changes'])==set(picks)
 before=mc.prior_hashes(*previous);snapshot={p:mc.h(mc.read(mc.mobile/p))for p in mc.before_check()}
 assert all(v==before.get(p,mc.h(mc.arc.read(p))if p in mc.arc.namelist()else None)for p,v in snapshot.items())
 inherited={}
 for parent,approved in parents.items():
  intake=D.parent/'foreman/intake'/approved/'applied.json';proof=jload(intake)
  for path,x in proof['paths'].items():
   assert before[path]==snapshot[path]==x['after']==jload(D/parent/'receipt.json')['files'][path]['after']
   assert (D/parent/'after'/path).read_bytes()==mc.read(mc.pathsafe(path))
   inherited[path]=dict(source=str(intake.relative_to(D.parent)),source_sha256=lp.hashfile(intake),effective=x['after'])
 changed={}
 for p,n in keys.items():
  t=mc.text(p);v=edit(t,n)
  assert edit(v,n,True)==t and sum(1 for x,y in zip(t.splitlines(),v.splitlines(),strict=True)if x!=y)==1
  changed[p]=v
 mc.save_delta('dune-01',changed,before)
 after={p:mc.h(mc.read(mc.mobile/p))for p in mc.before_check()}
 assert set(after)==set(snapshot)|set(keys) and {p for p in after if snapshot.get(p)!=after[p]}==set(keys)
 for p,n in keys.items():
  assert mc.text(p)==changed[p] and (folder/'after'/p).read_bytes()==mc.read(mc.pathsafe(p))
  assert edit(changed[p],n,True)==mc.canon((folder/'before'/p).read_bytes()).decode()
 assert mc.prior_hashes(*previous,'dune-01')
 strict(folder/'preservation.json',jsonb(dict(before=snapshot,after=after,parents=inherited,unchanged=sum(k not in keys for k in snapshot),static_reference=lp.hashfile(D/'dune-01-stock/resolved.json'),delta='Five local HP keys only. Every unaffected dirty path and prior isolated parent byte checked.')))
 writepack('dune-01')
 print('mobile',len(snapshot),len(after),lp.hashfile(folder/'receipt.json'))
if __name__=='__main__':
 import sys
 for mode in sys.argv[1:]:{'stock':stock,'resolve':inspect_stock,'mobile':mobile}[mode]()
