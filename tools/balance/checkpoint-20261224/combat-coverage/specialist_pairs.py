"""Second calibrated common-objective cohort, with deliberate exceptions."""
from calibration import *
def cases():
 prior=queued()
 for x in readcsv(D/'calibration-01/pairs.csv'):
  prior[frozenset((x['actor_id'],x['opponent']))]='calibration-01'
 work=[];reuse=[]
 def add(a,b,role,basis):
  key=frozenset([a,b])
  if key in prior:
   reuse.append(dict(actor_id=a,opponent=b,role=role,source=prior[key],basis=basis));return
  r=matchrow(a,b,role,basis,'price','specialist-calibration')
  assert r,(a,b)
  work.append(r);prior[key]='calibration-02'
 for a in 'ra1_soviets_dragunovantimaterialsniper ra1_soviets_firerocketsoldier tkm_rocketeer japan_tankbuster asianalliance_tankkiller terran_marauder tkm_as42 harkonnen_rockettrooper ixian_rockettrooper ordos_rockettrooper corrino_trooper corrino_sardaukar_laser'.split():
  add(a,'ts_gdi_titan','intended','Same Heavy walker objective as calibration 01. Record actual strength, attrition, opening and time.')
  if a=='tkm_as42':add(a,'ts_nod_rocketinfantry','counter','Light anti-armor car should be checked by vehicle-specialist rockets.')
  else:add(a,'ts_gdi_lightinfantry','counter','Line infantry checks expensive anti-armor infantry. Test deliberate off-role exposure.')
  if a=='terran_marauder':add(a,'ts_gdi_powerplant','intended','Structure demolition rate and time per equal credit. Power plant cannot return fire, no duel credit.')
  elif a=='japan_tankbuster':add(a,'asianalliance_tankkiller','peer','Plate radar-gated beam versus early rocket infantry. Unupgraded cannon has no air shot.')
  else:add(a,'ts_gdi_orcafighter','intended','Check anti-air delivery on a common non-Apache target. TKM Rocketeer is an incidental air observation, not a demanded strength.' if a=='tkm_rocketeer'else 'Measure acquisition, air damage and time-to-kill on the calibration 01 target. Aircraft can return fire.')
 return work,reuse
if __name__=='__main__':
 work,reuse=cases();print(len(work),'new',len(reuse),'overlap',[(x['actor_id'],x['opponent'])for x in reuse])
 if len(work)==36:
  out=D/'calibration-02';out.mkdir(exist_ok=True);casefile(out,work)
