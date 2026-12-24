from buffer14 import *
import inspect
groups={19:'terran_marine ra2_allies_sniper terran_madcap td_gdi_heavysniper yuri_gatlingtrooper ra2_soviets_flaktrooper',20:'ra1_allies_chronotank td_gdi_predatortank ts_gdi_zonetrooper ra1_soviets_mammothtank td_gdi_mammothtank ts_gdi_disruptor'}
def spec(i):
 ids=groups[i].split()
 if i==20:return [row(n,[NL,'tkm_technical',TL if j<4 else 'army_machinegunner'],[B,'scrin_disintegrator' if j!=4 else 'ts_nod_rocketinfantry'],[ids[(j+1)%6]],'High tier direct combined ground roles. Record launcher pressure separately, no assumed hard counter for generalists. Do not award teleport or air credit.')for j,n in enumerate(ids)]
 return [row(n,[B,S1],['scrin_gun_walker','td_nod_buggy'],[a,b],'Rifle pressure vs two launcher lines, proven escort and scout. Two priced line comparisons. No promotion or technology.')for j,n in enumerate(ids)for a,b in [(ids[(j+1)%6],ids[(j+2)%6] if j else ids[3])]]
exec(inspect.getsource(check).replace('1223','1312').replace('integration-03','integration-04').replace('integration03_rules','integration04_rules'))
if __name__=='__main__':
 for k in sys.argv[1:]:
  if k.isnumeric():check(int(k),'save'in sys.argv)
