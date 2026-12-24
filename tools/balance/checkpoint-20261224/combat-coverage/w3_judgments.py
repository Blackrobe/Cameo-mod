"""Per-ID outcomes, conditional conclusions, traceable counters and partial job boundaries."""
from w3_context import *
from order_outcomes import supersede
from price_first import ensure
ed='eden_scout';ply='plymouth_scout';la='latinsyndicate_raiderbuggy';mn='cabal_mantis'
third='wave3-03-orders'
srcs=['../foreman/field1000/match-index.json','price-04/field.csv','price-04/field-credits.csv','price-04/field.json','price-04/arms.csv','price-04/objective.csv','price-04/gates-without-usage.csv','price-04/contacts.csv']
verified={x['id']:(f,x)for f in sorted((D.parent/'foreman/verified').glob('000[678]-*.json'))for x in jload(f)['items']}
def files(tag):
 return ['native/'+tag+'/'+n for n in ['controls.json','contact.csv','rounds.csv','index.json']]+[tag.removesuffix('-orders')+'/'+k for k in ['pairs.csv','matchup.csv']]
def check(n):
 path,x=verified[n];assert lp.hashfile(D.parent/x['proof'])==x['sha256']
 return ['../foreman/verified/'+path.name,'../'+x['proof']]
def publish(n,tag,peers,stage,reason,pricing,blocker,retest,risk,scope=None,decision=None,extra=None):
 cases=select([tag],n,'base');assert cases and all(x['cases']=='4'and x['timeouts']==x['draws']=='0'for x in cases)
 other=select([tag],peers[0],'base')
 if n in [dis,shock,cb]:other=select(['default-01-orders'if n==dis else'calibration-02-base'],peers[0],'base')
 if n==sch:other=select(['default-01-orders'],U,'base')
 proof=files(tag)+srcs+(extra or [])
 if scope:proof+=check(n)
 if n==Y:proof+=['decisions/tkm_as42-002.json']
 v=draft(n,cases,other,peers,proof)
 v.update(stage=stage,decision=decision or('retain'if scope else'unresolved'),reason=reason,technical_scope=scope or 'Recorded outcomes under two native AI stances. No general role clearance.',price_basis=pricing,price_status='verified'if n in [PB,Y]else'pending_role_comparison',blocker=blocker,retest=retest,risks=risk,integration='unchanged_base',native_ai_cases=v['case_count'],native_ai_default='verified_orders_only',native_ai_result=summarize(cases),order_scope='Both AI-default stances, scripted attack move from direct and adverse in each direction. No free choice of lineup, AI strategy or human stance. Comparison rows reference their own order profile.',stance_reference='native/'+tag+'/controls.json')
 if scope:
  assert verified[n][1]['state']==('technical'if n in [PB,Y]else'role')
  v['scope_verification']='native_verified'
  for x in cases:
   if x['role']in ['counter','intended']:ensure(x,4 if x['role']=='intended'else 0,0)
 if n==sch:
  v['integration']='text_only_test_build';v['integration_time']=jload(D.parent/'foreman/intake/lunar-tooltip-01/applied.json')['integrated_at']
  v['player_text']=jload(D/'lunar-tooltip-01/intent.json')['active']['value']
 if n in (PB,Y):
  v['pricing_scope']='Same-price native unupgraded vehicle role only, independent formation and field performance open.'
  v['price_controls']='Identical 4000/3900 Battle Tank, 2800/2790 Light Tank, 5200/5100 Orca, 1600/1650 Minigunner and 2800/2700 TS Nod rockets. Pitbull vs AS42 2800/2800. Different ordering, no assumption of identical random state.'
 if n==Y:write_event(n,3,v,2)
 else:write_event(n,1,v)
def launchers():
 tag=tags3[0]
 publish(dis,tag,[K,shock,U],'armor_verified_structure_open',
 'At 1350/1300, 1950/1900 and 1950/1860 won all 12 armor cases with floors 72.242%, 52.814% and 42.35%. Rifles won 8/8 with at least 85.544%. Four games, five seats. Credited with one TS Nod refinery and one depot only on f34ac. The other TS orientation lost 4200 in credit to Attack Buggies.',
 '150 buys a short-range 3.5-cell, 18750 HP, speed 68 body. A 200 Rocketeer buys range and AA. The 400 Shock buys 7 cells and 44000 HP behind additional technology. At 1950 the close unit retained 52.814% against two Titans, at 2800 a Rocketeer group 21.583% against three. Different group scales. Do not infer a price discount.','No equal-objective structure, screen or escort validation. Portal present on all five observed seats.',
 'Single 600 Wood plant, single 2000 Concrete factory, plus screened repeat against TS buggies. Pair 13 close infantry and ten Rocketeers against the same target.','Credits show a final blow only. Anti-armor trials did not include Garrison, terrain, defense, ranks or a rifle screen.','Retain the base close anti-armor job only. Structure, price and full matches open.')
 publish(shock,tag,[J,dis,K],'armor_verified_access_open',
 '12/12 against Battle Tank, Titan and Light Tank with 52.292%, 21.601% and 45.134% minimum HP. All eight rifle losses left enemies at 88.332% or more.',
 '400 equals the 48000 Plate Tankbuster with speed 48. Shock has 44000 None, speed 50 and range 7 versus 5.068. Both spent 2800/2850 against Titans. Japan kept 82.871% minimum under Defend. The Shock floor was 21.601% on native orders. No equivalence claim across different orders.',
 'No Stasis Chamber placement or Shock production in five ordinary Scrin seats. Gate needs Portal, Nerve Center and 800 Stasis Chamber.',
 'Check a same-order Japan comparison plus the first legal Stasis window. Contrast a supported approach with Disintegrators.','Stasis access and use separate. One weak adverse Titan win warrants scrutiny.','Retain ranged anti-armor contrast and rifle weakness only.')
 publish(cb,tag,[LC,'naxis_antitankcannon',CR],'job_verified_dominance_review',
 '12/12 armor or fighter wins, minimum 78.916%. 0/8 rifle fights, the weakest rifle survivors kept 20.349%. Also beat 3000 of equal-price Naxis cannon 4/4 at 66.064% or better.',
 '600 buys 120000 Heavy, speed 56 and the stock 6185-range rocket before the elite Tower missile. The same-price Laser has those defensive stats but retained only 32.359% against Titans under Defend at 4800/4750. The 17500 Light cannon has speed 30. Price needs a second same-order frontline comparison.',
 'Apparent early dominant heavy profile. No Corrino field seat.','Check other anti-heavy specialists, paired screen, the 200 Corrino option and elite delivery before pricing.','A rifle loss alone does not justify dominance over similarly priced launchers. The ledger maximum range includes elite.', 'Anti-tank and AA job only. Relative pricing and elite scope open.')
 publish(sch,tag,[U,S1],'job_verified_text_corrected',
 'All twelve armor and fighter wins kept 48.79% or better. Rifle counters won 8/8 with at least 85.043% remaining. All four equal-budget Asian peer fights lost, with at least 81.953% enemy HP.',
 '350 buys 18000 HP, speed 60 and range 6055. At 2800/2850 the Titan floor was 48.79% on both native orders compared with the 200 Rocketeer at 21.583%. Compare the 300 Tank Killer across objective roles and before Vril.',
 'Direct peer weakness and Vril exposure unresolved.','Check Vril access and corrosion versus armor, compare peer starts and promotion.','Primary and elite use the same rocket. The friendly-fire branch and garrison need separate controls.','Retain unupgraded anti-vehicle and anti-air job. Dedicated description restored.',decision='change',extra=['lunar-tooltip-01/intent.json','lunar-tooltip-01/resolved.json','lunar-tooltip-01/receipt.json','../foreman/intake/lunar-tooltip-01/applied.json'])
 publish(rpg,tag,[B,U],'aa_only_tank_failure',
 '4/4 fighters with at least 81.152%, but 0/4 Titans. Against Battle Tanks a single soldier survived in each orientation +1 win, and both reverse approaches lost. Rifles 0/8 as expected. Lost to Army 0/4 at 3080 each.',
 '440 equals the 30000 Flak Army launcher. These 15000 None units with speed 46 buy only 13216 listed damage every 50 ticks before modifiers and conditional effects. Resolve armor output before cost.','Only two thin armor wins out of eight despite hits in every case.','Separate armor rows from AA. Check first volley, impacts, GDI and TS targets at stock with both doctrines absent. Keep rifle counters.','Conscription and Inferno replace the standard purchase. Increasing survivability could inflate already strong AA.')
 publish('trooper',tag,[S1,U,I],'common_rocket_thin',
 '4/4 Battle Tank and fighter, 3/4 Titan, 0/8 rifles, 2/4 same-price TS Nod. Lowest peer win kept 2.444%.',
 '300, 12000 HP and 48 speed share Ixian and Ordos rocket and survivability. Compare the identical and cheaper launchers while preserving shared queue access.','One Titan defeat and close peers. Generic and house-specific purchases differ.','Keep this actor stock during dune-01. Check competitive gates, acquisition after upgrades and exact price peers.','Reservation filters and shared Barracks complicate availability. No automatic copy of five house edits.')
 for n,parent,b,reason in [
 (S1,2,NL,'At 2700/2790, four wins against Light Tanks but gap 12 +1 left only 1993 of 108000 in one unit. Lost 36000 by tick 76, before inflicting damage on tick 81. Sampled closest distances at 76–326 stayed within 3.854 cells. Reverse orientation kept seven. Earlier adverse Titan floor 18.84%.'),
 (R2,3,GM,'At 5460/5480 four victories against Mammoths left at least 66.717%. This extends the alpha concern without proving a single-shot kill.')]:
  prior=jload(D/'decisions'/f'{n}-{parent:03}.json');a=select([tag],n,'base');assert len(a)==1 and a[0]['opponent']==b
  changes=dict(reason=prior['reason']+' '+reason,primary_cases=int(prior['primary_cases'])+4,case_count=int(prior['case_count'])+4,measured=prior['measured']+'|'+summarize(a),tested_intended=prior['tested_intended']+'|'+b,native_ai_cases=4,native_ai_default='one_armor_opponent_only',native_ai_result=summarize(a),order_scope='Four additional native-order cases only. Prior controlled evidence unchanged.')
  if n==S1:changes.update(price_status='reopened_margin',stage='armor_aa_role_price_reopened',price_basis='Keep 300 for comparison only. Two different tank classes now have a fragile adverse outcome. Verify contact and initial losses before any change.',technical_scope='Scoped anti-armor and AA role only. Price reopened.',blocker='1.845% and 18.84% armor floors. No decisive margin across starts.',retest='Single-line versus dispersed starts against TD Nod Light Tank and Titan, stock speed, release and formation controls, preserving rifle and aircraft checks.',pricing_scope='Reopened after wave3-01 round 143.')
  supersede(n,parent,changes,files(tag)+(check(n)if n==S1 else []))

def scouts():
 tag=tags3[1]
 for n,peer,stats,fieldcase,watch in [
 (PB,Y,'minimums 69.98%, 62.048% and 87.564%, rifle and launcher counters kept at least 89.502% and 26.849%.','Against Japan the factory was placed at 2226, first ready 3481, observed 3837, four produced.','Confirm another opponent and human control.'),
 (Y,PB,'minimums 68.713%, 61.444% and 87.86%, rifle and launcher counters kept at least 86.568% and 45.7%.','Against FutureTech the factory was placed at 1934, first ready 2658, observed 4882. Five earlier snapshot observations precede the Twin upgrade ready at 7222 and six follow. Exclude four enemy purchases from the captured yard.','Separate Twin, cryo and fire choices. A ready event does not certify activation on any unit. The earlier Defend fight beat TD GDI rockets 4/4, so not all launchers counter it.')]:
  publish(n,tag,[peer,Cycle],'base_job_and_price_verified','12/12 Battle Tank, Light Tank and Orca successes and 0/8 against rifle and TS Nod rockets, '+stats+' '+fieldcase,
  'Retain 400 in stock role. Both buy 27500 Scout, speed 150, sight 10000 and range 6379 from a 2000 factory requiring refinery. Fire the same 20000 damage rocket profile, one per 30 ticks on AS42, two with 5 tick separation and 55 reload on Pitbull. Head-to-head split 2/4 at 2800 each. Neither has a cost or measured role advantage large enough to justify a change.',
  'No stock blocker in measured scope. Other field opponents and mixed escort remain open.','Keep the reciprocal field assignments. Check dispersed group pressure, upgrades, infantry counters, aircraft and cost against an independent scout.',watch,'Keep 400 in the base armored scout and AA role. Two controlled AI-order profiles, independent field evidence incomplete.')
 publish(Cycle,tag,[PB,Y,Bike],'role_reversed_air_armor','1/8 vs tanks, 2/4 Wolverine and 0/4 Pitbull. Rifles won 4/4, but Attack Cycle won all four Orca cases with at least 71% despite stated air weakness. TSBikeMissile permits Air.',
 '550 buys 20000 Light and speed 170. A 400 Pitbull has 27500 Scout and speed 150, faster access to a larger opening volley by damage. Compare flank disruption before interpreting armor cost.',
 'Tooltip and actual acquisition differ.','Scout harassment on light targets, compare two aircraft types and confirm missile upgrade before changing armor damage.','Avoid tank-duel requirement for harassment. Its advertised weakness may depend on aircraft class.')
 for n,peer,what in [(AM,Bike,'Won 3/4 Wolverine with a 2.054% floor. Won the direct bike pair 4/4.'),(Bike,AM,'Lost all four Wolverine and Attack Cycle cases.')]:
  publish(n,tag,[peer,Cycle],'air_only_scout_tradeoff','Lost 0/4 Titans and 0/8 opposing launcher groups. Won 4/4 fighter cases. '+what,
  'At 1000 and 1140 the Lunar Buggy and Recon Bike share 35000 Light, speed 184 and a two-shot 15970 rocket at 5376. The Bike also has a conditional point defense. A stock attack cannot include it.',
  'High opportunity cost, different production, missing raid objective.','Check an exposed economic unit, mobile escort, stock and later point defense. Discriminate armor class and approach.','No claim that a fast scout must stop heavy armor. Army opening and captured seats require separate proof.')
 publish(FL,tag,[PB,Cycle],'aa_verified_counter_open','8/8 aircraft at 61.731% or better and 4/4 Wolverine. Against Recon Ranger only one 1.07% win. Both rocket infantry groups won every fight.',
 '950 buys 50000 Medium speed 70 behind Radar, four shots against air at 8409 and ground at 5606. A 400 scout is faster and lacks this separate long-range battery.',
 'Advertised tank counter missing.','Test tanks and second light hull with interception-range control, then chemical upgrade.','Do not count launcher infantry as the stated tank exposure.')
def walkers():
 tag=third
 publish(gun,tag,[mn,shard],'escort_verified_price_open','8/8 rifles at 23.84% or better, 4/4 TS fighter at 79.88% or better. Both tank groups won 8/8 with 65.752% or better. Equal-cost Mantis lost all four.',
 '500 for 60000 Medium at speed 75. A 500 Mantis buys 35000 Light at 120 and stronger direct vehicle pressure. An 800 Shard Walker has 80000 Medium but lost one rifle case. Keep the escort role comparison open.',
 'Low combat credit in two distinct enemy factions.','Verify escort protection and formation against mixed armor and infantry, price and timing across a second hostile pairing.','Enemies credited with killing Gun Walkers may have defeated an unprotected purchase. Kill credit is not absorbed damage.','Retain stock anti-infantry and anti-air escort job only.',extra=['../foreman/field1000/actors.csv'])
 publish(shard,tag,[gun,mn],'heavy_escort_inconsistent','3/4 against GDI minigunners, minimum 5.031%. 8/8 TS rifles and fighter. Beat one Battle Tank group and lost to Raider Buggy 0/4.',
 '800 buys 80000 Medium behind a Nerve Center, versus 500 and 60000 Medium Gun Walker at the same speed. Test range, splash, crowds and practical deployment for the premium.',
 'Fragile GDI response and armor leak.','Pair alternative rifle controls, supported delivery and large-group splash without erasing the Gun Walker role.','Rifle damage frontier is under review. Do not buff both escorts from the same anchor.')
 publish(mn,tag,[gun,la],'contradictory_air_and_ground','Lost all eight rifle and four Recon Ranger cases. Beat Wolverines 4/4, 1/4 vs Battle Tank. Contrary to air weakness beat Orca 4/4 at 81.538% or better. Actual CabalMantisGun allows Air.',
 '500 buys a mobile 35000 Light, speed 120 beam compared with 60000 Medium speed 75 Gun Walker. The equal-credit direct loss cannot price their different acquisition.',
 'Ground and air mismatch.','Check other aircraft and independent light targets. Resolve beam role before changing weapon rows.','Frontal delivery is sensitive to approach. Aircraft type and armor matter.')
 publish(la,tag,[mn,gun],'secondary_rocket_review','0/8 rifle groups yet 4/4 vs tanks and Wolverine. 1/4 vs both Recon Ranger and TS rockets. LatinBuggyRocket is active at base rank alongside the machine gun.',
 '700, 37500 Light speed 115 after promotion. Price the combination separately from rifle cars.','Promotion, MG, elite and rocket side effects.','Check stock rocket contribution, visible job and acquisition under upgrade with independent rifle pressure.','The MG tooltip omits a rocket. A tank victory does not isolate MG damage.')
 for n,peer,what in [(ed,ply,'Lost 0/4 to Plymouth.'),(ply,ed,'Won all four Trike cases at 93.982% or better.')]:
  publish(n,tag,[peer,la],'scout_armor_inversion','0/8 TD rifle groups yet 4/4 TS rifle groups and 8/8 armor groups. '+what,
  '300 for 32500 Scout, speed 140 on Eden. Plymouth buys 35000 Scout and speed 135 for 350. Both have 4000 raw Bullet Light damage.','Mismatch versus different rifle families and extreme tank margin.','Measure independent rifle, scout, anti-scout and exposed objective responses, then test narrow armor-specific flat rows.','Standard scout weapon does not require direct infantry superiority. Preserve scouting speed and access.')
def corrino():
 tag='corrino-01-orders';receipt='../foreman/intake/corrino-01-local/applied.json'
 for n,peer in [('corrino_sardaukar_berserker','corrino_sardaukar_sword'),('corrino_sardaukar_sword','corrino_sardaukar_berserker')]:
  a=select([tag],n);b=select(['corrino-01-pair'],n,'corrino-01')
  assert len(a)==len(b)==6
  v=draft(n,a,b,[peer,'wc2_orcs_grunt'],['decisions/'+n+'-001.json',receipt,'native/'+tag+'/controls.json','native/'+tag+'/contact.csv','corrino-01/resolved.json','corrino-extended-01/pairs.csv','../foreman/corrino01-delivery-proof.json'])
  x=next(z for z in a if z['opponent']==GT)
  v.update(decision='change',stage='delivery_integrated_role_open',technical_scope='Hit delivery confirmed under controlled conditions only. Pursuit restored on subject alone.',scope_verification='native_delivery_only',integration='isolated_test_build',integration_time=jload(D/receipt)['integrated_at'],reason='Physical delivery restored. With subject pursuit active this unit won 12/12 rifle, 4/4 Grunt and 4/4 Wolverine. Against armor '+x['losses']+' losses and '+x['timeouts']+' active timeouts. Defend control in the separate comparison. No counter credit from an unfinished fight.',native_ai_cases=24,native_ai_default='subject_only_opponent_defend',native_ai_result=summarize(a),price_status='pending_role_comparison',price_basis='Keep 600 for the direct same-price Grunt and ranged anti-heavy comparison. No price clearance without native Grunt pursuit.',blocker='Only the delivery repair is in the test tree. Five unresolved armor endings across two units.',risks='Garrisoned melee attack intentionally removed. Stance and line interception materially changed outcomes.',retest='Use full native 2000-tick extension, explicit Heavy counters and separate human stance. Keep delivery fix as parent.')
  write_event(n,2,v,1)
if __name__=='__main__':
 for f in [launchers,scouts,walkers,corrino]:f()
