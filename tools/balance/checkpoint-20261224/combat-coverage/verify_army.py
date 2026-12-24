from scoped import *
from common import A,W,traits,field,vals
from extract import reduced,flat
sys.path.insert(0,str(mobile/'tools/audit'))
from miniyaml import Ruleset,load_fluent_keys
class Active(Ruleset):
 def _merge_files(self,paths):
  if paths is self.manifest.sequences:return {}
  return super()._merge_files(paths)
def diff(a,b,pre=''):
 if not isinstance(a,dict)or not isinstance(b,dict):
  return {} if a==b else {pre:[a,b]}
 return {z:v for k in sorted(set(a)|set(b))for z,v in diff(a.get(k),b.get(k),pre+'/'+k).items()}
def run(which):
 rs=Active(mobile);changed={};weapons={};other={}
 for k,x in A.items():
  r=rs.resolve(k);now=reduced(r)
  old={k:v for k,v in x.items()if not k.startswith('__')}
  newtraits=set(y.key.split('@')[0]for y in r.children)
  d=diff(old,now)
  if traits(k)!=newtraits:d['traits']=sorted(traits(k)^newtraits)
  if d:changed[k]=d
 for k,x in W.items():
  w=rs.resolve_weapon(k);now=flat(w)
  old={k:v for k,v in x.items()if not k.startswith('__')}
  d=diff(old,now)
  if d:weapons[k]=d
 new=[k for k in rs.weapons if not k.startswith(('^','$','-')) and k not in W]
 old='armymen_machinegunner_machinegun';newfield='armymen_machinegunner_field'
 assert new==[newfield],new
 assert not weapons,list(weapons)[:4]
 assert set(changed)=={'army_machinegunner','army_bazooka','army_biplane','army_plane'},list(changed)[:6]
 assert 'actor_e3.description'in load_fluent_keys(rs.manifest.fluent)
 for n in ('army_plane','army_biplane'):
  assert len(changed[n])==1 and '/AutoTargetPriority@VEHICLE'in changed[n]
 assert rs.resolve('army_machinegunner').get('Armament@GARRISONED','Weapon')==old
 assert rs.resolve('army_machinegunner').get('Armament@PRIMARY','Weapon')==newfield
 assert all(c.get('Weapon')!=newfield for n in A if n!='army_machinegunner' for c in rs.resolve(n).children if 'Armament'in c.key)
 diffw=diff(flat(rs.resolve_weapon(old)),flat(rs.resolve_weapon(newfield)))
 extra=set()
 if which=='army-02':
  extra={'/ReloadDelay','/Burst','/BurstDelays','/Warhead@Concrete/Damage','/Warhead@Bullet_Medium_Flat/InvalidTargets','/Warhead@Bullet_Medium_Flat/Damage','/Warhead@Infantry'}
  assert extra<=set(diffw),set(diffw)
  neww=flat(rs.resolve_weapon(newfield));main=neww['Warhead@Bullet_Medium_Flat'];inf=neww['Warhead@Infantry']
  assert main['InvalidTargets']=='Air, Infantry' and inf['InvalidTargets']=='Air' and inf['ValidTargets']=='Infantry'
  assert inf['$']=='AreaDamage' and 'PercentageScale' not in inf
  assert len(inf['Range'].split(','))==len(inf['Falloff'].split(','))==4
  assert int(main['Damage'])*2==int(W[old]['Warhead@Bullet_Medium_Flat']['Damage'])
  assert json.loads(read(ROOT/'army-01'/'resolved.json'))['actor_changes']==changed
 assert all(p in extra or p.startswith(('/Warhead@Bullet_Medium_Flat/Versus/','/Warhead@Bullet_Medium_Flat/PercentageVersus/'))for p in diffw)
 report={'at':time(),'active_actors':len(A),'existing_weapons':len(W),'actor_changes':changed,'new_field_delta':diffw,'existing_weapons_unchanged':True,'garrison_unchanged':True,'fluent_key_present':True}
 write_new(ROOT/which/'resolved.json',json.dumps(report,indent=2).encode())
 print('Checked',len(A),len(W),sorted(changed),len(diffw),'changes in the new field weapon')
if __name__=='__main__':run(sys.argv[1])
