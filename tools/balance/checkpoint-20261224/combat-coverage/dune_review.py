"""Isolate each purchase and track non-production exposure before accepting any HP edit."""
from dune_sizing import *
from decisionio import draft,select,summarize,write_event
from order_outcomes import supersede
import gzip,sys
from collections import Counter
sys.path.insert(0,str(mc.mobile/'tools/audit'))
from miniyaml import load_manifest
manifest=load_manifest(mc.mobile)
dest=D/'dune-01-assessed'
a='dune-01-stock-orders';b='dune-01-candidate-orders'
xtra={I:('ixian_upgrade_twinbazooka','ixian_twinrockettrooper'),Q:('ordos_upgrade_antiairtrooper','ordos_antiairtrooper')}
def opening():
 t=json.loads(gzip.decompress((D/'dune-01-ixord/traits.json.gz').read_bytes()))
 assert t['input']==lp.hashfile(D/'actor-traits.json.gz')
 raw=t['actors'];openings=[];swaps=[];load=[];starts=[];weapons=[]
 units=set(picks)|{v for u,v in xtra.values()}
 for n,(hp,h2)in picks.items():
  f=n.split('_')[0];v=raw[n];g=f+'_windtrap';barr=f+'_barracks'
  assert int(v['Health']['HP'])==hp and str(v['Armor']['Type'])=='None'
  assert v['Buildable']['BuildDurationModifier']=='100'
  assert v['FirepowerMultiplier@GlobalBuffs']['Modifier']=='50'
  assert v['DetectCloaked']['Range']=='1c768'
  assert all(gun['Weapon']=='D2K_Rocket_Trooper'for k,gun in v.items()if k.startswith('Armament'))
  assert (price(g),price(barr))==(500,1000) and g in r[barr]['prerequisites']and barr in r[n]['prerequisites']
  count=3000//price(n)
  openings.append(dict(actor_id=n,unit=price(n),gate=r[n]['prerequisites'],setup=1500,first_cash=1500+price(n),fleet_cash=3000,count=count,hp=hp,test_hp=h2,hp_pool=hp*count,test_pool=h2*count,move=v['Mobile']['Speed'],detect=v['DetectCloaked']['Range'],armor=v['Armor']['Type'],self_heal_step=v['ChangesHealth@SelfHealing']['Step'],rank1=int(v['GainsExperience']['Conditions'].get('200')=='rank-veteran')*200*price(n),weapon='D2K_Rocket_Trooper',firepower=50,source=r[n]['source']))
  if n in xtra:
   u,l=xtra[n];out=f+'_outpost';ref=f+'_refinery'+f;s=raw[l]
   assert (price(ref),price(out),price(u))==(3000,2500,2500)
   assert ref in r[out]['prerequisites']and out in r[u]['prerequisites']
   assert '~!'+u in r[n]['prerequisites']and '~'+u in r[l]['prerequisites']
   assert not any('Transforms'in k and l in str(v[k])for k in v)
   swaps.append(dict(actor_id=n,before=hp,candidate=h2,consumer=l,consumer_hp=s['Health']['HP'],consumer_cost=price(l),consumer_move=s['Mobile']['Speed'],consumer_detect=s['DetectCloaked']['Range'],consumer_weapons='|'.join(w['Weapon']for k,w in s.items()if k.startswith('Armament')and 'garrison'not in k.lower()),reload_factor=s['ReloadDelayMultiplier@PromotionUnit']['Modifier'],upgrade=u,cost=price(u),new_gate=r[l]['prerequisites'],entry_recipe='500 Wind Trap, 1000 Barracks, 3000 Refinery, 2500 Outpost, 2500 upgrade',first_possible_cash=9500+price(l),source=r[l]['source'],scope='Observed negative and positive queue gates. Existing units have no local transform into replacement. No claim about actual activation, seeded passengers or purchase preference.'))
 for name in ('D2K_Rocket_Trooper','D2K_Rocket_Trooper1','D2K_Rocket_Trooper2','D2K_Rocket_Trooper_AA','D2K_Rocket_Trooper_AGOnly'):
  w=W[name]
  weapons.append(dict(weapon=name,valid=w.get('ValidTargets'),range=w.get('Range'),reload=w.get('ReloadDelay'),burst=w.get('Burst','1'),projectile=w['Projectile']['$'],damage_branches='|'.join(k+' '+str(v['Damage'])for k,v in w.items()if isinstance(v,dict)and k.startswith('Warhead') and 'Damage'in v)))
 for p in manifest.rules:
  if p.name!='faction.yaml' or 'D2k'not in p.parts:continue
  text=p.read_text(encoding='utf-8-sig').splitlines()
  for i,line in enumerate(text):
   if not line.lstrip().startswith('SupportActors:'):continue
   actors=[s.strip().lower()for s in line.split(':',1)[1].split(',')]
   for n in set(picks)&set(actors):
    k=actors.count(n);cl=next(w.split(':',1)[1].strip()for w in reversed(text[:i])if w.strip().startswith('Class:'))
    starts.append(dict(actor_id=n,kind=cl,count=k,total_hp=k*picks[n][0],tested_hp=k*picks[n][1],source=p.relative_to(mc.mobile).as_posix()+':'+str(i+1)))
 for carrier,o in A.items():
  for slot,v in o.items():
   if not slot.startswith('Cargo')or not isinstance(v,dict)or 'InitialUnits'not in v:continue
   passengers=[x.strip().lower()for x in v['InitialUnits'].split(',')]
   if not set(passengers)&units:continue
   weight=sum(int(A[x]['Passenger'].get('Weight',1))for x in passengers)
   cart=sum(price(x)for x in passengers)
   bump=sum(picks[x][1]-picks[x][0]for x in passengers if x in picks)
   load.append(dict(carrier=carrier,acquisition=r.get(carrier,{}).get('prerequisites','unconfirmed'),cost=price(carrier),passenger_face_value=cart,weight=weight,capacity=v['MaxWeight'],units='|'.join(passengers),hp_delta=bump,affected='|'.join(x for x in passengers if x in picks),scope='Initial cargo. HP delta belongs to troops. No vehicle HP or firepower credit. Explicit full-load or unload test is a separate gate.'))
 print('cargo',[(u['carrier'],u['weight'],u['capacity'],u['hp_delta'])for u in load])
 assert sorted((x['actor_id'],x['kind'],x['count'])for x in starts)==sorted((n,cl,1 if n in {H,A0}and cl=='light'else 2)for n in {I,Q,H,A0}for cl in ('light','heavy'))
 for key,data in [('initial-cargo',load),('support-starts',sorted(starts,key=lambda k:(k['actor_id'],k['kind']))),('opening',openings),('replacement',swaps),('weapons',weapons)]:
  strict(dest/(key+'.csv'),encode(data))
def review():
 dest.mkdir(exist_ok=True)
 opening();items=[]
 paths=['dune-01-ixian/receipt.json','dune-01-ixian/resolved.json','dune-01-ixord/resolved.json','dune-01-ixord/traits.json.gz','dune-01-stock/receipt.json','dune-01-stock/resolved.json','../harness/dune-01-candidate-runtime.json','field-1120/chronology.csv','field-1120/credit.csv']
 for tag in [a,b]:
  paths+=['native/'+tag+'/'+f for f in ('rounds.csv','pairs.csv','index.json','contact.csv','controls.json')]
  c=jload(G/tag/'controls.json');assert c['actor_stances']==2760 and c['rounds']==144
 src=jload(D/'dune-01-stock/receipt.json')
 live=jload(R/'dune-01-candidate-runtime.json')
 p=Path(live['candidate_runtime']);assert live['rules_hash']=='5a52e590b211eeac'
 assert '^EngineDir|mods/cameo: cameo' in (p/'mods/cameo-dev/mod.yaml').read_text(encoding='utf-8-sig')
 assert set(src['files'])==set(live['actual_yaml_differences'])
 assert all(lp.hashfile(p/x)==v['after']for x,v in src['files'].items())
 assert jload(D/'dune-01-ixian/resolved.json')['actor_changes']=={I:{'/Health/HP':['12000','18000']}}
 m=[]
 for n in picks:
  baseline=select([a],n,'base');trial=select([b],n,'dune-01')
  assert len(baseline)==len(trial)==7
  for x,y in zip(baseline,trial,strict=True):
   assert all(x[k]==y[k]for k in ('actor_id','opponent','owner','opponent_owner','unit_price','spend','enemy_spend','seed','count','enemy_count','role','rounds'))
   assert x['timeouts']==y['timeouts']=='0' and x['draws']==y['draws']=='0'
   if x['role']=='intended':assert y['wins']=='4' and float(y['own_min_win_pct'])>30
   if x['role']=='counter':assert y['wins']=='0' and float(y['enemy_min_win_pct'])>45
   if x['role']=='peer'and n not in xtra:assert y['wins']=='4'and float(y['own_min_win_pct'])>57
   items.append(dict(actor_id=n,opponent=x['opponent'],role=x['role'],spend=x['spend'],enemy=x['enemy_spend'],control=x['wins'],candidate=y['wins'],control_floor=x['own_min_win_pct'],candidate_floor=y['own_min_win_pct'],enemy_control=x['enemy_min_win_pct'],enemy_trial=y['enemy_min_win_pct'],rounds=x['rounds'],stock_hash=x['raw_sha256'],candidate_hash=y['raw_sha256']))
  if n in (I,Q):assert sum(int(x['wins'])for x in trial if x['role']=='peer')==(7 if n==I else 5)
  m.append((n,baseline,trial))
 strict(dest/'objectives.csv',encode(items))
 paths+=['dune-01-assessed/'+x+'.csv'for x in ['opening','initial-cargo','support-starts','replacement','weapons','objectives']]
 strict(dest/'proof.json',jsonb(dict(edited=5,paired_role_rounds=140,unchanged_control=4,arms=2,primary='Five condition-preserving HP trials. Each actor against unchanged opponents. Both starts and gaps under matched owner and native AI defaults. Same seed alone does not freeze downstream randomness.',scope='Prefer the single Ixian trial. Hold Ordos and all 200s. No combined package intake. Opening cash omits starting yard, power reserve, insurance, existing assets and economy. Starting and passenger effects are exposures, not combat proof.',refs={k:lp.hashfile(D/k)for k in paths})))
 paths+=['dune-01-assessed/proof.json']
 for n,baseline,trial in m:
  if n in xtra:
   peer=Q if n==I else I
   ev=draft(n,trial,baseline,[peer,U,S1],paths)
   r1='3/4 Asian and 4/4 TS Nod'if n==I else '2/4 Asian and 3/4 TS Nod'
   lift='34.339'if n==I else'44.184'
   ev.update(stage='base_job_and_price_candidate'if n==I else'candidate_held_replacement_inversion',decision='change'if n==I else'unresolved',scope_verification='native_verified'if n==I else'native_review',technical_scope='Only 12000 to 18000 base HP under the joint scratch runtime, native AttackAnything on both. No other actor, cost or replacement change.',price_status='verified' if n==I else'hold_tier_inversion',price_basis='At 300, 10 against ten equal-price rocket peers for 3000. '+r1+'. Both base houses gain 6 speed over 200s but have the same short cloak detection and missile. At 3000 spend, 10x18k HP gives 180k vs 15x40k with 600k for the overperforming 200 houses. Keep 300 against the external peers first. Do not scale to that 200 outlier. Reopen if Asian or TS launcher pressure changes.',reason='Under true native orders baseline lost the positive orientation at gap 12 against four Titans. At 3900 vs 3800 a 13-unit line now wins 4/4, retaining at least '+lift+'%. Combined tank and air wins 12/12, rifles still counter 0/8. No cheap-house actor was a direct opponent.',blocker='Await isolated intake review. Test light and heavy starts, passenger release, upgraded comparison and field exposure.' if n==I else '2500 unlock hides base and makes 450 replacement less durable (15k vs 18k) and slower (45 vs 48). Separate AA range and ground profiles need real tests.',risks='Two starter slots gain 12000 aggregate HP. '+('Three initial Rocket Raider passengers gain 18000 aggregate. Twin 600 has 24000 HP, two weapon branches and 90% reload delay. Two stock bodies have 36000 HP. Personal shields are separate.'if n==I else'APC, Laboratory Crawler and Stealth Raider initial cargo change. New gates do not alone prove transformation of existing troops.'),retest='Verify replacement output against armor, aircraft and rifles including cost-weighted HP, stock screen, rank, cargo and starts. Recheck both 300 peers after any missile/rifle adjustment.',native_ai_default='verified_orders_only',native_ai_cases=28,native_ai_result=summarize(trial),order_scope='Both native AI defaults. Scripted attack-move, four starts per opponent, no upgrade forced.',pricing_scope='Controlled base only. 300 price held against two outside rocket peers. No upgrade, field or human clearance.',integration='proposed_ixian_only' if n==I else'withheld',candidate_path='dune-01-ixian/change.patch'if n==I else'no_intake')
   write_event(n,3,ev,2)
  else:
   idx=4 if n==H else 3
   supersede(n,idx,dict(reason='Base role still supported, price effect unresolved. At 200, 15 launchers against 10 equal-budget launchers won all eight for this house even at 20k HP, retaining over 57%. At 40k the floor was over 76%.',stage='job_verified_excess_peer_pressure',price_status='review_same_weapon',blocker='Hold 20k. Test field-only cadence with fixed cost, stock HP and unchanged support weapon. Compare vehicle and AA margins plus cheap TKM peer.',retest='Direct native controls against two outside launchers, one 200 launcher, rifle, tank and aircraft. Preserve garrison, rank and faction access.',trial_held='dune-01-stock candidate 20k',trial_result=summarize(trial),trial_unchanged=summarize(baseline),trial_cases=28,trial_vs_price='150% launchers per credit vs the 300s, identical missile profile and short detection, speed 42 vs 48. Cash to first launcher after yard 1700 vs 1800. No automatic price alignment.'),paths)
 print(lp.hashfile(dest/'proof.json'))
if __name__=='__main__':review()
