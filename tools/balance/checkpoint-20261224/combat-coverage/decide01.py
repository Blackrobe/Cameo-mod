"""Write immutable, evidence-specific technical judgments. No auto verdicts."""
from role_pairs import *
from verify_decisions import recordtime,hashfile,rel
from scoped import write_new
P=D/'decision-evidence-01.csv'
assert hashfile(P)=='7bfda29d51c57bba4a9cc61d1f03dc3cde45d41e2d6387917d8589d838217bc3'
records=readcsv(P)
folder=D/'decisions';folder.mkdir(exist_ok=True)
def decide(n,decision,scope,reason,risks,retest,peer,price_basis,blocker,stage='baseline',measured=True):
 candidates=[(i,x)for i,x in enumerate(records,2)if x['actor_id']==n]
 assert candidates or not measured
 target=set();against=set()
 def summarize(group):
  if not group:return ''
  x=group[0]
  text=f"{x['opponent']} {sum(y['outcome']=='won' for y in group)}/{len(group)} wins, "+str(sum(y['outcome']=='timeout'for y in group))+" timeouts"
  survivors=[float(y['remaining_pct']) for y in group if y['outcome']=='won']
  loss=[float(y['enemy_remaining_pct']) for y in group if y['outcome']=='lost']
  if survivors:text+=f", weakest win {min(survivors):.1f}% group HP"
  if loss:text+=f", weakest surviving opponent {min(loss):.1f}% group HP"
  return text
 pairs=collections.defaultdict(list)
 for _,row in candidates:
  pairs[row['opponent']].append(row)
  if row['role']=='counter':against.add(row['opponent'])
  elif row['role']=='intended':target.add(row['opponent'])
 proof=[f"{P.name}#actor_id={n}"] if candidates else []
 if n.startswith('scrin_'):proof+=[rel(SCRIN/'scorecard.csv'),rel(SCRIN/'matchups.csv'),'scrin-verified.txt']
 if n=='scrin_devourer_tank':proof+=[rel(SCRIN/'effects.csv')+'#test=field bonus']
 if n.startswith('army_'):proof+=['army-01/resolved.json','army-01/receipt.json']
 key=n+'-001'
 p=folder/(key+'.json')
 data={'event':key,'at_utc':recordtime(),'actor_id':n,'decision':decision,'technical_scope':scope,'reason':reason,'tested_subject':measured,'case_count':len(candidates),'measured':many(summarize(g)for k,g in sorted(pairs.items())),'credit_validation':'Each row within 5 percent of lower spend and within both caps'if measured else 'No completed paired proof','tested_intended':many(sorted(target)),'tested_counters':many(sorted(against)),'price':price(n),'same_job_peer':many(peer.split()),'price_basis':price_basis,'source':A[n]['__source'],'proof':many(proof),'evidence_hash':hashfile(P) if candidates else '','retest':retest,'risks':risks,'blocker':blocker,'stage':stage,'integration':'baseline' if stage=='baseline'else 'isolated','owner_acceptance':'pending','prior_credit':n.startswith('scrin_'),'validated_revision':('s50'if n.startswith('scrin_')else '60346f3b0002576c')if measured else ''}
 assert all(x in eligible for x in peer.split())
 if p.exists():data['at_utc']=json.loads(p.read_bytes())['at_utc']
 write_new(p,(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n').encode('utf8'))
decide('scrin_buzzers','retain','Anti-rifle role at current price','48/48 against basic rifles across close, reversed and synchronized starts. Worst 41.7% HP. Both tank types stopped every trial.','Cheap melee mass is vulnerable to choke geometry and projectile splash. Visual approval remains pending.','Retest against rapid area fire and mixed screening. Repeat on any rifle, pathing, Flak or movement adjustment.','td_gdi_minigunner td_nod_minigunner','120 falls between 110 and 130 line infantry. Speed and short reach justify a specialized early purchase.','')
decide('scrin_devourer_tank','retain','Anti-vehicle performance and field bonus','48/48 tank starts won with at least 30.7% HP. 0/8 vs rifles. Measured green and blue bonus reaches about 130%, clear, red and gold stay at 100%.','Margin approaches 30%. Terrain access and rifle screening influence conversion to a match win.','Check escort composition in both TS Nod starts, exit from resource fields and fresh controls when tank or rifle peers move.','ra1_allies_tankdestroyer td_gdi_battletank','1250 is between a 1200 Tank Destroyer and a 1300 Battle Tank. The 930 Light Tank receives more bodies per equal spend.','')
decide('scrin_seeker','retain','Light vehicle and helicopter interception, base purchase','48/48 primary starts won with at least 41.6% HP. No win against 40 screening or tank starts.','Scrin mirror against Stormriders remains variable. Detection and mixed convoy coverage require separate review.','Recheck cloak detection, retreat, mixed escort and Stormrider timing. Repeat if opponent AA or Light armor changes.','td_gdi_humvee td_nod_buggy','650 is a 60 to 90 premium over TD scouts for hover, air interception and detection.','')
decide('army_bazooka','retain','Nod light armor and rifle counter. Gameplay only.','Nod tank fights 4/4 won, weakest 52.5% group HP. All 4 rifle fights lost with at least 93.1% opponent HP remaining. Correct the misleading infantry tooltip separately.','Only TD Nod in first sample. Do not assume the AA and Heavy role from AP weapon stats.','Replay TD Nod with synchronized orders, then both heavy armor and air.','td_gdi_rocketsoldier td_nod_rocketsoldier','440 is within the 390 to 450 TD rocket band. Tier-one Army Barracks gives immediate access.','GDI, AA and revised staging remain','tooltip_only')
decide('army_machinegunner','change','Test a field-only anti-infantry correction','0/4 vs rifles and 4/4 vs light tanks reverses the role. Current 19k Plate, sight shorter than gun range, narrow tolerance and high medium damage mirror RA1 Allies. Try 36k HP, 7 cells sight, tolerance 8, increase Flak and None to 220 and lower vehicle multipliers. Keep original garrison weapon.','Too much focus fire or durability, unchanged burst downtime and lower light vehicle damage. Allied fire, rank and garrison need regression checks.','Require wins over rifles and rockets on both starts. Tanks should prevail. Compare GDI, Nod, AA exposure, friendly fire and RA1 counterpart.','ra1_allies_machinegunner td_gdi_humvee','Keep 560 at level two until the field kit beats equal-spend infantry. Price matches the Allied gunner and GDI Humvee.','Paired validation pending','candidate')
decide('army_biplane','change','Restore acquisition of vehicle targets','All four attack-move starts against light tanks ended at 1250 ticks with 100% HP on both sides and no first hit. Live priorities omit Vehicle. Add a Vehicle condition only.','A light tank is not a Scout. This is an acquisition finding. Fighter path and short gun range can still limit passes.','Verify both Scout targets actually take damage. Check tank first hit, infantry, AA, normal flyby and ammo depletion.','ra1_soviets_yakscoutplane army_plane','900 between the 800 Yak and the 1200 bomb-capable Attack Plane. No price or gun edit.','Paired validation pending','candidate')
decide('army_plane','unresolved','Shared missing vehicle priority on the bomb-equipped sibling','Same vehicle omission as Biplane. Candidate adds Vehicle to acquisition without altering the bombs, ammo or gun.','No baseline events in first wave. Bomb armament may force a different pass.','Compare vehicle acquisition, ammo and AA under identical starts.','army_biplane ra1_soviets_yakscoutplane','1200 reflects added bombs. No price decision yet.','Actual attack pass needed','candidate',False)
decide('army_halftrack','unresolved','Loaded transport plus field flak','Both tested matchups lost. Initial cargo contains two Grunts, a Bazooka and a Grenadier. Hull-only scoring ignores 870 in starting cargo.','Buffing hull risks a cheap armored troop bundle. The tower shares both weapons.','Use full loaded cargo, unload at two distances, count passenger HP, check AA and the bare hull.','ra1_soviets_flaktruck','980 matches the 980 Soviet Flak Truck. The Army cargo would cost 870 separately.','Cargo-aware arena required')
decide('army_grenadier','unresolved','Siege versus stationary and slow targets','Lost all four moving rifle tests but won all four against light tanks. Tooltip promises stationary and slow target performance. The grenade is shared with Soviet Grenadier.','Army body has 30k versus 14k Soviet and 15k GDI at 230, but is slower.','Compare Wood and Concrete TTK with GDI and Soviet Grenadiers. Compare moving rifles, medium and heavy armor at both ranges.','ra1_soviets_grenadier td_gdi_grenadier','All three cost 230. Check the HP and speed swap before any price change.','Objective and peer tests required')
print('events',len(list(folder.glob('*.json'))))
