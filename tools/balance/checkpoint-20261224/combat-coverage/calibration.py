"""Independent packed objective controls. Reuse either orientation only as evidence of that encounter."""
from role_pairs import *
from mobile_changes import casefile
def queued():
 return {frozenset([x['actor_id'],x['opponent']]):k for k in ('primary','confirmation')for x in readcsv(D/f'wave2-{k}.csv')}
def build():
 work=[];seen=queued();reuse=[]
 def add(a,b,role,reason):
  key=frozenset([a,b])
  if key in seen:
   reuse.append(dict(actor_id=a,opponent=b,role=role,source=seen[key],purpose=reason));return
  r=matchrow(a,b,role,reason,'calibration','cross-pack')
  if not r:print('no eligibility',a,b);return
  assert int(r['subject_count'])<=16 and int(r['opponent_count'])<=16
  work.append(r);seen[key]='calibration-01'
 for a in 'td_gdi_rocketsoldier td_nod_rocketsoldier ts_nod_rocketinfantry ra1_allies_rocketsoldier army_bazooka atreides_rockettrooper cabal_ascended cabal_rocketcyborg'.split():
  add(a,'ts_gdi_titan','intended','Anti-armor against an ordinary Heavy walker. Credit infantry weakness of the objective.')
  add(a,'ts_gdi_lightinfantry','counter','Line infantry should punish exposed rockets. Measure damage versus a non-TD Flak rifle.')
  add(a,'ts_gdi_orcafighter','intended','Independent anti-air acquisition and kill time. Record whether aircraft can return fire.')
 for a in 'td_gdi_minigunner td_nod_minigunner ra1_allies_rifleinfantry atreides_lightinfantry'.split():
  add(a,'ts_nod_attackbuggy','counter','Dedicated Scout gun with anti-personnel role. Check the weakness to a vehicle that hunts infantry.')
  add(a,'ts_nod_rocketinfantry','intended','Rifle baseline against another pack of unarmored anti-tank infantry.')
 for a in 'td_gdi_battletank td_nod_lighttank ra1_allies_mediumtank'.split():
  add(a,'ts_nod_attackbuggy','intended','Anti-vehicle gun against Scout at mixed weight. This tests armor counterplay independently of rifles.')
  add(a,'ts_gdi_lightinfantry','peer','Exposure against infantry. No requirement to win. Do not count this as a same-job price peer.')
  add(a,'ts_nod_rocketinfantry','counter','Independent intended tank counter. Compare same-cost spending and armor exposure.')
 for a in ['army_bazooka','atreides_rockettrooper']:
  for b in ['td_gdi_rocketsoldier','td_nod_rocketsoldier','ts_nod_rocketinfantry']:
   add(a,b,'peer','Unupgraded rockets head-to-head. Context for price only. No forced 50 percent target.')
 for a in ['td_gdi_humvee','td_nod_buggy','ts_nod_attackbuggy']:
  add(a,'ra1_allies_rifleinfantry','intended','Scout versus Allied line infantry. Separate the quality of a scout gun from TD rifles.')
 add('ts_gdi_wolverine','ra1_allies_rifleinfantry','intended','Light anti-infantry walker versus Allied line infantry for comparison to a Scout.')
 return work,reuse
if __name__=='__main__':
 work,reuse=build();print(len(work),len(reuse))
 if len(work)==36:
  out=D/'calibration-01';out.mkdir(exist_ok=True);casefile(out,work)
  (out/'reuse.csv').open('xb').write(encode(reuse))
