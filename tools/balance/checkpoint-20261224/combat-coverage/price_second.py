"""Reconcile both calibration sets with independent seat-qualified game events at stock prices."""
from price_first import *
from stance_audit import tags as prior_groups
from collections import defaultdict
p2='calibration-02-base'
R2='ra1_soviets_dragunovantimaterialsniper';F2='ra1_soviets_firerocketsoldier';K='tkm_rocketeer';Y='tkm_as42';J='japan_tankbuster';U='asianalliance_tankkiller';M='terran_marauder'
H='harkonnen_rockettrooper';I='ixian_rockettrooper';Q='ordos_rockettrooper';CR='corrino_trooper';LC='corrino_sardaukar_laser'
P='ts_gdi_powerplant'
twelve=[R2,F2,K,Y,J,U,M,H,I,Q,CR,LC]
roster=twelve+walk
pack=D/'price-02'
sources=D.parent/'foreman/natural02'
def natural():
 md=jload(sources/'match-index.json')
 assert lp.hashfile(sources/'match-index.json')=='e28b57006fd7df6f57201b3f1b6a9bcccf3cc41d61bac918ddbabc6bb1085f25'
 for f,sha in md['files'].items():assert lp.hashfile(sources/f)==sha
 joined=defaultdict(list)
 side={(x['uid'],x['seat']):x for x in readcsv(sources/'sides.csv')};assert len(side)==28
 events={(x['uid'],x['seat'],x['actor']):x for x in readcsv(sources/'events.csv')}
 foreign={(x['uid'],x['seat'],x['actor'])for x in readcsv(sources/'foreign.csv')}
 for x in readcsv(sources/'actors.csv'):
  k=x['actor']
  if k not in roster:continue
  s=side[x['uid'],x['seat']];assert x['faction']==s['faction'] and x['opponent']==s['opponent']
  key=x['uid'],x['seat'],k
  if key in events:assert all(events[key][col]==x[col]for col in ['first_queued','first_ready'])
  own=x['seat_matches_roster']=='True' and x['producer_matches_roster']=='True'
  assert (key not in foreign)==own
  signal=bool(int(x['opposing_engagements']) or int(x['combat_kill_credit'])or x['credited_attackers']not in ('','{}'))
  qualified=bool(own and x['first_queued']and x['first_ready']and signal and int(x['created']))
  joined[k].append(dict(x,insurance_pct=s['insurance_pct'],qualifies=qualified,foreign=not own,source='foreman/natural02/actors.csv',note='Seat and queue signals. No per-purchase identity, damage attribution, role or price proof.'))
 strict(pack/'seat-evidence.csv',encode_all([u for n in roster for u in joined[n]]))
 return joined
def prepared():
 curated.audit('calibration-02')
 assert lp.hashfile(G/p2/'index.json')=='997be755546212b74ee55d6571348123edb3b773ab9f5a2ebacab611da9ddcac'
 assert jload(G/p2/'index.json')['sources'][0]['sha256']=='ad6b767d2ce6c9133a9be7ad8e703434a7e12d6c2eace35f792fc8ebab823eb9'
 groups=prior_groups+[p2]
 pa={n:select(groups,n,'base')for n in roster}
 assert all(len(rows)==len(cmp(rows))for rows in pa.values())
 rows=[x for n in roster for x in pa[n]]
 details=[];budgets={};hashes={}
 for n,group in pa.items():
  a=A[n];b=a['Buildable']
  z=next(v for k,v in a.items()if k.startswith('Armament')and 'GARRISON'not in k and isinstance(v,dict)and v.get('Weapon')and basic(v))
  w=W[z['Weapon']]
  hits=[(k,v)for k,v in w.items() if k.startswith('Warhead')and isinstance(v,dict)and 'Damage'in v and 'Concrete'not in k]
  data=dict(actor_id=n,price=price(n),hp=field(a,'Health','HP'),armor=field(a,'Armor','Type'),second_armor=field(a,'Armor@Secondary','Type'),speed=field(a,'Mobile','Speed'),vision=field(a,'RevealsShroud','Range'),queue=b['Queue'],gate=b.get('Prerequisites',''),duration_modifier=b.get('BuildDurationModifier',''),weapon=z['Weapon'],condition=z.get('RequiresCondition',''),range_world=w.get('Range',''),reload=w.get('ReloadDelay',''),shots=w.get('Burst','1'),projectile=field(w,'Projectile'),targets=w.get('ValidTargets',''),primary_raw=hits[0][1]['Damage'],global_modifier=field(a,'FirepowerMultiplier@GlobalBuffs','Modifier'),other_components='|'.join(k+'='+v['Damage']+'/'+v.get('PercentageDenominator','-')for k,v in hits[1:]),upgrades='|'.join(v.get('Weapon','')for k,v in a.items()if k.startswith('Armament')and 'GARRISON'not in k and isinstance(v,dict)and v.get('Weapon')!=z['Weapon']),source=a['__source'])
  details.append(data)
  budgets[n]=[price(n)-25,price(n),price(n)+25] if n in twelve else[price(n)]
  assert all(int(g['unit_price'])==price(n) and int(g['count'])*price(n)==int(g['spend']) and int(g['enemy_count'])*price(g['opponent'])==int(g['enemy_spend'])and float(g['gap_pct'])<=5 and g['revision']=='base' for g in group)
 assert len([x for x in rows if x['group_id']==p2])==36
 for fname,ls in [('same-objectives.csv',rows),('peer-traits.csv',details),('affordability.csv',affordability(budgets,[600,900,1000,1200,1300,1680,1800,1920,2000,2100,2200,2520,2600,2800,2850,3000,3150,3800,3900,4400,4800,5200]))]:
  strict(pack/fname,encode_all(ls))
 joined=natural()
 for f in ['same-objectives.csv','peer-traits.csv','affordability.csv','seat-evidence.csv']:hashes[f]=lp.hashfile(pack/f)
 strict(pack/'provenance.json',jsonb(dict(groups={k:lp.hashfile(G/k/'index.json')for k in sorted({r['group_id']for r in rows})},hashes=hashes,role_orders='Controlled Defend plus single attack-move. Opponent also Defend except fixed plant. Human order only where appropriate. AI stance separately.',roster=acq['hash'],seat_index=lp.hashfile(sources/'match-index.json'),measure='Native locked games at exact stock prices. Other prices are arithmetic sensitivities. Raw weapon data is not a final hit or DPS.',actors=len(roster),pairs_including_price_references=len(rows))))
 return pa,joined
def judge(pa,joined):
 files=['price-02/'+f for f in ('provenance.json','peer-traits.csv','same-objectives.csv','seat-evidence.csv','affordability.csv')]+['native/calibration-02-checks.json','stance-01/roster.csv','../foreman/natural02/match-index.json','default-01/stances.csv']
 old={n:1 for n in twelve};old[H]=2;old[I]=old[Q]=0
 def event(n,peers,scope,reason,cost,follow,risk,price_state='verified',block='',stage='base_job_and_price_verified',verify='native_verified',dec='retain',more=[]):
  rows=pa[n];proof=files+more
  q=[u for u in joined[n] if u['qualifies']]
  v=draft(n,rows,[],peers,proof)
  v.update(technical_scope=scope,reason=reason,price_basis=cost,risks=risk,blocker=block or 'No technical blocker for this base-order decision. Validate AI behavior, acquisition and field use separately.',retest=follow,scope_verification=verify,stage=stage,decision=dec,price_status=price_state,integration='unchanged_base'if dec=='retain'else'pending',pricing_scope='Stock base purchase and fit under matched Defend orders. No owner, combined arms, technology or autonomous signoff.',order_scope='Defend after HoldFire, both sides, single attack-move. One fixed passive objective for Marauder.',full_match_qualified=many(sorted({u['uid']for u in q})),verified_seat_opponents=many(sorted({u['opponent']for u in q})),foreign_seat_games=many(sorted({u['uid']for u in joined[n]if u['foreign']})),natural_evidence='price-02/seat-evidence.csv#actor='+n if joined[n] else 'no qualifying appearance recorded',native_ai_default='pending',price_controls=many(k for k in peers if k in pa))
  write_event(n,old[n]+1,v,old[n] or None)
 for n in [K,U,R2,H,CR,LC,J,M]:
  h=cmp(pa[n]);assert len(h)==5
  for k,w,floor in [(GT,4,28),(T,4,32),(GL,0,65),(L,0,19)]:ensure(h[k],w,floor)
  if n not in (J,M):ensure(h[O],4,69)
 for n in [I,Q]:
  h=cmp(pa[n]);assert len(h)==3
  ensure(h[T],4,8);ensure(h[L],0,74);ensure(h[O],4,88)
 h=cmp(pa[Y]);ensure(h[T],4,56);ensure(h[O],4,83);ensure(h[GT],4,68);ensure(h[S1],0,37);ensure(h[G1],4,25)
 ensure(cmp(pa[F2])[T],3,14);ensure(cmp(pa[J])[U],4,34)
 assert cmp(pa[M])[P]['timeouts']=='4'and cmp(pa[M])[P]['no_dmg_dealt']=='4'
 event(K,[A0,U,S1,B],'Retain the 200-credit mobile anti-vehicle specialist at base. Air is a separately observed benefit.',
 'At 2600 versus 2600, 13 Rocketeers beat two Battle Tanks in all four starts with at least 64.339% HP. At 2800 versus 2850, all four Titan wins left at least 37.779%. Eleven versus one fighter at 2200 each won four with at least 94.263%. Both rifle groups won all eight with at least 79.425%.',
 'At 200, fifteen fit 3000 versus ten Tank Killers at 300. Speed 60 and a 6214-range shot trade against just 9000 HP, 18000 raw per 64 ticks and 37.779% floor versus Titan. Atreides at the same price has 40000 HP, speed 42 and a 24000 shot per 64, finishing the same four Titan starts with at least 80.551%. The TKM unit pays for high count through losses to cheap lines and is effective at its actual job.',
 'Default-01 then other map and opponent. Confirm approach, structure exposure, rifle screens, air mission and rocket upgrade availability in normal TKM play.',
 'TKM lost all 74 produced against FutureTech even with 64870 combat credit. Enemy TKM units followed a captured yard. Neither credit nor foreign production proves value. Incendiary mode drops Air. No upgrade priced.')
 event(U,[S1,K,I,B,J],'Retain base anti-armor and air role at 300 with ordinary Barracks access.',
 'Nine for 2700 versus two Battle Tanks at 2600 won four with at least 69.803% HP. Thirteen at 3900 versus four Titans at 3800 won four with at least 63.623%. Seven at 2100 versus one 2200 fighter won four with at least 95.197%. Eight rifle losses left at least 74.959% opposing HP.',
 'At 300, ten fit 3000. A 17000 HP body with 34000 raw per 75 ticks and range 6460 trades reload and reach against the same-price TS Nod 12000 HP, 24000 per 52 and range 6694. At identical 3900 versus 3800 the TS minimum was 18.84%. Air floors 95.197% and 93.221% were close. Radar-gated Japan beat the 2700 group at 2800 in all four comparisons. Maintain this reachable specialist while testing the favorable heavy result.',
 'Default-01 and independent opponent beyond Yuri. Compare direct versus TS Nod at 3000, plus post-doctrine air and rifle exposure before pricing upgrades.',
 'Asian Alliance produced 37 in one game against Yuri with 22 losses and 10200 combat credit. Modernized equipment and elite variants are distinct. High heavy survival needs monitoring with screens.')
 event(R2,[B,U,K,F2],'Keep the doctrine-gated heavy sniper role. Hold final price for single-shot exposure.',
 'Six at 2520 versus 2600 Battle Tanks and seven at 2940 versus 2850 Titans won all eight with at least 59.409% HP. Five at 2100 versus one 2200 fighter won all four on first damage at ticks 4,4,60,61. All eight rifle counters won with at least 71.429% HP.',
 '420 buys a slow 20000 HP, speed 40, range 5804 shooter behind Conscription. Seven fit 3000 versus six Bazookas. Titan floor 59.409% resembles the Bazooka 54.093%, but the rifle ends Titan starts in 33–126 ticks versus 209–323. The 207030 flat component and five percentage components make single-hit exposure a pricing dependency.',
 'Default-01. Check one shooter versus single tank, helicopter and expensive support target under a screen. Compare overkill against mobile decoys, cooldown 85 and access to the doctrine before finalizing the price.',
 'Four fighter kills on first incoming hit are group salvos. Per-shot damage was not logged. No qualifying natural appearance. Do not extrapolate this to all air or armor.',
 'hold_alpha','Per-shot overkill and doctrine value are unresolved.','job_verified_alpha_review')
 for n,heavy,ts,line in [(H,'87.213','74.074','19.811'),(CR,'86.884','80.178','31.028')]:
  event(n,[A0,K,I,Q],'Retain demonstrated anti-tank and anti-air role with rifle exposure. Do not clear the 200-credit price.',
  f'Four wins each versus Battle Tank at 2600/2600, Titan at 2800/2850 and fighter at 2200/2200. Own HP floors {heavy}%, {ts}% and 97.686%. Eight rifle losses with at least {line}% opposing HP in the TS sample.',
  'The 40000 HP, speed 42 chassis buys fifteen units for 3000. Same-weapon Ixian and Ordos with 12000 HP, speed 48 and detection buy ten at 300. TKM buys fifteen at 200 with 9000 HP and secured a 37.779% Titan floor. Compare fixed-cost durability before changing availability.',
  'Isolate HP at 200 first against both armor controls, rifles and aircraft. Then test peer pressure and a separate affordability variant.',
  'The three low-cost houses have distinct supply routes. Only Harkonnen and Atreides passed full field-trait equivalence. Detection, upgrades, rank, and an extra Corrino priority cannot be priced by inheritance.',
  'review_same_weapon','Durability and per-credit fleet size are confounded.','job_verified_price_outlier',more=['native/equivalent-traits.csv','native/comparison-differences.json'])
 for n,line in [(I,'76.721'),(Q,'74.098')]:
  event(n,[U,S1,A0,H],'Review thin anti-armor margin. Keep detector utility separate.',
  f'Thirteen at 3900 beat four Titans at 3800 in all four starts, but weakest survival was only 8.215%. Seven at 2100 beat a 2200 fighter with 88.207% remaining or better. All four rifles won at 1800/1800 with at least {line}% remaining.',
  '300 gives ten per 3000, identical to Asian Tank Killer with 17000 HP and a 63.623% Titan floor. This body has 12000 HP and cloak detection. Its weapon is shared with three 40000 HP 200-credit peers, so do not alter the global missile.',
  'Hold 300, isolate HP against the same Titan, rifle and air groups. Add Battle Tank, a non-TS line and one actual cloaked threat before deciding the detector premium.',
  'Only one tank class so far. Upgrades replace the queue option. A detector test cannot assume concealed targets are automatically visible.',
  'hold_margin','Worst-case Titan survival is not decisive. Need actual detection and second independent tank.','margin_investigation','native_review','unresolved')
 event(LC,[CR,C,U],'Keep the durable laser infantry role provisional. Review damage delivery and availability together.',
 'At 5400/5200 versus Battle Tanks and 4800/4750 versus Titans, eight wins left at least 28.434% HP. Titan finishes took 707–959 ticks. At 4200/4400 fighter wins left at least 69.627%. Eight rifle defeats left at least 46.091% opposing HP.',
 'At 600 five fit 3000. One 120000 HP Heavy body costs three 40000 HP Troopers. Troopers finished the Titan test in 104–248 ticks with at least 80.178% remaining at a different unit count. Heavy armor, laser delivery and escort utility may justify some difference. Price after the comparison group settles.',
 'Add opponent scatter and group timing, mixed screens, low counts, and a long-range anti-Heavy answer. Check laser and percentage delivery before modifying the price.',
 'Late solo victories can hide a slow practical response to a push. Do not compare different numbers of tanks as identical exposure.',
 'hold_tempo','Need viable unit-count and time-to-stop comparison.','job_verified_tempo_review')
 event(J,[U,H,LC],'Retain tested tank-killing job only. Verify the air claim before final price.',
 'At 4000/3900 and 2800/2850, eight tank wins left at least 82.097%. At 2800/2700 four peer wins left at least 34.585%. Both rifle packs won all eight counters with at least 76.481% left.',
 '400 buys a 48000 HP Plate unit at radar tech, versus 17000 HP None at 300 from Asian Barracks. Seven fit 3000 instead of ten. Same earned-credit counts let the 400 unit beat the 300 unit, with 50 build duration modifier and a distinct tech gate.',
 'Check air acquisition before and after Advanced Plasma Weapons. Test aimed orders and default stance. Confirm intended player description and cost versus prism delivery.',
 'The base beam excludes Air and the charged beam includes it, but both DEFAULT and ATTACKANYTHING masks exclude Air. A tooltip claim does not establish delivered AA.',
 'hold_air','Need stocked and upgraded air-use checks and doctrine context.','tank_role_verified_air_open')
 event(M,[J,LC,C],'Keep armor results and repeat building objective with a stance that can target structures.',
 'Eight Heavy wins left at least 59.532% HP. Eight rifle counters won. Three at 3000 against six power plants at 3000 caused no damage through 1250 ticks in four starts.',
 '1000 buys three 90000 HP Plate units with a 50 build duration modifier at Academy. Unlike 900-credit Ascended, this is ground-only with an advertised building role. Its 10000 versus 10450 Titan comparison is a large commitment, not a typical early purchase.',
 'Default-01 includes only the four building replacements. If still no shot use a single explicit attack and check primary target masks and pathing.',
 'Defend excludes Ground and Structure for this actor. AttackAnything includes both. Passive plants are an objective and do not prove sustained value against defended structures.',
 'hold_building','The controlled order cannot demonstrate the building role.','siege_replacement','native_review','unresolved')
 event(F2,[R2,U,B],'Review vehicle consistency before price. Preserve rifle and air behavior while checking impact.',
 'Four Battle Tank wins at 4000/3900 with 29.906% floor. At 2800/2850 only three of four Titan wins, weakest survivor 14.286%, Titan side retained 26.813% in the loss. Four air wins at 4400/4400. Both rifle groups won all eight counters.',
 '400 is close to the 420 Conscription sniper but requires Inferno. Seven fit 3000. Compare the 16000 HP body, area fire and off-role hazards before any price change.',
 'Check independent Titan formation, moving armor and mixed splash under both stances. Keep Scorched Earth separate and inspect shared weapons.',
 'A close Titan result cannot justify broader area damage. Check reflected or lingering hits and keep teammate exposure in scope.',
 'hold_margin','Titan role not reliably decisive.','margin_investigation','native_review','unresolved')
 event(Y,[K,'td_gdi_humvee','td_nod_buggy'],'Keep fast anti-vehicle and air observations. Review purchase as a scout.',
 '12/12 intended including Titan at 2800/2850 with 56.729% minimum and fighter at 4400/4400 with 83.743%. At 3200/3150 it beat all four GDI rockets with 25% minimum, but TS Nod rockets won all four at 2800/2700 with at least 37.235% enemy HP left.',
 'At 400 this is twice the Rocketeer and seven fit 3000. Speed 150, 27500 Scout HP and 10000 vision support scouting. The extra speed and quick reload must be checked against pursuit and scout peers before approving the bundle.',
 'Test comparable scouts at matched cost, a reliable launcher and rifle counter at native stances. Compare economy access, intercepts and an exposed objective. Preserve TKM upgrade paths.',
 'The GDI launcher is a poor universal control. One natural TKM appearance and foreign TKM captures are distinct. No credited value conversion to DPS.',
 'hold_scout','Need an independent scout benchmark and counter under appropriate pursuit.','specialist_counter_open','native_review','unresolved')
if __name__=='__main__':
 pa,joined=prepared()
 print('calibration 02',len(pa),len(joined),lp.hashfile(pack/'provenance.json'))
 if 'write'in sys.argv:judge(pa,joined)
