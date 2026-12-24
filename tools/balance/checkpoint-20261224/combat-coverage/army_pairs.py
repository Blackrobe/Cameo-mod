from role_pairs import *
def choices():
 out=[]
 def add(k,role,ls,why):
  a='army_'+k
  for b in ls.split():
   assert b in eligible and disjoint(a,b)
   if not mult(a,b):
    print('budget',a,b);continue
   na,nb=mult(a,b)
   out.append(dict(actor_id=a,opponent=b,role=role,why=why,na=na,nb=nb,credits=na*price(a),opposing=nb*price(b)))
 add('machinegunner','intended','td_nod_minigunner td_gdi_minigunner','Rifle role, Flak armor. Inspect first hurt, weakest surviving HP and both orientations.')
 add('machinegunner','intended','td_nod_rocketsoldier td_gdi_rocketsoldier','Exposed rockets with None armor. No anti-vehicle pressure from this control.')
 add('machinegunner','counter','td_nod_lighttank td_gdi_battletank','Medium then Heavy should stop unsupported gun crews.')
 add('machinegunner','counter','td_nod_buggy td_gdi_humvee','Fast anti-personnel vehicles must retain counterplay.')
 for k in ['biplane','plane']:
  add(k,'intended','td_gdi_humvee td_nod_buggy','Acquire Scouts using AttackMove without infantry present. Check real damage.')
  add(k,'intended','td_nod_minigunner td_gdi_minigunner','Confirm primary infantry attack. Separate from vehicle access.')
  add(k,'peer','td_nod_lighttank','Target acquisition diagnostic only. A clean health stalemate is a targeting failure.')
  add(k,'counter','td_nod_rocketsoldier td_gdi_rocketsoldier','Check exposure to opposing AA.')
 add('bazooka','intended','td_nod_lighttank td_gdi_battletank td_nod_apacheattackhelicopter td_gdi_orca','Separate anti-vehicle and air claims.')
 add('bazooka','counter','td_nod_minigunner td_gdi_minigunner','Keep rifles as counter.')
 return out
if __name__=='__main__':
 rows=choices()
 path=D/'army-01'
 save(path/'pairs.csv',encode(rows))
 save(path/'ids.txt',('\n'.join(sorted({r['actor_id']for r in rows}))+'\n').encode())
 save(path/'subject-overrides.csv',encode([dict(actor_id='army_machinegunner',hp=36000,armor='Plate',cost=560)]))
 print(len(rows),collections.Counter(x['actor_id']for x in rows))
