"""Scope six roles and same-objective price recommendations on directly verified default orders."""
from decisionio import *
from order_outcomes import supersede
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
import json,hashlib,re
F=D.parent/'foreman'
out=D/'base-1219'
s=D/'checkpoints/1200-wib-actors.csv'
m0={x['actor_id']:x for x in readcsv(s)}
lat='latinsyndicate_tankkiller';fr='forgotten_rocketinfantry';bz='scrin_buzzers';sk='scrin_seeker';dev='scrin_devourer_tank';reap='cabal_cyborgreaper'
aa='asianalliance_tankkiller';ts='ts_nod_rocketinfantry';gdi='ts_gdi_lightinfantry';nod='ts_nod_lightinfantry';al='asianalliance_alligator';pit='ts_gdi_pitbull';as42='tkm_as42';hml='ts_gdi_hovermlrs';abr='tkm_abrams';tit='ts_gdi_titan';kt='tkm_rocketeer'
roles={
 lat:('09',1,270,[fr,aa,ts],'Keep 270 for direct tank and fighter defense with a clear rifle counter.',
 'The light tank at 2700/2790 leaves 30.930% or more. Both Titan and fighter losses are one-sided in the intended direction. The 1890/1920 line wins all four and keeps at least 79.074%.',
 'For 30 below Asian, 13000 HP vs 17000, speed 53 vs 51. Base range 6666 world units, about 6.51 cells, 66 reload. The longer elite weapon is excluded. 2970 against 3000 Asian wins 1/4. Forgotten splits 2/4 against this unit at 3000/2970. Saving 30 buys a larger group, balanced here by fragility and slower follow-up than the 52-tick Forgotten launcher.',
 'No clean own reinforcement signal beyond starters in this corpus. Do not infer occurrence from queue events. Rank-elite and faction-wide effects may change the comparison.',
 'Use an ordinary same-seat post-ready unit, verify elite transition and a second rifle screen.'),
 fr:('09',1,300,[lat,aa,ts],'Keep 300 for unmodified medium and heavy tank and fighter defense. Watch the shared TSBazooka.',
 'At the same 2700/2790 light tank spend, this group kept at least 19.233%. At 3900/3800 versus Titan the floor is 24.145%. Fighter floor 93.221%. The 1800 rifle line retained 79.858% or more.',
 'Same 12000 HP, speed 50, 6694 range and TSBazooka, reload 52 and fire delay 5 as 300 TS Nod. Asian 300 at 17000 HP outlasts this unit in every mirror-role contest and has a stronger Titan floor, while 270 Latin splits 2/4. Retain base only on direct objectives. The matching TS Nod price remains reopened because its own adverse light tank start kept just 1.845%.',
 'Only one observed field map. No equivalence of RNG, damage or faction prerequisites follows from a shared missile. Chemical upgrade and terrain advantages remain excluded.',
 'Test chemical access, unmodified heavy formation exposure and diverse field use. Reopen the price if the light tank margin collapses on an independent seed.'),
 bz:('10',2,120,[nod,gdi,al],'Keep 120 as a fast contact-only anti-infantry swarm.',
 'All 16 line and launcher starts won. Worst remaining HP was 25.480% against GDI Minigunners, 70.412% against TS GDI Light Infantry, 96.727% against Army and 89.227% against TS Nod rockets. The 1680/1680 Humvees took no damage in 4/4.',
 '18000 unarmored HP at 126 speed and 1.5-cell range. Both TS lines cost 120 for 16000 Flak at 60 speed and about 3.97 cells. TS Nod and Buzzers clear Army at the same 1800/1760 budget, keeping at least 90.483% and 96.727% respectively. The price pays for entry and specialization. No vehicle or structure damage. The 300 Alligator loses all four at 1800/1800 and is too weak against the same line to set the price.',
 'Cheap mass deployment, free spawns, approach spacing, escorts and blocked entry can change value. Count only purchased swarms for acquisition claims. Historical unlocked-seat results excluded.',
 'Check paid Portal routes and actual compositions, anti-swarm vehicle cover and a mixed launcher line, including repurchase capacity.'),
 sk:('11',2,650,[reap,hml,pit,as42],'Keep 650 as a light vehicle and air interceptor.',
 'Humvee, Buggy, Wolverine and Orca all defeated. Lowest winner HP 58.633% against Humvee. TS Nod launchers keep at least 82.161% and the Reaper as subject keeps 53.824% at 3300/3250.',
 '65000 Light, 112 speed, 5-cell range, five discs. A 400 Pitbull gives 27500 Scout at 150 speed and 6.23 cells. Both clear the same Orca type, with separate 3250/3400 Seeker and 5200/5100 Pitbull buys. Seeker beats 900 Hover MLRS 4/4 but loses to 1100 Reaper 0/4. The latter defeats both Humvee and Orca at similar group cost. Retain between scout and launcher walker rather than pricing on the failed MLRS.',
 'No cloak reveal or water traversal credit from these ground and air fights. Reaper nets not isolated. Historical damaged starts excluded.',
 'Check covered vehicle raid, AA competition, detector use and deployment after ready. Reopen on any change to supporting aircraft, scouts or escort damage.'),
 dev:('11',2,1250,[abr,tit,reap],'Keep 1250 only for the dry anti-armor role and retain the scout anomaly as a watch.',
 '12/12 against Titan, Battle Tank and Light Tank with floors 66.597%, 38.459%, 43.837%. TS Nod and Asian cost 2400 against 2500 and retain at least 83.862% and 88.781%. Equal 5000 against Abrams leaves 58.859% or more.',
 '126000 Heavy, 60 speed, 7-cell range, needs Nerve Center. Abrams at 1000 has 120000 Heavy, speed 80, roughly 5.54 cells. Titan at 950 has 100000 Heavy, speed 75 and roughly 6.06 cells. Higher price buys reach and armor specialization with a real mobility and tech cost. Reaper clears both TD tanks with anti-air coverage but has 70000 Medium and rifle exposure. Budgets differ. No charge premium inferred.',
 'Anomalous 0/8 against Technical and Recon Ranger in W3-06. A separate scout-only armor change reverses outcomes against this unit. No claim of healthy scout balance. The 30% Tiberium bonus is excluded, and field logs do not identify charge or rank.',
 'Recheck if scouts or launcher pressure change, then compare dry and resource-line mixed armor with actual field tech timing.'),
 reap:('11',1,1100,[sk,pit,as42,hml],'Keep 1100 for direct anti-vehicle and air coverage only.',
 '16/16 across two tank weights, Humvee and Orca. Winner floor 33.967% at 6600/6500 vs Battle Tank and 37.128% at 5500/5580 vs Light Tank. 1100/1100 rifles kept at least 64.682%. Also defeats 3250 of Seekers for 3300.',
 '70000 Medium, speed 65, 5785 ground and 8680 air range. Seeker 650 has 65000 Light, 112 speed and 5120 range. Each clears Orca at near 3300/3400. The Reaper also clears heavy armor and beats Seeker, while 400 Pitbull does the anti-tank job at smaller affordable formations. The slower expensive hull has two jobs and pays a mobility cost. The 900 Hover MLRS fails ground tests and is not a sole benchmark.',
 'The free Manticore promotion closes the base queue. Net application, repeated entrapment, campaign upgrades and late field use need separate credit. Large groups against tanks do not prove affordable early supremacy.',
 'Verify own queue before replacement, paid deployment plus visibility of nets and small mixed defenses. Check joint rifle changes and a lower early budget.')}
def relpath(p):
 return p.relative_to(D).as_posix()if p.is_relative_to(D)else'../'+p.relative_to(D.parent).as_posix()
def csvsave(q,v):strict(q,encode(v))
def cut(p,pat):return [x for x in re.split(r'(?m)(?=^[^\t\n ])',p) if re.match(pat,x)]
def val(p,trait,prop):
 k=re.search('(?m)^'+trait+r':\n(?:\t.*\n)*?\t'+prop+r': (.*)$',p)
 return k[1] if k else ''
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def native(subs):
 ground={lat:'LatinTankKillerRocket',fr:'TSBazooka',bz:'ScrinBuzzerBlades',sk:'ScrinSeekerHomingDiscs',dev:'ScrinDevourerBeam',reap:'CabalReaperMissiles'}
 bundles={};rows=[];refs=[]
 for im in ['stock','integration-03']:
  p=F/'rules-reader'/(im+'.json');x=jload(p)
  a={k.lower():v for k,v in x['rules'].items()};w={k.lower():v for k,v in x['weapons'].items()}
  for n in sorted(subs):
   y=a[n];actor=sha(y);arms=cut(y,'Armament');weapons=[];weps=[]
   for arm in arms:
    key=arm.split(':')[0];v=val(arm,key,'Weapon');item=w[v.lower()]
    weapons.append((key,v,sha(item)))
    weps.append([key,v,val(arm,key,'RequiresCondition'),next((q.split(' ',1)[1]for q in item.splitlines()if q.startswith('Range: ')),''),next((q.split(' ',1)[1]for q in item.splitlines()if q.startswith('ReloadDelay: ')),''),next((q.split(' ',1)[1]for q in item.splitlines()if q.startswith('ValidTargets: ')),'Ground, Water')])
   if n in roles:
    assert int(val(y,'Valued','Cost'))==roles[n][2]==price(n)
    assert ground[n]in [q[1]for q in weapons]
    assert int(val(y,'Health','HP'))==int(m0[n]['hp'])and val(y,'Armor','Type')==m0[n]['armor']
   digest=sha(json.dumps([actor,weapons]));before=bundles.setdefault(n,digest)
   if n in roles:assert digest==before
   rows.append(dict(actor_id=n,image=im,native=actor,weapon_hashes=json.dumps(weapons),same_as_stock=digest==before,price=val(y,'Valued','Cost'),hp=val(y,'Health','HP'),armor=val(y,'Armor','Type'),speed=val(y,'Mobile','Speed'),queue=val(y,'Buildable','Queue'),gates=val(y,'Buildable','Prerequisites'),duration_modifier=val(y,'Buildable','BuildDurationModifier'),details=json.dumps(weps),base_multipliers='|'.join(z.replace('\n',' ')for z in cut(y,'(Firepower|ReloadDelay|Range|Speed)Multiplier')if 'RequiresCondition:'not in z),self_heal=' '.join(cut(y,'ChangesHealth@SelfHealing:')).replace('\n',' '),ledger_job=m0[n]['job'],active_description=m0[n]['effective_player_description']))
  refs.append(dict(name=im,path=relpath(p),sha256=lp.hashfile(p)))
  del a,w,x
 csvsave(out/'native.csv',rows);csvsave(out/'sources.csv',refs)
@lru_cache(None)
def stored(tag):return read_bundle(tag)
def used(tag,n):return [dict(x,group_id=tag)for x in stored(tag)if x['actor_id']==n and x['role']!='control'and x['revision']=='base']
def t(num):return 'wave3-'+num+'-orders'
def run():
 out.mkdir(exist_ok=True)
 for tag1 in ['09','10','11']:
  q=G/t(tag1)
  meta=jload(q/'controls.json')
  assert meta['rounds']==144 and meta['profile_counts']=={'AttackAnything-AttackAnything':144}
  assert meta['actor_stances']=={'09':2044,'10':2108,'11':1404}[tag1]
  assert meta['index']==lp.hashfile(q/'index.json')
 allnames=set(roles)|{n for _,_,_,peers,*_ in roles.values()for n in peers}
 native(allnames|{kt,'japan_tankbuster','scrin_shock_trooper'})
 path=F/'routes1200';meta=jload(path/'proof.json');assert meta['inputs']['actors.csv']==lp.hashfile(s)
 sig=readcsv(path/'appearances.csv');reports=[]
 for n in sorted(roles):
  a=[q for q in sig if q['id']==n and q['own']=='1']
  q=[z for z in a if z['ordered']==z['seen_later']=='1']
  reports.append(dict(actor_id=n,queue_ready_seats=sum(int(z['ordered'])for z in a),later_seats=len(q),later_games=len({z['uid']for z in q}),maps=len({z['map']for z in q}),opponents=len({z['opponent']for z in q}),observations='|'.join(z['uid']+':'+z['seat']for z in q),limitations='Queue, ready and first above-starter observation. No purchase, upgrade, damage or price causality inferred. All received insurance.'))
 csvsave(out/'signals.csv',reports)
 paths=[out/k for k in ['signals.csv','native.csv','sources.csv']]+[path/'proof.json',path/'appearances.csv',F/'crosswalk1219/questions.csv',F/'crosswalk1219/proof.json',s]
 notes=[]
 for n,(num,prior,price1,peers,scope,reason,price_basis,risk,test)in roles.items():
  tag1=t(num);case=used(tag1,n);other=[];proof=list(paths)
  assert all(x['cases']=='4'and x['draws']==x['timeouts']=='0'and (x['role']=='peer'or x['wins']==('4'if x['role']=='intended'else'0'))for x in case)
  assert sum(int(x['wins'])for x in case if x['role']=='intended')==(12 if n in (lat,fr,dev)else 16)
  assert min(float(x['own_min_win_pct'])for x in case if x['role']=='intended')>=19
  for pp in peers:
   bench=[v for tag2 in ['default-01-orders']+[t(k)for k in ['01','02','04','06','09','10','11']] for v in used(tag2,pp)]
   assert bench,pp
   other.extend(bench)
  for k in ['pairs.csv','matchup.csv','stances.csv','scope.json']:proof.append(D/('wave3-'+num)/k)
  for k in ['controls.json','contact.csv','rounds.csv']:proof.append(G/tag1/k)
  if n in (bz,dev,sk):proof.extend([D/'field-1150-early/scrin'/k for k in ('proof.json','field.csv','summary.csv')])
  if n==dev:proof.extend([G/t('06')/'pairs.csv',G/'escort-probe-01-candidate-orders/pairs.csv',G/'escort-probe-01-stock-orders/pairs.csv'])
  if n==sk:proof.append(G/t('11')/'pairs.csv')
  x=draft(n,case,other,peers,[relpath(k)for k in proof]);assert x['price']==price1
  x.update(stage='base_job_and_price_verified',decision='retain',scope_verification='native_verified',reason=reason,technical_scope=scope,price_basis=price_basis,price_status='verified',pricing_scope='Direct unupgraded base combat only. No full, mixed, economy, unlocked upgrades or owner acceptance.',price_controls='Cross-pack same-role actors and objective budgets in measured_control. Different seeds and purchase sizes are comparisons, not causal controls.',blocker=risk,retest=test,risks=risk,integration='unchanged_base',native_ai_cases=x['case_count'],native_ai_default='verified_orders_only',native_ai_result=summarize(case),order_scope='Stock, locked owners and both bot default stances, gap 4 and 12 each direction. Scripted attack move. No ordinary AI or direct human player credit.',stance_reference='native/'+tag1+'/controls.json',field_gate='base-1219/signals.csv',field_scope='Triage only. Existing field footage and actual purchase timing still separate.',field_owner_review='pending',phase_review='technical_stock_review_pending')
  ev=write_event(n,prior+1,x,prior)
  notes.append(dict(actor_id=n,credits=price1,event=ev['event'],sha256=lp.hashfile(D/'decisions'/(ev['event']+'.json')),cases=x['case_count'],own_floor=min(float(q['own_min_win_pct'])for q in case if q['role']=='intended'),counter_floor=min(float(q['enemy_min_win_pct'])for q in case if q['role']=='counter'),summary=scope,price_basis=price_basis,watch=risk))
 csvsave(out/'technical.csv',notes);print('proof',lp.hashfile(out/'technical.csv'))
if __name__=='__main__':run()
