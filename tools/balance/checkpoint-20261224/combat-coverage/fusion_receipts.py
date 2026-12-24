from decisionio import *
from pathlib import Path
import hashlib,json
p=D/'fusion-01';f=D.parent/'foreman';proof=[];controls=[]
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
for n,t in [(3,536),(4,540)]:
 path,=(D.parent/'economy').glob(f'fusion01*0{t}Z/fusion-{n}-proof.json')
 a=json.loads(path.read_bytes());raw=Path(a['logs'])/'lua.log';text=raw.read_text(encoding='utf-8-sig')
 assert a['status']=='ok'and a['exit_code']==0 and not a['exceptions']and a['reactor_count']==n
 assert all(s in text for s in a['markers'])
 for part in ['event=damage hpS=135499 hpT=90333 powerS=225 powerT=135',f'event=tech elapsed=1201 debit=2000 old={n} new=0','hp=180000 max=240000 output=450','event=escort elapsed=251 debit=500','event=debit id=ts_nod_advancedpowerplant amount=1200 elapsed=300','event=debit id=scrin_fusion_reactor amount=800 elapsed=360','event=end success=true reason=complete']:
  assert part in text,part
 assert text.count('event=transfer ')==n
 for event,supply in [('injured',100+225*n),('converted',100+450*n),('lost-center',100+450*n),('lost-one',100+450*(n-1)),('lost-all',100),('fixture-output',550)]:
  entry,=[s for s in a['markers']if 'event='+event+' 'in s];assert f'supplyS={supply} 'in entry
  controls.append(dict(reactors=n,marker=entry))
 proof.extend([path,raw])
source=f/'routes1223/appearances.csv';proof.append(source)
base='scrin_reactor';up='scrin_upgrade_fusion_reactor';adv='scrin_fusion_reactor';nbase='ts_nod_powerplant';nadv='ts_nod_advancedpowerplant';ner='scrin_nerve_center';rad='ts_nod_radar'
seats=[v for v in readcsv(source) if v['id']in (base,up,adv,nbase,nadv,ner,rad)and v['own']=='1']
per={(v['uid'],v['seat'],v['id']):v for v in seats}
ordinary=[]
for v in seats:
 if v['id']!=up:continue
 get=lambda n:per.get((v['uid'],v['seat'],n),{}).get('placed','')
 a,b,c,d,e=get(base),get(ner),v['queued'],v['ready'],get(adv)
 assert int(a)<int(b)<int(c)<int(d)and (not e or int(e)>=int(d))
 ordinary.append(dict(uid=v['uid'],seat=v['seat'],opponent=v['opponent'],map=v['map'],first_basic=a,nerve=b,queued=c,ready=d,ready_minus_queue=int(d)-int(c),first_fusion_placement=e,insurance_pct=v['insurance_pct']))
assert len(ordinary)==9 and sum(bool(x['first_fusion_placement'])for x in ordinary)==6
for name,rows in [('checks',controls),('ordinary',ordinary),('stock-seats',seats)]:
 path=p/(name+'.csv');strict(path,encode(rows));proof.append(path)
m={Path(__import__('os').path.relpath(path,D)).as_posix():sha(path)for path in proof}
notes={
base:('retain','Keep 600 base cost and 225 power at 180k HP. All nine Scrin seats place before Nerve. At 135499 HP output remains 225.','2.667 credits per power vs TS Nod 3.333. 270 nominal build ticks vs 150 for Nod. 1.20 ticks per power vs 0.833. More durable, slower opening.'),
adv:('retain','Keep 800 replacement and 450 output conditionally. Research also converts survivors. After center loss the upgrade persists. Losing the last plant blocks Walker orders until power infrastructure returns. Six later placements in nine seats.','1.778 credits per power vs 3.333 for Nod advanced. Both have 240k HP. Debit 360 vs 300 ticks for 450 vs 360 output. Research cost must be included. The 60 extra ticks buy 90 more power.'),
up:('retain','Retain the conversion gate at 2000 pending dependency review. All nine seats queue only after center placement. Both scripted purchases take 1201 ticks. Damaged 135499 of 180000 becomes 180000 of 240000, so there is no full heal.','On three existing plants 675 extra supply would cost 1800 via additional basics. At four, 900 would cost 2400. At three the 200 premium is recovered with the first later 450 replacement versus two 600 basics. Separate queues, land, production time and losses change the choice.'),
ner:('unresolved','Retain the tested research gate only. Nine ordinary placements precede all nine observed first queues. The sequencing test does not justify repricing the full tech structure.','1500, 675 nominal ticks and drain 40. TS Nod Radar costs 1000, 750 nominal ticks and drain 50. Cross-faction functions differ.'),
nbase:('unresolved','Reference only. At 90333 of 120000 HP, power is 135 instead of the undamaged 180.','600 and 150 nominal ticks. An injured plant can be suppressed without destroying it.'),
nadv:('unresolved','Reference only. Advanced +360 was demonstrated with a supplied placement after a real debit. One observed own placement.','1200 and 300 debit ticks. Verify native full placement, repair and denial before a pricing verdict.')}
for n,(decision,reason,basis)in notes.items():
 data=dict(decision=decision,technical_scope='Power and acquisition controls only. No final building or upgrade price approval.',stage='controlled_power_and_access',scope_verification='scripted_power',reason=reason,price_basis=basis,price_status='provisional',owner_proof='confirmed',proof='|'.join(m),evidence_hash=hashlib.sha256(jsonb(m)).hexdigest(),integration='unchanged_base',owner_acceptance='pending',risks='Scripted losses, injected producers and post-debit placements. Field seats receive insurance. Queue logs cannot prove exact payment, individual switches or natural power state.',blocker='Opportunity cost, full defenses and dependent jobs remain open. Opponent tech path differs.',retest='Check ordinary center denial before research, actual reactor count at readiness, and replacement pressure with output loss. Compare an interrupted upgrade and normal queue timing.',field_scope='Nine Scrin seats over eight UIDs. TS Nod comparator observations tracked separately.')
 write_event(n,1,data)
strict(p/'analysis.json',jsonb(dict(sources=m,scope='Conditional retains only. Natural timing and proof of debit are separate.',actors=notes)))
print([x['ready_minus_queue'] for x in ordinary])
