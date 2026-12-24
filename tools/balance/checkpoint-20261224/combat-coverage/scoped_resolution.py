"""Verify packs individually against the unmodified 59-path reference, including inherited consumers."""
from verify_army import Active,Ruleset,flat,reduced,diff
from mobile_changes import *
from common import A,W,traits,field,vals
def overlays(which):
 assert re.fullmatch('[a-z0-9-]+',which)
 path=ROOT/which
 receipt=json.loads(read(path/'receipt.json'))
 expected=receipt['files']
 assert h(read(path/'change.patch'))==receipt['patch']
 substitutes={}
 st=before_check()
 other=set(st)-set(arc.namelist())
 for p in list(arc.namelist())+list(other):
  if not p.startswith('mods/cameo/') or not p.endswith('.yaml'):continue
  cur=read(pathsafe(p))
  if canon(cur)==canon(baseline(p)):continue
  choice=next((q for q in sorted(ROOT.glob('*/before/'+p)) if canon(read(q))==canon(baseline(p))),None)
  assert choice,p
  substitutes[p]=choice
 for p,v in expected.items():
  assert h(read(path/'before'/p))==v['before']
  if p in receipt.get('integrated_parents',{}):
   assert json.loads(read(base/'foreman/intake/army-bazooka-01/applied.json'))['paths'][p]['after']==v['before']==receipt['integrated_parents'][p]
  else:assert canon(read(path/'before'/p))==canon(baseline(p)),p
  alt=path/'after'/p;assert h(read(alt))==v['after'];substitutes[p]=alt
 class Alternative(Active):
  def _merge_files(self,paths):
   if paths is self.manifest.sequences:return {}
   return Ruleset._merge_files([substitutes.get(p.relative_to(mobile).as_posix(),p)for p in paths])
 return Alternative(mobile)
def resolve(which,actors,changed_weapons=(),new_weapons=()):
 rs=overlays(which);actor_delta={};weapon_delta={}
 assert {n.lower() for n in rs.actors if not n.startswith(('^','$','-'))}==set(A)
 for n,x in A.items():
  obj=rs.resolve(n);old={k:v for k,v in x.items()if not k.startswith('__')}
  comp=reduced(obj);d=diff(old,comp)
  keys={y.key.split('@')[0]for y in obj.children}
  if traits(n)!=keys:d['traits']=sorted(traits(n)^keys)
  if d:actor_delta[n]=d
 for k,x in W.items():
  f=rs.resolve_weapon(k);assert f
  old={k:v for k,v in x.items()if not k.startswith('__')}
  d=diff(old,flat(f))
  if d:weapon_delta[k]=d
 new={k for k in rs.weapons if not k.startswith(('^','$','-')) and k not in W}
 assert set(actor_delta)==set(actors),list(actor_delta)[:12]
 assert set(weapon_delta)==set(changed_weapons),list(weapon_delta)[:12]
 assert new==set(new_weapons),new
 data=dict(active_actors=len(A),active_weapons_base=len(W),actor_changes=actor_delta,weapon_changes=weapon_delta,additions={n:flat(rs.resolve_weapon(n))for n in sorted(new)},scope='Resolved actor trait inventory, operational fields and all concrete weapons. Static Python resolver. Native utility and runtime checked separately.')
 print(which,sorted(actor_delta),sorted(weapon_delta),new)
 return rs,data
def emit(which,data):
 write_new(ROOT/which/'resolved.json',(json.dumps(data,indent=1,sort_keys=True)+'\n').encode())
def cabal():
 w='cabal-01'
 rs,data=resolve(w,['cabal_dissolver','cabal_rocketcyborg'])
 for n,x in data['actor_changes'].items():
  assert all(k=='traits' or k.startswith(('/AutoTarget','/AttackMove/'))for k in x),x
  aa=n=='cabal_rocketcyborg'
  for tag in ['DEFAULT','ATTACKANYTHING']:
   types={t.strip()for t in rs.resolve(n).get('AutoTargetPriority@'+tag,'ValidTargets').split(',')}
   assert 'Vehicle'in types and ('Air'in types)==aa
  print(n,list(x))
 emit(w,data)
def cabal02():
 w='cabal-02'
 rs,data=resolve(w,['cabal_dissolver','cabal_rocketcyborg'])
 assert data['actor_changes']['cabal_dissolver']==json.loads(read(ROOT/'cabal-01'/'resolved.json'))['actor_changes']['cabal_dissolver']
 assert data['actor_changes']['cabal_rocketcyborg']=={'/AutoTargetPriority@AIR':[None,{'$':'','ValidTargets':'Air','InvalidTargets':'NoAutoTarget'}]}
 emit(w,data)
if __name__=='__main__':cabal02()
