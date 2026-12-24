from mg04 import *
import inspect
label='army-05';p=D/label
def sweep(b):
 s=mc.canon(b).decode()
 a=s.index('\tWarhead@Infantry: AreaDamage\n',s.index('\narmymen_machinegunner_field:\n'))
 e=s.index('\n\n',a)
 block=s[a:e]
 assert block.count('Ally, Neutral, Enemy')==1
 preserve=block.replace('Ally, Neutral, Enemy','Ally, Neutral')
 line=block.replace('Ally, Neutral, Enemy','Enemy').replace('Warhead@Infantry:', 'Warhead@EnemyInfantry:').replace('0, 448, 896, 1280','0, 448, 1024, 1280').replace('100, 100, 60, 0','100, 100, 90, 0')
 return mc.eol_like(b,s[:a]+preserve+'\n'+line+s[e:])
def prepare():
 src=inspect.getsource(build)
 src=src[:src.index("  if f.endswith('infantry.yaml')")]+"""  v=sweep(b)if f.endswith('weapons.yaml')else b
"""+src[src.index('  for part,t in'): ]
 src=src[:src.index(' assert [s for s in increment')]+src[src.index(' for filename,bits'): ]
 src=src[:src.index(' group=')].replace('Army03 versus 04 only. Field HP stress diagnostic.', 'Army03 versus 05 only. Enemy infantry falloff.') if ' group='in src else src[:src.index(" bad=")]
 src=src[:src.index(" print(")] if " print("in src else src
 exec(src,globals());globals()['build']()
 for k in ('stances.csv','safety.csv','pairs.csv'):strict(p/k,mc.read(D/'army-04'/k))
 strict(p/'subject-overrides.csv',mc.read(prior/'subject-overrides.csv'))
def check():
 rs,delta=resolve(label,['army_bazooka',n],new_weapons=['armymen_machinegunner_field'])
 prev=jload(prior/'resolved.json')
 assert delta['actor_changes'].pop('army_bazooka')==prev['approved_parent_actor']
 delta['approved_parent_actor']=prev['approved_parent_actor']
 t=prev['additions']['armymen_machinegunner_field']
 s=t['Warhead@Infantry']
 assert s['Range']=='0, 448, 896, 1280'and s['Falloff']=='100, 100, 60, 0'
 t['Warhead@EnemyInfantry']=dict(s,ValidRelationships='Enemy',Range='0, 448, 1024, 1280',Falloff='100, 100, 90, 0')
 s['ValidRelationships']='Ally, Neutral'
 for k in ('actor_changes','weapon_changes','additions'):assert delta[k]==prev[k],k
 assert rs.resolve(n).get('Armament@GARRISONED','Weapon')=='armymen_machinegunner_machinegun'
 emit(label,delta)
if __name__=='__main__':prepare();check()
