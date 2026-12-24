import sys,pathlib
wt=pathlib.Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-defenses')
sys.path.insert(0,str(wt/'tools'/'audit'))
from miniyaml import Ruleset
rs=Ruleset(wt)
actor=rs.resolve('steelconsortium_bfg10000')
assert actor is not None

def child(node,key):
    return next((x for x in node.children if x.key==key),None)
def pairs(node):
    return [(x.key,x.value,[(y.key,y.value) for y in x.children]) for x in node.children]
fire=child(actor,'FireArmamentPower')
assert fire is not None
arm=child(fire,'ArmamentName')
print('active actor source',actor.file,actor.line)
print('build prerequisites',child(child(actor,'Buildable'),'Prerequisites').value)
print('resolved FireArmamentPower children',pairs(fire))
print('ArmamentName scalar',repr(arm.value),'nested children',[(x.key,x.value) for x in arm.children])
print('top-level FireArmamentPower Prerequisites',child(fire,'Prerequisites'))
print('cost',child(child(actor,'Valued'),'Cost').value,'dimensions',child(child(actor,'Building'),'Dimensions').value)
print('active Consortium rules included',any(str(p).lower().endswith('consortium/yaml/buildings.yaml') for p in rs.manifest.rules))
