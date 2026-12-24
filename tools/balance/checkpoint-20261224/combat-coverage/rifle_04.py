from escort_trial import *
import armor_split as prior
from wave3_buffer import guard
from escort_pairs import te,bu,w
from scoped_resolution import resolve,emit
team=[L,TL,'ra1_allies_rifleinfantry','ra1_soviets_rifleinfantry','tkm_rifleman','asianalliance_militia']
name='rifle-escort-04';p=D/name
md={n:(A[n]['Armament@PRIMARY']['Weapon'],dict(Scout=24,Light=20),'_trial04_'+n)for n in team}
def model(n,wd,delta):
 if W[wd]['Warhead@Bullet_Light'].get('InvalidTargets')=='Air':return prior.projection(n,wd,delta)
 return projected(wd,'Vehicle',delta)
def build():
 patch=b'';rec={};effects=[]
 for n,(wd,delta,suf) in md.items():
  fresh=wd+suf
  ip=A[n]['__source'].split(':')[0];wp=ip.replace('infantry.yaml','weapons.yaml')
  want,ks=model(n,wd,delta)
  data=want[ks[0]]
  assert [data['Versus'][s]for s in delta]==['156','118']and [data['PercentageVersus'][s]for s in delta]==['12','9']
  effects.append(dict(actor=n,source=wd,trial=fresh,stock_range=W[wd]['Range'],original=data['Damage'],burst=W[wd].get('Burst',1),reload=W[wd]['ReloadDelay'],alternate='|'.join(q['Weapon']for k,q in TT[n].items()if k.startswith('Armament')and k!='Armament@PRIMARY'),restriction='Enemy Vehicle minus Air, Water, Structure and Infantry. Scout 156 to 24, Light 118 to 20. Medium, Heavy, Shields and percentage untouched.'))
  for path in [ip,wp]:
   ref=mc.read(mc.pathsafe(path));assert mc.canon(ref)==mc.canon(mc.baseline(path)),path
   s=mc.canon(ref).decode('utf8')
   if path==ip:
    if n==L:
     key='\tInherits@SERETraining: ^SERETraining\n'
     t=mc.part(s,n,[(key,key+'\tArmament@PRIMARY:\n\t\tWeapon: '+fresh+'\n')])
    else:
     key='\tArmament@PRIMARY:\n\t\tWeapon: '+wd+'\n'
     t=mc.part(s,n,[(key,key.replace(wd,fresh))])
   else:t=s.rstrip('\n')+'\n\n# Private diagnostic copy. No shared weapons or other consumers modified.\n'+fresh+':\n'+encode_node(want)
   after=mc.eol_like(ref,t)
   assert path not in rec
   rec[path]=dict(before=mc.h(ref),after=mc.h(after))
   for ph,blob in [('before',ref),('after',after)]:mc.save_copy(p,ph,path,blob)
   patch+=b''.join(a if a.endswith(b'\n')else a+b'\n\\ No newline at end of file\n'for a in difflib.diff_bytes(difflib.unified_diff,mc.canon(ref).splitlines(True),mc.canon(after).splitlines(True),('a/'+path).encode(),('b/'+path).encode()))
 strict(p/'change.patch',patch);strict(p/'deltas.csv',encode(effects))
 for stage,more in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','--no-optional-locks','-C',str(p/stage),'apply','--check','--whitespace=error',*more,str(p/'change.patch')],check=True,capture_output=True)
 strict(p/'receipt.json',jsonb(dict(files=rec,patch=mc.h(patch),forward=True,reverse=True,head=mc.expect[1],source_zip=mc.expect[2],scope='Separate six field weapon clones in own manifests. Frozen 59 only. Unmodified TD, TSE1, upgrades, garrisons and vehicle weapons. No adoption.',approved_for_intake=False)))
 print(mc.h(patch))
def cases():
 spec=[];tags=[];rows=[];orders=[]
 for n in team:
  vehicles=[te if n!='tkm_rifleman'else 'td_nod_buggy',bu if n!=TL else 'td_gdi_humvee',w if n!=L else 'td_nod_buggy']
  if n==L:vehicles[2]='ts_gdi_wolverine'
  if n=='tkm_rifleman':vehicles[0]='td_gdi_humvee'
  if n==TL:vehicles[1]='ra1_allies_ranger'
  if n==L:vehicles[2]='scrin_seeker'
  opps=vehicles+[gun,GT]
  note='First three assess stock Scout/Light escorts. Walker, Battle Tank and Army launcher preserve stock damage. Keep air, structures and support excluded.'
  spec.append((n,[B],opps,[],note))
  for b in opps+[B]:
   role='intended' if b==B else'counter'
   row=matchrow(n,b,role,note,'both_ai','rifle-escort')
   assert row and lock(n,b)and lock(b,n)and attrs(n)['ai']==attrs(b)['ai']=='AttackAnything',(n,b)
   assert 20*abs(row['subject_spend']-row['opponent_spend'])<=min(row['subject_spend'],row['opponent_spend'])
   rows.append(row)
   tags.append(dict(actor_id=n,opponent=b,armor=r[b]['armor'],relevant=b in vehicles,role=role,gate_a=r[n]['prerequisites'],gate_b=r[b]['prerequisites'],note='Seeker is a Light armor exposure control, no default anti-infantry win requirement.'if b=='scrin_seeker'else note))
   orders.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='stock',rounds='',control_sha256='',control_seed='',control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor='',subject_spend=row['subject_spend'],opponent_spend=row['opponent_spend']))
 assert len(rows)==len({frozenset((t['actor_id'],t['opponent']))for t in tags})==36
 assert all(x['armor']in ['Scout','Light']for x in tags if x['relevant'])
 guard(spec,p);casefile(p,rows);strict(p/'stances.csv',encode(orders));strict(p/'matchup.csv',encode(tags))
def verify():
 prior.config=lambda label:md
 old=prior.projection
 prior.projection=lambda n,wd,delta:old(n,wd,delta)if W[wd]['Warhead@Bullet_Light'].get('InvalidTargets')=='Air'else projected(wd,'Vehicle',delta)
 prior.verify(name)
 strict(p/'order.json',jsonb(dict(files={q:lp.hashfile(p/q)for q in ['deltas.csv','receipt.json','resolved.json','masks.csv','change.patch','pairs.csv','stances.csv','safety.csv','matchup.csv']},method='Two 144-start maps. Stock then twelve after files on frozen stock only. Do not combine with scout or joint trials. Both native bot stances, cap 1250, gaps 4 and 12 each direction. No pre-order damage or survivors.',interpretation='18 proposed exposure and 18 control questions. Separate TS shared base, RA1 carbines, TKM long reload, Asian elite switch. Marginal finishes and timeouts remain unresolved. Keep armor pressure against Medium and Heavy under review separately. No transfer or upgrade inference.')))
if __name__=='__main__':build();cases();verify()
