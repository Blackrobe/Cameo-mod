"""Selected combat decisions from the first common-target pack, including actual and hypothetical purchases."""
from decisionio import *
import curated
cal='calibration-01-base'
B='army_bazooka';C='cabal_ascended';R0='cabal_rocketcyborg';A0='atreides_rockettrooper'
T='ts_gdi_titan';L='ts_gdi_lightinfantry';O='ts_gdi_orcafighter';GT='td_gdi_battletank';GL='td_gdi_minigunner'
G1='td_gdi_rocketsoldier';N1='td_nod_rocketsoldier';S1='ts_nod_rocketinfantry';R1='ra1_allies_rocketsoldier'
walk=[B,C,R0,A0,G1,N1,S1,R1]
tags=[cal,'w2-p-00','w2-p-03-prefix','w2-p-04','w2-p-08','army-lean-03','army-lean-04']
def base(n):
 return select(tags,n,'base')
def cmp(x):
 return {r['opponent']:r for r in x}
def ensure(r,win,life):
 assert r['cases']=='4' and int(r['wins'])==win and not any(int(r[k])for k in ('timeouts','draws'))
 if win==4:assert float(r['own_min_win_pct'])>=life
 if win==0:assert float(r['enemy_min_win_pct'])>=life
 assert float(r['gap_pct'])<=5
def affordability(ns,amounts):
 rows=[]
 for n,levels in ns.items():
  assert price(n)in levels
  for budget in amounts:
   for level in levels:
    size=min(budget//level,limit(n));rows.append(dict(actor_id=n,purchase_price=level,actual=level==price(n),budget=budget,whole_units=size,remaining=budget-size*level,extra_for_next=(size+1)*level-budget,source=A[n]['__source'],scope='Arithmetic purchase thresholds. No hypothetical combat or timing credited.'))
 return rows
def fileset():
 curated.audit('calibration-01')
 paired={n:base(n) for n in walk}
 m=[dict(**row,wave='common'if row['group_id']==cal else 'prior')for data in paired.values()for row in data]
 path=D/'price-01'
 strict(path/'same-objectives.csv',encode_all(m))
 ns={B:[400,440,480],C:[850,900,950],R0:[600,650,700],A0:[175,200,225,250,275,300],G1:[450],N1:[390],S1:[300],R1:[480]}
 strict(path/'affordability.csv',encode_all(affordability(ns,[900,1200,1300,1760,1800,1920,2200,2600,2700,2850,3000,3080,3800,3900,3960,4400,4500,9500,9900])))
 assert all(len(vals)==len(cmp(vals)) for vals in paired.values())
 details=[]
 for n in walk:
  xx=A[n];b=xx['Buildable']
  details.append(dict(actor_id=n,price=price(n),armor=field(xx,'Armor','Type'),secondary=field(xx,'Armor@Secondary','Type'),hp=field(xx,'Health','HP'),speed=field(xx,'Mobile','Speed'),sight=field(xx,'RevealsShroud','Range'),limit=b.get('BuildLimit',''),queue=b['Queue'],unlock=b.get('Prerequisites',''),duration=b.get('BuildDuration','actor-default'),duration_modifier=b.get('BuildDurationModifier','queue-default'),field_weapons=many(a['Weapon']for a in arms(n)if basic(a)),source=xx['__source']))
 strict(path/'peer-traits.csv',encode_all(details))
 proofs={r['group_id']:lp.hashfile(G/r['group_id']/'index.json')for r in m}
 assert jload(G/cal/'index.json')['sources'][0]['sha256']=='a7ffe855dd6f41814aeb3971dd13f21cf46240a2bb449425db3426a9aff93bca'
 strict(path/'provenance.json',jsonb(dict(groups=proofs,calibration_input=lp.hashfile(D/'calibration-01/pairs.csv'),roster_base=acq['hash'],owners='Resolved per actor and checked in each raw Lua round.',price_scope='Technical keep/change at base rank. Price sensitivity is inventory arithmetic, only actual prices have combat proof. No integrated or human acceptance implied.',hashes={k:lp.hashfile(path/k)for k in ['same-objectives.csv','affordability.csv','peer-traits.csv']})))
 for n in walk:print(n,[(x['opponent'],x['wins'])for x in paired[n]])
 return paired
def decide(p):
 proof=['price-01/'+n for n in ['same-objectives.csv','affordability.csv','peer-traits.csv','provenance.json']]+['native/calibration-01-checks.json','hazards/wave2-route.csv']
 for t in sorted({r['group_id']for q in p.values()for r in q}):proof.append('native/'+t+'/index.json')
 h={n:cmp(v)for n,v in p.items()}
 for n in [B,C,R0,A0]:
  score=h[n]
  own=p[n]
  for target,expected,hp in [(GT,4,50),(T,4,42),(L,0,31),(GL,0,60)]:
   ensure(score[target],expected,hp)
  if n!=R0:ensure(score[O],4,85)
  extra=[];comparison=[];scope='native_verified';dec='retain';pricestate='verified';stage='base_job_and_price_verified';integration='unchanged_base';extra_data={}
  if n==B:
   ensure(h[B]['td_nod_lighttank'],4,55);ensure(h[B]['td_gdi_orca'],4,93);ensure(h[B]['td_nod_minigunner'],0,93)
   ensure(h[B][G1],4,23);ensure(h[B][S1],0,56);ensure(h[B][N1],2,0)
   ensure(h[S1][T],4,18);ensure(h[S1][O],4,93);ensure(h[R1][T],0,35)
   comparison=select(['army-lean-03','army-lean-04'],n,'army-01')
   assert len(own)==11 and len(comparison)==5
   peers=[G1,N1,S1,R1]
   extra=['native/army-rocket-peers.csv','../foreman/intake/army-bazooka-01/applied.json','../foreman/army-01-native-proof.json','../foreman/lean-comparison.json']
   title='Keep 440 at Army Barracks. Base field rockets versus Heavy and Medium armor, helicopters and rifle counters.'
   reason='20/20 intended wins, lowest 54.093% of friendly HP surviving. All 12 rifle-counter defeats left opponents at 90.483% or higher. Even the adverse Titan openings resolved in 298–323 ticks. Head-to-head wins against GDI, Nod and TS rockets were 4/4, 2/4 and 0/4. The higher health did not eliminate counterplay.'
   price_reason='Keep 440. At 3080, seven beat seven GDI at 3150, split against eight Nod at 3120 and lost to ten TS at 3000. Versus a 2200 TS Orca Fighter, five at 2200 retained at least 85.724% in 83–120 ticks, five GDI at 2250 at least 82.325% in 76–134 ticks. The Army squad needed 209–323 ticks against Titans at 3960 vs 3800 while TS at 3900 vs 3800 needed 112–211 ticks with less safety. Army 30k Flak and 6910 range buy durability at lower Heavy flat damage per tick than TD. At 400 a player can buy seven at 3000 instead of six. At 480 the 2200 group falls from five to four. Neither change is warranted by the observed tradeoffs.'
   blocker='No technical blocker for the tested job and base price. Ready for paired Army versus TD and TS full-match review.'
   risks='No claim for AP or garrison, formation splash, production timing, or actual mixed rosters. Apache leaf remains excluded because of the potential pilot-death terrain path.'
   retest='Verify actual 440 purchases, rifle accessibility, tank screening and mixed defense in both spawn orders versus TD and TS. Check a clean Apache and a fighter separately. No full faction decision from the arena.'
   integration='tooltip_integrated_only';extra_data['integration_time']=jload(D/'decisions/army_bazooka-005.json')['integration_time']
  elif n==C:
   assert len(own)==5 and score[GT]['spend']=='2700' and h[R0][GT]['spend']=='2600' and h[B][GT]['spend']=='2640'
   assert all(h[a][GT]['enemy_spend']=='2600'for a in (C,R0,B))
   peers=[R0,B,S1]
   title='Keep 900 for the promoted heavy-armor and helicopter role with a rifle weakness. Base field loadout only.'
   reason='12/12 intended wins against GDI Battle Tank, TS Titan and TS Orca Fighter. Worst surviving group 62.822%. Lost 8/8 against TD and TS rifles whose survival floor was 53.889%. Three Ascended beat two 1300-credit tanks in 165–247 ticks. Rifle pressure remains useful.'
   price_reason='Keep 900. The same two Battle Tanks cost 2600. Three Ascended cost 2700 and retained at least 62.822%, compared with four ordinary Cyborgs at 2600 with 50% remaining and six Army Bazookas at 2640 with 57.727%. At 850 three fit a 2600 budget, at 950 only two fit the tested 2700 budget. The premium buys 70k HP, Medium secondary armor, two 36k rounds and 9000 range. Ordinary Cyborgs have 45k HP, Light secondary armor and three 12k rounds at 8753. Devout and rank-one promotion path is a real opportunity cost. Grounded on the tank comparison because unpromoted air acquisition is impaired.'
   blocker='No blocker for the promoted field role and 900 in the tested context. Promotion purchase and availability in normal matches remain to be verified.'
   risks='The Titan purchase was 9900 versus 9500, well above an opening budget. Aircraft behavior of the unpromoted unit cannot price this upgrade. Multi-armor stacking, escorts and support fire may change the outcome.'
   retest='Force neither promotion nor free tech in full matches. Verify Devout and rank-one path, counter availability and actual appearance. Add a Medium opponent and compare with corrected Rocket Cyborg after acquisition testing.'
   extra_data['gate_detail']=field(A['cabal_promotion_ascended'],'Buildable','Prerequisites')
  elif n==R0:
   assert score[O]['timeouts']=='4'and score[O]['first_out']=='214,495,445,441'
   scope='native_failure_verified';dec='change';stage='air_acquisition_failed';integration='isolated';pricestate='blocked_by_trait'
   peers=[C,B,S1];extra=['cabal-02/receipt.json','cabal-02/resolved.json']
   title='Correct the air target priority before judging 650. The anti-armor role and rifle weakness are independently seen.'
   reason='Eight tank wins with at least 42.657% remaining, eight rifle defeats. Four TS Orca Fighter timeouts at 4550 vs 4400 after 1250 ticks each. First opposing damage came at ticks 214–495 despite incoming fire at 17–63. Damage occurred, but the automatic Air priority is absent.'
   price_reason='Hold at 650 while targeting is tested. Four at 2600 beat two 1300-credit Battle Tanks with a 50% floor, compared with three promoted units at 2700 with 62.822%. That does not establish the value of the missing air behavior.'
   blocker='Automatic acquisition is under test. Current AA is too slow for the intended job.'
   retest='Check CABAL 02 against the same TS air target with both facings and gaps. Compare time to first impact, survivors and unchanged tank, rifle, movement and NavalYard filtering.'
   risks='Retaliation or ground attack can produce incidental aircraft damage. A timeout is not a win. Recheck Dark Armament and the flyer mix.'
  else:
   ensure(score[G1],4,92);ensure(score[N1],4,92);ensure(score[S1],4,78)
   peers=['harkonnen_rockettrooper','corrino_trooper','ixian_rockettrooper','ordos_rockettrooper',S1]
   extra=['native/comparison-differences.json','native/equivalent-traits.csv','calibration-02/pairs.csv']
   title='Keep anti-armor and air job with rifle weakness. Review the early 200-credit bundle separately.'
   reason='All 12 main role starts won with at least 80.551% HP. Rifles won all eight counters. Fifteen at 3000 defeated all three peer groups, retaining at least 78.141% against TS and over 92% against both TD squads.'
   price_reason='The 200-credit price is under review. The 40k body has the same base weapon as twelve-thousand-HP Ixian and Ordos at 300, although the latter also buy detection and speed. Raising to 250 would reduce a 3000-credit group from fifteen to twelve. Compare same-weapon control groups before choosing HP and price.'
   blocker='Require calibration 02 same-weapon peers and separate affordability decisions for each faction. No approval of the current price.'
   stage='job_verified_price_outlier';pricestate='review_same_weapon'
   risks='Peer duels alone overstate general utility. TS rifles at 1920 still beat ten at 2000 with at least 31.727% left. Preserve an early unit that can actually stop tanks.'
   retest='After the controlled siblings, isolate durability at fixed price, then compare near-equal purchases at the resulting price against tank, aircraft, rifle and rocket groups.'
  prior=5 if n==B else 1
  v=draft(n,own,comparison,peers,proof+extra)
  v.update(technical_scope=title,reason=reason,price_basis=price_reason,risks=risks,blocker=blocker,retest=retest,scope_verification=scope,stage=stage,decision=dec,price_status=pricestate,integration=integration,pricing_scope='Base purchase with stated prerequisites and actual enemy budgets. Not human, upgrade, timing or full-match signoff.',**extra_data)
  write_event(n,prior+1,v,prior)
if __name__=='__main__':
 p=fileset()
 if 'write'in sys.argv:decide(p)
