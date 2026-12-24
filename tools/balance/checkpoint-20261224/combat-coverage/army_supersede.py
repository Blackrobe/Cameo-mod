"""Cut away possible Apache terrain exposure and record matched field MG rejection."""
from decisionio import *
def narrow(n,seq):
 prior=jload(D/f'decisions/{n}-{seq:03}.json')
 tags=['army-lean-03','army-lean-04']
 a=select(tags,n,'army-01');b=select(tags,n,'base')
 supplements=[k for k in prior['proof'].split('|')if not k.startswith(('native/army-lean','native/army-owner'))and not k.endswith('bazooka-01-role.json')]
 supplements.append('hazards/product-terrain-paths.csv')
 v=draft(n,a,b,prior['same_job_peer'].split('|'),supplements)
 for k in ('decision','stage','technical_scope','scope_verification','integration','integration_time','price_basis','price_status','blocker','risks','retest'):
  if k in prior:v[k]=prior[k]
 v.update(excluded='Entire army-owner leaf in both arms. The Apache pilot can create Tiberium on death. No terrain isolation proof. Independent lean leaves retained.',excluded_cases=8,excluded_comparison=8)
 if n=='army_bazooka':
  subjects={'td_gdi_battletank','td_nod_lighttank','td_gdi_orca'}
  for results in (a,b):
   assert len(results)==5 and {x['opponent']for x in results if x['role']=='intended'}==subjects
   assert all(x['review']==('intended_met'if x['role']=='intended' else 'counter_met')for x in results)
  assert v['primary_cases']==12 and v['counter_cases']==8
  v.update(technical_scope='Base 440 Bazooka field role only. Battle Tank, Light Tank, Orca and exposure to GDI and Nod riflemen. The tooltip correction is the only integrated change.',reason='Both independent arms won 12/12 against tanks and Orca, lost 8/8 to rifles. Winning Army HP floor 55.946% across arms. Enemy rifles retained at least 93.664%. The scope excludes Apache, upgrade interactions, garrison, purchase fairness and full faction performance.',stage='narrow_combat_role_verified',retest='Apache in separate terrain-safe cases. Compare TS objectives and TD peers using the common calibration pack, then assess price and opening availability.',blocker='Price and wider AA claim await common controls and terrain-safe pilot checks.')
 else:
  assert n=='army_biplane'and len(a)==len(b)==6
  car={'td_gdi_humvee','td_nod_lighttank'}
  assert sum(int(x['no_dmg_dealt'])for x in b if x['opponent']in car)==8 and all(int(x['no_dmg_dealt'])==0 for x in a if x['opponent']in car)
  v.update(technical_scope='Humvee and Light Tank acquisition only. Other combat claims and all price claims remain open.',reason='The vehicle-targeting candidate produced damage in eight of eight independent vehicle starts versus zero at baseline. All eight rifle encounters still timed out. Humvees defeated the Biplanes in all four starts. Nod Buggy results excluded with the preceding Apache exposure.',retest=v['retest']+' Recheck Nod Buggy on a clean map.')
 write_event(n,seq+1,v,seq)
def mg():
 n='army_machinegunner';tags=['army-02-00','army-02-01']
 a=select(tags,n,'army-02');b=select(tags,n,'army-01')
 assert len(a)==len(b)==8
 v=draft(n,a,b,['ra1_allies_machinegunner','ts_gdi_wolverine'],['army-02/provenance.json','army-02/resolved.json','army-03/provenance.json','army-03/change.patch'])
 def count(s):return sum(int(x['wins'])for x in a if x['opponent'].endswith(s))
 assert (count('minigunner'),count('rocketsoldier'),count('tank'),count(('buggy','humvee')))==(3,8,0,2)
 v.update(decision='change',stage='second_candidate_rejected',technical_scope='Unupgraded field machine gun. Trial 02 failed the rifle test. Do not integrate.',scope_verification='native_failure_verified',integration='isolated',reason='Three of eight rifle wins with as little as 6.906% HP. Eight rocket wins. No tank wins. Two wins versus Scout cars. Preserving the anti-tank weakness alone is insufficient.',price_basis='Keep the 600 control until a 3-versus-16 line encounter and peer crowd suppression are demonstrated.',price_status='controlled',blocker='Candidate 02 falls short on line infantry from both geometries. Candidate 03 in queue.',retest='Paired rifle and tank fights, rockets, Scout exposure and shared garrison guards in 03. Compare range, casualties and area against true peers.',risks='Burst concentration and prone damage can defeat nominal energy. Excessive area may erase screens or allies. Keep garrison unchanged.')
 v['price_basis']=v['price_basis'].replace('600',str(price(n)))
 write_event(n,4,v,3)
if __name__=='__main__':
 narrow('army_bazooka',4);narrow('army_biplane',3);mg()
