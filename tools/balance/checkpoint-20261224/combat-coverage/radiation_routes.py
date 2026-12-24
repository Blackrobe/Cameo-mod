"""Bounds from the actual TintedCellsLayer and CreateTintedCellsWarhead implementation, not the tooltip."""
from terrain_watch import *
from math import ceil
K='ra1_soviets_kotinnucleartank'
RH='ra2_soviets_rhinoheavytank'
def wdist(s):
 if 'c'in str(s):
  x,y=s.split('c');return int(x)*1024+int(y)
 return int(s)
def duration(l):
 t=0;safe=0 if l<100 else None
 while l>0:
  l-=max(1,l*25//1000);t+=15
  if l<100 and safe is None:safe=t
 return safe,t
def audit():
 details=[];paths=[];routed=[]
 for w,o in W.items():
  for k,v in o.items():
   if not isinstance(v,dict)or v.get('$')!='CreateTintedCells':continue
   assert 'Range'not in v and v['LayerName']in ('ra2radiation','genradiation')
   length=len(spl(v.get('Falloff','100,37,14,5,0')))
   radius=(length-1)*wdist(v.get('Spread','1024'))
   cap=int(v.get('MaxLevel','500'));safe,dry=duration(cap)
   d=dict(weapon=w,warhead=k,layer=v['LayerName'],radius_exclusive=radius,search_cells=ceil(radius/1024),nested_passes=length,level=int(v.get('Level','100')),cap=cap,activation_delay=v.get('Delay','0'),below100_ticks_after_final_impact=safe,empty_ticks_after_final_impact=dry,source=o['__source'])
   details.append(d)
 assert len(details)==31
 bygun={x['weapon']:x for x in details};r=readcsv(out/'product-tint-paths.csv')
 live={x['actor_id']for x in r if x['wave2']=='True'}
 assert live=={K,RH}
 for x in r:
  gun=x['mechanism'];n=x['actor_id']
  direct=False
  for k,v in A[n].items():
   if isinstance(v,dict)and gun in (v.get('Weapon'),v.get('EmptyWeapon')):
    direct=True
    c=v.get('RequiresCondition','')
    if n==RH:assert 'ra2_soviets_doctrine_nuclearmunitions'in c
    active='requires_doctrine'if n==RH else ('base' if c.startswith('!')else 'upgrade')if n==K else 'check_activation'
    paths.append(dict(actor_id=n,wave2=x['wave2'],status=active,trait=k,condition=c,chain=n+'.'+k+' > '+gun,**bygun[gun]))
  if not direct:paths.append(dict(actor_id=n,wave2=x['wave2'],status='check_indirect',trait='',condition='',chain=x['chain'],**bygun[gun]))
 assert {x['trait']for x in paths if x['actor_id']==K and x['status']=='base'}=={'Armament','FireWarheadsOnDeath'}
 for n in ('Armament@PRIMARY','Armament@PRIMARYELITE'):
  assert A[RH][n]['Weapon']not in bygun and '!ra2_soviets_doctrine_nuclearmunitions'in A[RH][n]['RequiresCondition']
 tr={'td_nod_chemicalrocketsoldier':'Tiberium on direct death','td_nod_apacheattackhelicopter':'possible Tiberium on pilot death',K:'radiation on stock shot and death'}
 for wave in ('primary','confirmation'):
  for bi,b in enumerate(jload(R/f'wave2-{wave}-mixed-plan/plan.json')['batches']):
   for n in [*tr,RH]:
    where=[j+1 for j,x in enumerate(b['records'])if n in (x['actor_id'],x['opponent'])]
    if where:routed.append(dict(wave=wave,batch=bi,actor_id=n,first=where[0],last=where[-1],cases=','.join(map(str,where)),exposure=tr.get(n,'Requires Nuclear Munitions. Off in stock and elite.'),route='hold_from_first_case'if n in tr else 'confirm_no_doctrine'))
 strict(out/'tint-weapons.csv',encode_all(details));strict(out/'tint-activation.csv',encode_all(paths));strict(out/'wave2-route.csv',encode_all(routed))
 print('routed',[(x['wave'][0],x['batch'],x['first'],x['actor_id'][:12])for x in routed])
 print('actors',len({x['actor_id']for x in paths}),len(paths))
if __name__=='__main__':audit()
