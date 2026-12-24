"""Assign evidence-specific open decisions. No retain from a two-opponent screen."""
from decisionio import *
import re
from collections import defaultdict

def refs(s,n):
 return [p for p in s.split()if p!=n and p in fighters and fits(p)][:3]
duo={'corrino_sardaukar_berserker','corrino_sardaukar_sword'}
cars={'td_gdi_humvee','td_nod_buggy'}
rifles={'td_gdi_minigunner','td_nod_minigunner'}
def profile(n):
 return f"{n} {price(n)} credits, {field(A[n],'Health','HP')} {field(A[n],'Armor','Type')}"
def load():
 rows=readcsv(G/'wave2-evidence.csv');groups=defaultdict(list)
 for row in rows:
  if not row['group_id'].startswith('w2-p-'):continue
  n=row['actor_id']
  orig=next(q for q in read_bundle(row['group_id'])if namekey(q)==namekey(row))
  assert all(orig[k]==v for k,v in row.items()if k in orig and k not in ('category','case','prediction'))
  assert row['cases']=='4'and row['rules_hash']==('4c902589461a0dec'if row['group_id']=='w2-p-09-replay'else 'd9bca9e2fa09800d')
  groups[n].append(row)
 return groups
def spec(n,q):
 cat=q[0]['category'];x=A[n];txt=labels[n]['description']
 guns=[a['Weapon']for a in arms(n)if basic(a)]
 proj=[W[g].get('Projectile')for g in guns]
 melee=any(any(h.startswith('Warhead@Melee') for h in W[g])for g in guns)
 robot=any('!robotcontrol'in str(v.get('PauseOnCondition',''))for k,v in x.items()if k.startswith(('Attack','Mobile'))and isinstance(v,dict))
 p='';extra=['hazards/wave2-route.csv'];scope='native_review';decision='unresolved';integration='no_decision'
 stage='primary_comparison_open'
 proof=''
 if robot:
  reason='Robot control was absent. The attack is paused on !robotcontrol. No successful field delivery claim is possible.'
  assert all(x['no_dmg_dealt']=='4'for x in q)
  p='futuretech_scoutdroid futuretech_shotgundroid'if cat=='infantry'else 'futuretech_cannondroid futuretech_missiledroid'
  stage='robot_control_absent';blocker='Offline exposure only. A non-disabled Robot Control Center is required.'
  retest='With the same legal owner, power an actual remote Robot Control Center and repeat the job and counter. Then remove power. Exclude support hosts from surviving unit counts.'
  risk='A disabled model is not evidence of low weapon damage. The center cost and loss risk affect access.'
 elif n in duo:
  assert guns and all(not z for z in proj)and all(x['losses']=='4' and float(x['enemy_min_win_pct'])==100 for x in q)
  p='wc2_orcs_grunt wc2_humans_footman';decision='change';integration='isolated'
  stage='delivery_failure_candidate_pending';scope='native_failure_verified'
  extra+=['corrino-01/receipt.json','corrino-01/resolved.json','corrino-01/pairs.csv','hazards/corrino-range.json']
  reason='No projectile in the resolved field weapon. Armament.cs lines 430–458 skip delivery. Enemy groups finished at full HP. A transient hurt flag is not attributable to the missing shot.'
  blocker='Contact trial and vehicle exposure still pending. Price 600 held for matched testing.'
  retest='Corrino 01, three rifle controls, Wolverine, Battle Tank and same-cost Grunt. Verify approach, actual losses, occupancy without garrison shots and rank behavior.'
  risk='A functioning strike can overperform against vehicles or after rank buffs. Keep contact distance and garrison exclusions.'
 elif n in rifles|cars:
  p='ra1_allies_rifleinfantry ts_gdi_lightinfantry'if n in rifles else 'ts_nod_attackbuggy ra1_allies_ranger'
  stage='controlled_candidate_pending';integration='isolated';extra+=['td-scout-01/pairs.csv','td-scout-01/resolved.json']
  reason=('The standard field burst has four shots at 156 percent versus Scout. A large cheap line can destroy multiple scouts in the opening burst.' if n in rifles else 'Scouts failed to beat the opposing rifle line. A three-round mounted burst cannot kill one standing 22k Flak rifleman at the current base damage.')
  blocker='Both the intended hunter and the screening target can drive this result.'
  retest='Paired baseline and TD-scout-01. Contrast rifle alone, mounted gun alone, both, and unchanged controls. Include tank, aircraft, Flak vehicle, AP and garrison exposure.'
  risk='The mounted shot must not stack with the old shot. Fresh rifles may lose too much pressure on other Scout armor. Current price stays fixed.'
 elif cat in ('rocket','antitank'):
  p='td_gdi_rocketsoldier ts_nod_rocketinfantry ra1_allies_rocketsoldier' if cat=='rocket'else 'tkm_rocketeer naxis_panzerschreck scrin_disintegrator'
  if n in ('corrino_trooper','atreides_rockettrooper','harkonnen_rockettrooper','ixian_rockettrooper','ordos_rockettrooper'):p='atreides_rockettrooper corrino_trooper harkonnen_rockettrooper ixian_rockettrooper'
  if n in ('cabal_ascended','cabal_rocketcyborg'):p='cabal_rocketcyborg cabal_ascended corrino_sardaukar_bazooka'
  clear=len(q)==2 and {x['review']for x in q}=={'counter_met','intended_met'}
  reason='Decisive anti-armor wins with clear exposure to line infantry in these starts.'if clear else 'Tank margin and rifle exposure need a second benchmark. A timeout or narrow win is insufficient for a specialist.'
  stage='common_objective_review'if clear else 'specialist_margin_open'
  blocker='Only one armor class and one side of the faction comparison observed. Common-objective price and availability review missing.'
  retest='Compare Medium and Heavy armor, infantry exposure, same-role price and peer time-to-kill. Add an air target only if promised or field-capable.'
  risk='Differences in eligibility, aircraft acquisition, stance and doctrine can be hidden by a ground-only fight.'
  if n=='japan_tankbuster':
   reason+=' The basic beam has only Ground and Water tags. Only the charged upgrade includes Air.'
   blocker='Text promises aircraft, but stock beam cannot hit them. Check the upgraded armament and automatic acquisition separately.'
  if n=='cabal_rocketcyborg':
   blocker='Ground behavior is insufficient. Baseline automatic Air acquisition is missing. Verify the isolated targeting candidate and both loadouts.'
   extra+=['cabal-02/resolved.json'];integration='isolated'
  if n=='terran_marauder':retest+=' Compare building demolition against a passive production objective and real defenders.'
 elif cat=='rifle_screen':
  p='ra1_allies_rifleinfantry ts_gdi_lightinfantry td_nod_minigunner'
  reason='An unarmored rocket target tests infantry suppression. The TD scout comparison confounds rifle pressure with the opposing vehicle’s weakness.'
  blocker='The putative scout counter fails against other ordinary rifle lines. One vehicle does not establish overpowered rifles.'
  retest='Pair a second scout and an anti-personnel walker with an independent rocket target. Measure incoming damage before first own casualty.'
  risk='Cutting general rifle damage can weaken the intended counter to anti-vehicle infantry.'
 elif cat=='anti_air':
  p='ra1_allies_heavyaatank ts_gdi_hovermlrs terran_goliath'
  reason='A ground tank is only a counter control. It cannot establish air-defense damage.'
  blocker='No approved intended air objective in this evidence slice.'
  retest='Check moving aircraft with return fire on a terrain-safe map. Compare time to engage and ground exposure.'
  risk='Air target timing, flight altitude and first pass matter more than a tank loss.'
 elif melee:
  p='wc2_orcs_grunt wc2_humans_footman protoss_zealot'
  reason='A contact unit needs to survive the approach. A valid melee projectile does not ensure a hit.'
  blocker='Separate closing time, first enemy hurt and pre-contact deaths from actual strike damage.'
  retest='Reachable melee opponent at matched spend, an independent rifle line and an anti-personnel vehicle. Compare first hits and first losses.'
  risk='More weapon damage cannot help a unit killed before contact.'
 elif cat in ('infantry','infantry_light'):
  if kind(n)=='inf':p='ra1_allies_machinegunner army_machinegunner' if 'gun'in n else 'ra1_soviets_flamethrower td_nod_flamethrower' if re.search('flam|firebat|harakan',n)else ''
  else:p='ts_nod_attackbuggy ra1_allies_ranger ts_gdi_wolverine' if field(x,'Armor','Type')in ('Light','Scout') else 'td_nod_flametank harkonnen_flametank'if 'flame'in n else ''
  reason='The intended target is the dense TD rifle line. Its opening volley and numerical advantage need a non-TD comparison.'
  blocker='A general battle tank is a vehicle check. It is not automatically an anti-personnel counter.'
  retest='Use Allied or TS riflemen and dedicated mounted guns. Separate first contact, sustained fire and overkill. Check hard armor and claimed secondary roles.'
  risk='A broad increase could amplify area damage, aircraft or building damage beyond the intended specialty.'
 elif cat in ('vehicle_slayer','armor','anti_ground'):
  p='td_nod_lighttank ra1_allies_mediumtank ts_gdi_titan'
  if 'destroyer'in n or n=='futuretech_oriontank':p='ra1_allies_tankdestroyer ra2_allies_tankdestroyer futuretech_oriontank'
  if n in ('cabal_avatar','cabal_widow'):p='cabal_avatar cabal_widow scrin_annihilator_tripod'
  reason='Vehicle coverage is broader than a duel with the dual-weapon GDI Battle Tank. Weight, armor and the rocket response must be separated.'
  blocker='Check a genuine specialty before requiring a win against main battle armor. TD rockets have inconsistent performance as a tank counter.'
  retest='Light scout, Medium tank and Heavy walker, then an independent anti-armor specialist. Include air or defended structures where claimed.'
  risk='An anti-light or general-purpose vehicle can look weak in a single Heavy matchup. Price cannot be inferred from this opponent alone.'
 else:raise ValueError((n,cat))
 peers=refs(p,n)
 if len(q)==1:
  blocker='One scheduled role is still absent. '+blocker
  if stage!='robot_control_absent':stage='one_role_only'
 risk+=' Faction and mixed-force balance remain open.'
 return dict(peers=peers,extra=extra,settings=dict(scope_verification=scope,decision=decision,integration=integration,stage=stage,technical_scope='Unupgraded direct field evidence only. '+profile(n)+'. '+(' '.join(txt.split()))[:165],reason=reason,blocker=blocker,retest=retest,risks=risk,price_status='pending_common_objective',price_basis=profile(n)+'. '+('Named cost controls include '+', '.join(profile(p)for p in peers[:2])+'. 'if peers else 'A genuinely comparable peer has not yet been established. ')+'Keep price fixed pending role, surviving HP, timing and acquisition checks.',design_claim=txt,primary_family=cat,base_armament_candidates=many(guns)))
def advance_reviews(dry=False):
 groups=load();cases=[]
 for n,rows in sorted(groups.items()):
  earlier=sorted((D/'decisions').glob(n+'-*.json'))
  if earlier:
   prior=jload(earlier[-1])
   if 'primary_family'not in prior or prior['case_count']>=len(rows)*4:continue
   seq=int(earlier[-1].stem.rsplit('-',1)[1])+1
  else:seq=1
  plan=spec(n,rows)
  if any(x['group_id']=='w2-p-09-replay'for x in rows):plan['extra']+=['native/w2-p-09-replay/checks.json','../foreman/harkonnen-replay-80/receipt.json']
  x=draft(n,rows,[],plan['peers'],plan['extra']);x.update(**plan['settings'])
  x['reason']+=' '+x['measured'].replace('|','. ')+'.'
  x['summary_group']=many(sorted({row['group_id']for row in rows}))
  cases.append((n,seq,x))
 print('proposed',len(cases),'IDs',sum(d['case_count']for n,s,d in cases),'rounds',collections.Counter(d['stage']for n,s,d in cases))
 if not dry:
  for n,seq,x in cases:write_event(n,seq,x,seq-1 if seq>1 else None)
if __name__=='__main__':advance_reviews('write'not in sys.argv)
