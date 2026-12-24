"""Test-only co-load of three already measured actor-local overlays. No worktree writes."""
from escort_pairs import *
from scoped_resolution import resolve,emit
from pathlib import Path
import json,subprocess,sys
name='joint-01'
folder=D/name
labels=('td-rifle-02-flat','escort-armor-01','escort-flak-01')
subjects={GL,GN,te,bu,recon,w,wm}
def build():
 files={};data={};new={};actors={};patch=b''
 for tag1 in labels:
  root=D/tag1;rec=jload(root/'receipt.json');res=jload(root/'resolved.json')
  assert rec['head']==mc.expect[1]and rec['source_zip']==mc.expect[2] and rec['forward']and rec['reverse']and not rec['approved_for_intake']
  assert mc.h((root/'change.patch').read_bytes())==rec['patch']
  assert not set(files)&set(rec['files'])and not set(actors)&set(res['actor_changes'])and not set(new)&set(res['additions'])
  assert res['weapon_changes']=={}
  actors.update(res['actor_changes']);new.update(res['additions']);files.update(rec['files'])
  for path,hashes in rec['files'].items():
   assert mc.canon((root/'before'/path).read_bytes())==mc.canon(mc.baseline(path))
   for phase in ('before','after'):
    b=(root/phase/path).read_bytes();assert mc.h(b)==hashes[phase];mc.save_copy(folder,phase,path,b)
  data[tag1]={q:lp.hashfile(root/q)for q in ('receipt.json','resolved.json','change.patch')}
  patch+=(root/'change.patch').read_bytes()
 assert len(files)==12 and set(actors)==subjects and len(new)==7
 strict(folder/'change.patch',patch)
 for phase,flags in (('before',[]),('after',['--reverse'])):
  subprocess.run(['git','--no-optional-locks','-C',str(folder/phase),'apply','--check','--whitespace=error',*flags,str(folder/'change.patch')],check=True,capture_output=True)
 strict(folder/'receipt.json',jsonb(dict(files=files,head=mc.expect[1],source_zip=mc.expect[2],patch=mc.h(patch),forward=True,reverse=True,scope='Exact diagnostic co-load on frozen 59 only. No intake. Includes legacy Water/Concrete reach, promotion and sonic transitions outside the test. Do not extend beyond the trial.',arm='joint',modules=data,approved_for_intake=False)))
 print('reversible',mc.h(patch))
 _,out=resolve(name,actors,(),new)
 assert out['actor_changes']==actors and out['additions']==new
 out['controls']=data;emit(name,out)
 print('resolved',lp.hashfile(folder/'resolved.json'))
def tests():
 koda='ixian_heavykodatank'
 yield 'fixed',K,koda,'intended','Exact 16x200 vs 3x1100 W3-08 reversal. Credit stock only. Check survivors in each orientation and geometry.'
 yield 'fixed',L,'ra1_allies_ranger','control','Unchanged TD02 control, no actor or price credit.'
 yield 'fixed',gun,L,'intended','Keep 500 escort vs independent line with both actors unchanged.'
 for n in [te,bu,recon,w,wm]:
  for b in [GL,GN]:
   yield 'combined'if n in flak else 'rifle-light',n,b,'intended','Does equal spend let the anti-personnel vehicle clear the line in both starts? Scouts have no altered Flak damage. Both Wolverine and rifle damage change here.'
 for n in [w,wm]:
  yield 'walker-only',n,TL,'intended','Original independent rifle. Only Wolverine damage changes.'
 for n,rocket1 in [(te,S1),(bu,K),(recon,U),(w,B),(wm,B)]:
  yield 'launcher',n,rocket1,'counter'if n not in flak else 'peer','Watch anti-vehicle response. Flak Bazooka is also infantry so this is a two-job contest. Keep Army price scope explicitly separate.'
 for n,veh in [(te,GT),(bu,NL),(recon,dev),(w,GT),(wm,GT)]:
  yield 'armor',n,veh,'counter','Medium or Heavy tank should defeat an anti-infantry vehicle. No crystal field. Two Wolverine comparisons unchanged.'
 for n,enemy in [(GL,gun),(GN,gun),(GL,NB),(GN,GH),(GL,'ra1_allies_mediumtank'),(GN,GT)]:
  yield 'rifle-armor',n,enemy,'counter','Check Medium walker, Scout and Heavy against the altered rifle, preserving useful attrition. Count timeouts explicitly.'
 for n,b in [(GL,cb),(GN,G1),(GL,B)]:
  yield 'rifle-specialist',n,b,'intended','Keep Heavy, None and Flak infantry on their stock damage branches. Compare initial damage separately from firing order.'
 for n in [recon,w]:
  yield 'air',n,GO,'intended'if n==recon else'counter','Retain promoted Recon AA and Wolverine vulnerability. Verify acquisition and real aircraft state.'
def pairs(save=False):
 cases=[];orders=[];notes=[];seen=set()
 for group,n,b,role,note in tests():
  key=frozenset((n,b));assert key not in seen;seen.add(key)
  row=matchrow(n,b,role,note,'both_ai',group)
  if not row:
   print('invalid',group,n,b);continue
  if not lock(n,b) or not lock(b,n):print('one-way',n,b,lock(n,b),lock(b,n))
  assert lock(b,n)and (lock(n,b)or (n,b)==(w,GO))
  assert attrs(n)['ai']==attrs(b)['ai']=='AttackAnything'
  assert 20*abs(row['subject_spend']-row['opponent_spend'])<=min(row['subject_spend'],row['opponent_spend'])
  if b=='ixian_heavykodatank':assert (row['subject_count'],row['opponent_count'])==(16,3)
  cases.append(row)
  orders.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='matched_frozen_stock',rounds='',control_sha256='',control_seed='',subject_spend=row['subject_spend'],opponent_spend=row['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
  notes.append(dict(actor_id=n,opponent=b,role=role,group_id=group,altered_ids='|'.join(sorted(subjects&key)),gate_a=r[n]['prerequisites'],gate_b=r[b]['prerequisites'],tags_a='|'.join(lock(n,b)),tags_b='|'.join(lock(b,n)),intent=note))
 print('questions',len(cases),Counter(x['group_id']for x in notes))
 assert len(cases)==len(seen)==36
 if save:
  folder.mkdir(exist_ok=True)
  casefile(folder,cases);strict(folder/'stances.csv',encode(orders));strict(folder/'matchup.csv',encode(notes))
  strict(folder/'order.json',jsonb(dict(arm='joint-01',files={x:lp.hashfile(folder/x)for x in ['pairs.csv','stances.csv','ids.txt','matchup.csv','receipt.json','resolved.json','change.patch']},seed='Driver-selected, same on each arm',baseline='d9bca9e2fa09800d only. Exact original HP, cost, ownership, tech defaults, garrison and ranks. Check actual mounts, 12 paths, 7 weapon replacements. Hold if any extra overlay.',trial='One control and one co-loaded 144-round run. Real bot default stances. Gap 4 and 12, both orientations, same seat and counts, 1250 ticks. No pre-order damage. First divergence bounds causal timing comparisons.',acceptance='Keep final HP, first incoming and outgoing, contact times, kills, timeouts. Original prices unchanged. Check preserved launcher, rifle specialization, AA, Heavy and Medium exposure. Review weak margin even at 4/4. Ranger, Tank Killer and Walker in scope for recheck. Not a price or promotion signoff.',limitations='Mixed changes in four Wolverine-on-TD pairs. Prior individual arms inform interpretation but do not form matched counterfactuals for this seed. Vehicle-vs-Flak scout attack unchanged. No delivery credit for HoldFire+AttackMove. Protected buildings, water, cargo, upgrades and human defaults require separate evidence.')) )
if __name__=='__main__':
 if 'build'in sys.argv:build()
 pairs('write'in sys.argv)
