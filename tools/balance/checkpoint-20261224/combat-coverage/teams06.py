import mixed_challenge as mc
from teams01 import layout
from risk1042 import *
origin=D.parent/'foreman/field1312';dest=D/'combined-06'
rv='cabal_ravager';rc='cabal_rocketcyborg';di='cabal_dissolver';reap='cabal_cyborgreaper'
sk='scrin_seeker';w='scrin_gun_walker';bz='scrin_buzzers';ds='scrin_disintegrator';dv='scrin_devourer_tank'
bt='td_gdi_battletank';rs='td_gdi_rocketsoldier';mg='td_gdi_minigunner'
teams={'rocket':('cabal',{rc:1,rv:1}),'dissolve':('cabal',{di:1,rv:1}),'reaper':('cabal',{reap:2}),'dissolvers':('cabal',{di:3}),'tank':('td_gdi',{bt:1,rs:2}),'line':('td_gdi',{bt:1,mg:8}),'scrin':('scrin',{dv:1,ds:4,bz:3}),'hunt':('scrin',{sk:1,w:3}),'screen':('scrin',{ds:11,bz:5}),'cross':('cabal',{rc:1,di:2})}
mc.sources={'cabal':{n:'cabal_cyborgfactory' if n!=rv else 'cabal_mechfactory' for n in [rv,rc,di,reap]},'td_gdi':{bt:'td_gdi_weaponsfactory',rs:'td_gdi_barracks',mg:'td_gdi_barracks'},'scrin':{sk:'scrin_warp_gate',dv:'scrin_warp_gate',w:'scrin_warp_gate',ds:'scrin_portal',bz:'scrin_portal'}}
mc.camps={};mc.bundle_map=lambda:((k,v[0],v[1])for k,v in teams.items())
mc.ctx=origin;uids={v['uid']for v in readcsv(D/'review-1316/field.csv')}
mc.side_info=[v for v in readcsv(origin/'sides.csv')if v['uid']in uids];mc.meta=jload(origin/'match-index.json')
assert len(mc.side_info)==8 and all(lp.hashfile(origin/f)==s for f,s in mc.meta['files'].items())
import re
native=D.parent/'foreman/rules-reader/integration-04.json'
live=jload(native)['rules']
for n in [di,rc]:
 block=live[n];assert 'AttackMove:' in block and 'AutoTarget:' in block
 for k in list(A[n]):
  if k.startswith('AutoTarget'):del A[n][k]
 for t in re.split(r'(?m)(?=^[^\t\n ])',block):
  if t.startswith('AutoTarget'):
   k=t.split(':')[0];A[n][k]=dict(z.strip().split(': ',1)for z in t.splitlines()[1:]if ': 'in z)
 A[n]['__traits']='|'.join(sorted(traits(n)|{'AutoTarget','AutoTargetPriority','AttackMove'}))
 assert priority(n)
import inspect
exec(inspect.getsource(mc.signals).replace("if f=='cabal':","if f=='cabal' and C in actors:"),mc.__dict__)
purchase=mc.stock();ready,files=mc.signals()
for k in teams:print(k,[(v['uid'][:5],v['first_seen_full'],v['all_required_ready_by'])for v in ready if v['package']==k])
