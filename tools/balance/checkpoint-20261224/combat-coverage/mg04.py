from escort_trial import *
from scoped_resolution import resolve,emit
from wave3_buffer import guard
prior=D/'army-03';label='army-04';p=D/label;n='army_machinegunner';value=54000
def build():
 reg=jload(prior/'receipt.json');files={};patch=b'';increment=b''
 def diff(f,a,b):
  return b''.join(line if line.endswith(b'\n')else line+b'\n\\ No newline at end of file\n'for line in difflib.diff_bytes(difflib.unified_diff,mc.canon(a).splitlines(True),mc.canon(b).splitlines(True),('a/'+f).encode(),('b/'+f).encode()))
 for f,h in reg['files'].items():
  a,b=[mc.read(prior/q/f)for q in ('before','after')]
  assert mc.h(a)==h['before']and mc.h(b)==h['after']
  if f.endswith('infantry.yaml'):
   s=mc.canon(b).decode();v=mc.eol_like(b,mc.part(s,n,[('\t\tHP: 36000\n','\t\tHP: 54000\n')]))
  else:v=b
  for part,t in [('before',a),('after',v),('current',b)]:mc.save_copy(p,part,f,t)
  files[f]=dict(before=mc.h(a),after=mc.h(v));patch+=diff(f,a,v);increment+=diff(f,b,v)
 assert [s for s in increment.splitlines()if s.startswith((b'+\t',b'-\t'))]==[b'-\t\tHP: 36000',b'+\t\tHP: 54000']
 for filename,bits,source in [('change.patch',patch,'before'),('from-03.patch',increment,'current')]:
  strict(p/filename,bits)
  for q,args in [(source,[]),('after',['--reverse'])]:
   subprocess.run(['git','--no-optional-locks','-C',str(p/q),'apply','--check','--whitespace=error',*args,str(p/filename)],check=True,capture_output=True)
 strict(p/'receipt.json',jsonb(dict(reg,files=files,patch=mc.h(patch),increment=mc.h(increment),approved_for_intake=False,scope='Army03 versus 04 only. Field HP stress diagnostic. No deployment.',evidence=['army-03/receipt.json','army-03/resolved.json','../foreman/army-cabal-trial/proof.json'])))
 group=[GL,'td_nod_minigunner',L,TL,'ra1_allies_rifleinfantry','tkm_rifleman',G1,'td_nod_rocketsoldier']
 bad=[GT,NL,'td_gdi_humvee','td_nod_buggy',gun,'ts_gdi_wolverine']
 spec=[(n,group,bad,[],'Three MG at 1680 vs 16 GDI or 13 Nod. Preserve launchers, scout and armor response, TS and RA controls.')]
 guard(spec,p)
 pairs=[];orders=[]
 for opp in group+bad:
  role='intended' if opp in group else'counter'
  a=matchrow(n,opp,role,spec[0][-1],'both_ai','line')
  assert a and lock(n,opp)and lock(opp,n)and attrs(n)['ai']==attrs(opp)['ai']=='AttackAnything'
  pairs.append(a)
  orders.append(dict(actor_id=n,opponent=opp,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='army-03',rounds='',control_sha256='',control_seed='',control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor='',subject_spend=a['subject_spend'],opponent_spend=a['opponent_spend']))
 casefile(p,pairs);strict(p/'stances.csv',encode(orders));strict(p/'subject-overrides.csv',mc.read(prior/'subject-overrides.csv').replace(b'36000',b'54000'))
 strict(p/'experiment.json',jsonb(dict(baseline='army-03 after, 36000 HP. Use same original Bazooka text parent as in 03. No CABAL or TD rifle trial.',treatment='army-04 after, 54000 HP. Same price 560, sight, range, spread, prone modifiers and field weapon as 03. No independent damage increase.',question='All four 03 close starts lost, three of four long starts won. Check whether front-loaded loss of firing bodies explains close failure. Extra HP is a deliberately high bracket. Do not adopt on win count.',design='56 starts per arm. Same seed, true AI stances, gap 4 and 12 both sides. Record first MG loss, enemy dead at that time, first impact, survivor HP and timeouts. Require clear line wins, preserve scout and tank defeats. Watch ability to overpower established specialist counters. Do not label Wolverine decisive.',risk='54000 Plate is a survivability probe. At 96.4 HP per credit it exceeds the 440 Flak Army Bazooka at 68.2. Prefer smaller gain if strong. Do not infer stronger single-target damage. No other Army upgrade or cargo credit.',sha={k:lp.hashfile(p/k)for k in ['receipt.json','pairs.csv','stances.csv','subject-overrides.csv']})))
 print('review',mc.h(patch))
def verify():
 rs,delta=resolve(label,['army_bazooka',n],new_weapons=['armymen_machinegunner_field'])
 prev=jload(prior/'resolved.json')
 assert delta['actor_changes'].pop('army_bazooka')==prev['approved_parent_actor']
 delta['approved_parent_actor']=prev['approved_parent_actor']
 prev['actor_changes'][n]['/Health/HP'][1]=str(value)
 for k in ('actor_changes','weapon_changes','additions'):assert delta[k]==prev[k]
 assert rs.resolve(n).get('Armament@GARRISONED','Weapon')=='armymen_machinegunner_machinegun'
 emit(label,delta)
if __name__=='__main__':build();verify()
