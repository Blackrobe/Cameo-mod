import escort_trial as et
from full_reach import all_traits
n='cabal_heavyreaper'
et.TT.update({i:v for i,v in all_traits()if i==n})
label='reaper-ground-01'
et.modules[label]=({n:('CabalHeavyReaperMissiles',{'Scout':179,'Medium':167})},'Vehicle','_ground01')
original=et.arms0
def fieldarms(i):
 return (arm for arm in original(i) if arm[0]=='Armament')
et.arms0=fieldarms
def split(old,group,changes):
 assert old['ValidTargets']=='Ground, Water' and old['InvalidTargets']=='Air' and old['ValidRelationships']=='Ally, Neutral, Enemy'
 keep='Water, Structure, Infantry'
 ground=dict(old,ValidTargets='Ground',InvalidTargets='Air, '+keep)
 return [dict(old,ValidTargets=keep),dict(ground,InvalidTargets='Air, '+keep+', Vehicle'),dict(ground,ValidRelationships='Ally, Neutral',ValidTargets='Vehicle'),dict(ground,ValidRelationships='Enemy',ValidTargets='Vehicle',Versus=dict(old['Versus'],**{k:str(v)for k,v in changes.items()}))]
et.makewin=split
et.materialize(label)
et.verification(label)
