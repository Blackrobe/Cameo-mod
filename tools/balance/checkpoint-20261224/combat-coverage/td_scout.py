"""Causal contrast on the two TD rifle and vehicle pairs, plus unchanged non-TD anchors."""
from mobile_changes import *
from corrino_trial import prior_names
from role_pairs import matchrow,A,W,arms,field,price
label='td-scout-01'
root='mods/cameo/ContentPacks/TiberianDawn/'
rifles=['td_gdi_minigunner','td_nod_minigunner']
cars=['td_gdi_humvee','td_nod_buggy']
mounted=['td_gdi_humvee_machinegun','td_gdi_humvee_machinegun_ap','td_nod_buggy_machinegun']
fieldguns=[r+'_minigun_field'for r in rifles]
def edit():
 changes={}
 for team,r,car,gun in zip(['GDI','Nod'],rifles,cars,fieldguns):
  ip=root+team+'/yaml/infantry.yaml';wp=root+team+'/yaml/weapons.yaml'
  original=gun[:-6];pref='\tArmament@PRIMARY:\n\t\tWeapon: '
  inf=part(text(ip),r,[(pref+original+'\n',pref+gun+'\n')])
  if team=='GDI':
   s='E1: #map import compatibility\n\tInherits: td_gdi_minigunner\n'
   assert inf.count(s)==1
   inf=inf.replace(s,s+pref+original+'\n')
  w=text(wp)
  base=original+':\n'
  assert w.count('\n'+base)==1
  t=f"""{gun}:
\tInherits: {original}
\tWarhead@Bullet_Light:
\t\tVersus:
\t\t\tScout: 32
\t\tPercentageVersus:
\t\t\tScout: 3

"""
  w=w.replace('\n'+base,'\n'+t+base)
  for g in (n for n in mounted if n.startswith(car+'_')):
   ap=g.endswith('_ap')
   old='Bullet_Medium'if ap else 'Bullet_Light'
   existing=int(W[g]['Warhead@'+old]['Damage'])
   damage=18500 if team=='GDI'else 18000
   spread=100 if ap else 67
   vv=W[g]['Warhead@'+old]['Versus']
   armor='\n'.join('\t\t\t'+k+': '+str(round(existing*int(vv[k])/damage)) for k in ['Scout','Light','Medium','Heavy','Superheavy','Heroic','Shield','HAZMAT','COMPOSITE','BLAST','REFLECTOR','ARMOR','CyborgLight','CyborgMedium','CyborgHeavy','CyborgHeroic'])
   orig=f'\tWarhead@{old}:\n\t\tDamage: {existing}\n'
   repl=orig+f"""\t\tInvalidTargets: Infantry
\tWarhead@MountedGun: AreaDamage
\t\tValidTargets: Infantry
\t\tInvalidTargets: Air
\t\tValidRelationships: Ally, Neutral, Enemy
\t\tFriendlyFireDamage: 50
\t\tFriendlyFireSpread: 50
\t\tDamage: {damage}
\t\tSpread: {spread}
\t\tFalloff: 100, 0
\t\tDamageTypes: Prone75Percent, TriggerProne, ExplosionDeath
\t\tVersus:
\t\t\tNone: 105
\t\t\tFlak: 100
\t\t\tPlate: {85 if ap else 75}
{armor}
"""
   w=part(w,g,[(orig,repl)])
  changes[ip]=inf;changes[wp]=w
 return changes
def cases():
 rows=[];seen=set()
 def add(a,b,role,cell,t):
  assert frozenset((a,b))not in seen,(a,b)
  seen.add(frozenset((a,b)));r=matchrow(a,b,role,t,'causal',cell);assert r,(a,b)
  rows.append(r)
 for j,(r,c)in enumerate(zip(rifles,cars)):
  anti=['td_nod_rocketsoldier','td_gdi_rocketsoldier'][j]
  tank=['td_nod_lighttank','td_gdi_battletank'][j]
  add(c,rifles[1-j],'intended','both','Does the base anti-personnel car win both sides and positions against its opposing TD rifle?')
  for b in ('ts_nod_attackbuggy','ra1_allies_ranger','atreides_sandbike'):
   add(r,b,'counter','rifle-only','Changed rifle resistance test against unchanged dedicated scouts. Contrast rifle output, not just winner.')
  for b in ('ra1_allies_rifleinfantry','ts_gdi_lightinfantry','atreides_lightinfantry'):
   add(c,b,'intended','scout-only','Unchanged line infantry tests the mounted burst independently of modified rifles.')
  add(c,anti,'intended','scout-only','Unarmored rockets are dangerous to light armor. Check the trade, without forcing an automatic win.')
  add(r,anti,'intended','rifle-negative','Rifle anti-infantry role must be preserved against unmodified rockets.')
  add(c,tank,'counter','scout-negative','Expose Scout to tank cannon. No infantry branch should apply.')
  add(r,'ra1_allies_mediumtank','peer','rifle-negative','Hard-target exposure. No demand to win. Does not contribute to same-job peer pricing.')
  add(c,'ts_gdi_orcafighter','counter','scout-negative','Existing aerial exposure only. No increase in AA output.')
  add(c,'ts_nod_attackbuggy','peer','scout-negative','Scout mirror-class exchange. No infantry bonus on Scout armor vehicles.')
  add(c,'futuretech_missiledroid','peer','scout-negative','Flak vehicle control. Do not award mounted bonus to a non-infantry Flak target.')
 for a,b,r in [('ts_nod_attackbuggy','ts_gdi_lightinfantry','intended'),('ra1_allies_ranger','ts_gdi_lightinfantry','intended'),('atreides_sandbike','ra1_allies_rifleinfantry','intended'),('ts_nod_attackbuggy','ra1_allies_rifleinfantry','intended'),('ts_nod_rocketinfantry','ts_gdi_titan','intended'),('ts_gdi_titan','ts_nod_attackbuggy','intended'),('ra1_allies_rifleinfantry','ts_nod_rocketinfantry','intended'),('ts_gdi_wolverine','ra1_allies_rifleinfantry','intended')]:
  add(a,b,r,'unchanged','Both actors unchanged. Negative control for shared edits and RNG drift.')
 assert len(rows)==36
 return rows
def proof():
 from scoped_resolution import resolve,emit
 rs,data=resolve(label,rifles,changed_weapons=mounted,new_weapons=fieldguns)
 for n,gun in zip(rifles,fieldguns):
  delta=data['actor_changes'][n]
  assert delta=={'/Armament@PRIMARY/Weapon':[gun[:-6],gun]},delta
  old={k:v for k,v in W[gun[:-6]].items()if not k.startswith('__')}
  new=data['additions'][gun]
  from verify_army import diff
  assert diff(old,new)=={'/Warhead@Bullet_Light/Versus/Scout':['156','32'],'/Warhead@Bullet_Light/PercentageVersus/Scout':['12','3']},diff(old,new)
 for g,delta in data['weapon_changes'].items():
  assert set(delta)=={'/Warhead@MountedGun','/Warhead@Bullet_'+('Medium'if g.endswith('_ap')else 'Light')+'/InvalidTargets'},delta
  assert delta['/Warhead@MountedGun'][1]['ValidTargets']=='Infantry'
  consumers={n for n,a in A.items()for k,v in a.items()if isinstance(v,dict)and v.get('Weapon')==g}
  assert consumers=={next(n for n in cars if g.startswith(n+'_'))}
 emit(label,data)
if __name__=='__main__':
 if 'check'in sys.argv:proof()
 else:
  rows=cases();options=edit()
  if 'write'in sys.argv:
   prior=prior_hashes(*prior_names,'corrino-01','op2-crate-01')
   save_delta(label,options,prior)
   casefile(ROOT/label,rows)
  else:print(len(rows),list(options))
