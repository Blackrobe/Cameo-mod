"""Two private Corrino weapons. No code, economic or common warhead changes."""
from mobile_changes import *
from role_pairs import matchrow
wpath='mods/cameo/ContentPacks/D2k/Corrino/yaml/weapons.yaml'
ipath=wpath.replace('weapons.yaml','infantry.yaml')
batch='corrino-01'
keys=['corrino_sardaukar_berserker_axe','corrino_sardaukar_sword']
ids=['corrino_sardaukar_berserker','corrino_sardaukar_sword']
prior_names=['army-01','army-02','cabal-01','cabal-refinement','harkonnen-death-01','army-03-step','death-siblings-mobile-copy']
def proposal():
 t=text(wpath)
 old='\tInherits: ^Warhead_Melee_Heavy\n'
 for key,damage,delay in zip(keys,[32000,24000],[20,15]):
  upd=old+f"""\tProjectile: InstantHit
\tRange: 1c512
\tReloadDelay: {delay}
\tWarhead@Melee_Heavy:
\t\tDamage: {damage}
\t\tPercentageScale: 0
\t\tVersus:
\t\t\tScout: 8
\t\t\tLight: 8
\t\t\tMedium: 6
\t\t\tHeavy: 5
\t\t\tSuperheavy: 4
\t\t\tWood: 6
\t\t\tSteel: 5
\t\t\tConcrete: 4
"""
  t=part(t,key,[(old,upd)])
 inf=text(ipath)
 for n,k in zip(ids,keys):
  oldarm=f"""\tArmament@GARRISONED:
\t\tName: garrisoned
\t\tWeapon: {k}
\t\tMuzzleSequence: garrison-muzzle
\t\tMuzzlePalette: d2keffect
"""
  inf=part(inf,n,[(oldarm,'')])
 return {wpath:t,ipath:inf}
def cases():
 rows=[]
 for a in ids:
  for b in ['td_gdi_minigunner','td_nod_minigunner','ts_gdi_lightinfantry']:
   rows.append(matchrow(a,b,'intended','Get into contact and kill rifle infantry decisively including the long adverse start.','melee','line infantry'))
  for b in ['ts_gdi_wolverine','td_gdi_battletank']:
   rows.append(matchrow(a,b,'counter','Wolverine counters exposed infantry. Battle Tank checks Heavy armor vulnerability and hard-target damage control.','melee','vehicle'))
  rows.append(matchrow(a,'wc2_orcs_grunt','peer','Compare equal cost conventional contact infantry at 600. No forced parity.','melee','melee'))
 assert all(rows);return rows
def proof():
 from scoped_resolution import resolve,emit,flat,W,A,traits
 rs,data=resolve(batch,ids,changed_weapons=keys)
 for n,key in zip(ids,keys):
  old=W[key];x=flat(rs.resolve_weapon(key))
  assert 'Projectile'not in old and x['Projectile']=='InstantHit'
  assert x['Range'] in ('1c512','1536') and x['ValidTargets']==old['ValidTargets']=='Ground',(x['Range'],x['ValidTargets'])
  wh=x['Warhead@Melee_Heavy'];ow=old['Warhead@Melee_Heavy']
  assert wh['PercentageScale']=='0'and wh['Spread']==ow['Spread']=='1'
  assert wh['ValidTargets']==ow['ValidTargets']=='Ground'
  assert int(wh['Damage'])/int(x['ReloadDelay'])==1600
  assert all(k.startswith(('/Projectile','/ReloadDelay','/Range','/Warhead@Melee_Heavy/Damage','/Warhead@Melee_Heavy/PercentageScale','/Warhead@Melee_Heavy/Versus/'))for k in data['weapon_changes'][key])
  uses=[(a,k)for a,actor in A.items()for k,v in actor.items()if isinstance(v,dict)and v.get('Weapon')==key]
  assert set(uses)=={(n,'Armament@GARRISONED'),(n,'Armament@PRIMARY')},uses
  assert set(data['actor_changes'][n])=={'/Armament@GARRISONED'},data['actor_changes'][n]
  assert 'Armament@GARRISONED' not in flat(rs.resolve(n))
  assert flat(rs.resolve(n))['Armament@PRIMARY']==A[n]['Armament@PRIMARY']
  assert flat(rs.resolve(n))['Passenger']==A[n]['Passenger']
  assert A[n]['Valued']['Cost']=='600'
  print(n,uses,sorted(t for t in traits(n)if 'Range' in t))
 emit(batch,data)
if __name__=='__main__':
 rows=cases()
 if 'check'in sys.argv:proof()
 elif 'write'in sys.argv:
  prior=prior_hashes(*prior_names);save_delta(batch,proposal(),prior);casefile(ROOT/batch,rows)
 else:print(len(rows),len(proposal()[wpath]))
