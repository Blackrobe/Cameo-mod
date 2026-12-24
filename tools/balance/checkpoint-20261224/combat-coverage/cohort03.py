from price_second import *
from ledger import encode
g='w2-p-09-replay'
def correct():
 names=[A0,H,CR,I,Q,'trooper'];z=A[A0]['DetectCloaked'];assert z=={'$':'','Range':'1c768','RequiresCondition':'!disabled','DetectionTypes':'GroundCloak, Hijacker'}
 assert all(A[n]['DetectCloaked']==z for n in names)
 path=D/'price-03/dune-vision.csv'
 strict(path,encode([dict(actor_id=n,weapon='D2K_Rocket_Trooper',hp=field(A[n],'Health','HP'),speed=field(A[n],'Mobile','Speed'),price=price(n),detection=A[n]['DetectCloaked']['Range'],types=A[n]['DetectCloaked']['DetectionTypes'],requires=A[n]['DetectCloaked']['RequiresCondition'],sight=field(A[n],'RevealsShroud','Range'),source=A[n]['__source'])for n in names]))
 for n,prior in [(A0,2),(H,3),(CR,2),(I,1),(Q,1)]:
  v=jload(D/'decisions'/f'{n}-{prior:03}.json')
  for key in ['at_utc','event','actor_id','supersedes']:v.pop(key,None)
  v['correction']='No detector premium. The older reference to detection as an advantage of the 300-credit units was unsupported. All six have identical base DetectCloaked, subject to !disabled.'
  v['proof']+='|price-03/dune-vision.csv';v['evidence_hash']=rawsha(jsonb({s:lp.hashfile(D/s.split('#')[0]) for s in v['proof'].split('|')}))
  v['price_basis']='At 200, fifteen 40000 HP units fit 3000 with speed 42. At 300, ten 12000 HP units fit 3000 with speed 48. All use the same base rocket and 1c768 GroundCloak and Hijacker detection. Improved speed alone does not justify the present survivability gap. Test HP alone, then reconsider price in light of role and tech.'
  v['risks']='Opening and replacement tech vary. DetectCloaked is shared. The Corrino priority differs. Compare the common 300 Trooper separately. Any HP adjustment also affects rank, passenger and casualty outcomes.'
  if n in [I,Q]:
   v['technical_scope']='Review thin anti-armor margin under identical base detection.'
   v['blocker']='Thin Titan floor. Need a second tank class and a same-price alternative.'
   v['retest']='At 300 isolate durability, then compare Battle Tank, Titan, air and rifle matchups against the same-price TS and Asian launchers. Preserve the faction replacement conditions.'
  write_event(n,prior+1,v,prior)
def decide_rockets():
 proof=['native/'+g+'/checks.json','../foreman/harkonnen-replay-80/receipt.json','native/calibration-01-base/rounds.csv','price-02/seat-evidence.csv','../foreman/natural02/match-index.json','price-02/peer-traits.csv','price-02/same-objectives.csv','price-02/affordability.csv','wave3-01/pairs.csv']
 for n in [S1,N1]:
  rows=select([g,cal],n);h=cmp(rows)
  v=draft(n,rows,[],[U,B,K]if n==S1 else [G1,S1,B],proof)
  assert all(r['rules_hash']==('4c902589461a0dec'if r['group_id']==g else 'd9bca9e2fa09800d')for r in rows)
  v.update(stock_comparability='Harkonnen death replay was the only rule difference on TD GDI matchups. Tested units, their weapons and target behavior unchanged per complete isolated manifest and replay.',order_scope='Controlled Defend, both starts, human default, pending native pursuit.',native_ai_default='pending')
  if n==S1:
   ensure(h[GT],4,38);ensure(h[T],4,18);ensure(h[GL],0,90);ensure(h[L],0,79);ensure(h[O],4,93)
   tt=[x for x in readcsv(G/cal/'rounds.csv')if x['actor_id']==n and x['opponent']==T]
   assert [float(x['hp_pct']) for x in tt]==[67.716,66.43,18.84,53.767]
   u=[x for x in readcsv(D/'price-02/seat-evidence.csv')if x['actor']==n and x['qualifies']=='True']
   assert len({x['uid']for x in u})==3 and len({x['opponent']for x in u})==2
   v.update(decision='retain',integration='unchanged_base',scope_verification='native_verified',stage='base_job_price_margin_watch',price_status='verified',technical_scope='Keep the 300-credit early anti-tank and AA role in controlled engagement. Track the adverse Titan margin.',reason='12/12 intended wins. Nine for 2700 versus 2600 Battle Tanks left at least 38.478%. Seven at 2100 versus a 2200 fighter left 93.221% or more. At 3900/3800 the Titan floor was 18.84%, five bodies left at tick 211. The other three wins retained 53.767–67.716%. Both rifle groups won every counter with at least 79.014% remaining.',
    price_basis='At 300 ten fit 3000. With 12000 HP, speed 50, range 6694, damage 24000 per 52 ticks it trades well against the same-price Asian 17000 HP, speed 51, range 6460 and 34000 per 75. The Asian squad keeps more HP against Titans. TS Nod on the opposing side beat the 440 Army launcher 4/4 at 3000 vs 3080 with a 56.355% floor. The latter is context only, with Army taking the adverse start.',
    risks='One weak Titan margin calls for inspection. It was a win with five survivors, not an HP floor transferable to other starts. Three valid AI games vs two factions are contact evidence on one map with insurance. No causal claim from those games.',
    blocker='No price-only fix justified. Hold wider clearance until the 18.84% outlier and Medium response are checked.',
    retest='Wave3-01 adds the Light Tank. Repeat adverse Titan under both AI stances and distinguish Tiberium Core missiles from base. Test mixed infantry screens.',
    full_match_qualified=many(sorted({x['uid']for x in u})),verified_seat_opponents=many(sorted({x['opponent']for x in u})),pricing_scope='Technical decision at actual purchase and stock stance only. No owner approval.')
  else:
   ensure(h[GT],3,38);ensure(h[GL],0,95);ensure(h[O],4,56)
   v.update(stage='armor_inconsistent',decision='unresolved',scope_verification='native_review',integration='no_decision',price_status='hold_margin',technical_scope='Preserve air and rifle control. Seek a second vehicle reference before tuning the anti-armor kit.',
    reason='At 2730/2600 only three of four Battle Tank wins. One loss left the tank group 14.852%. Four fighter wins left at least 56.408%. Four infantry losses left at least 95.433% enemy HP.',
    price_basis='At 390 seven fit 3000, the same count as the 420 Dragunov but TD Nod is early and not gated by a doctrine. The 300 TS launcher currently stops armor more reliably. Do not change price until checking a common additional target.',
    risks='One defeat against one tank class does not isolate poor armor damage or tech, especially given the independent 2/4 split opposite Army Bazooka.',
    blocker='Missing common Titan and second rifle evidence.',retest='Repeat against Titan and TS rifles. Include the 450 GDI launcher on the same objective. Protect the air target and rank branches.')
  write_event(n,2,v,1)
if __name__=='__main__':correct();decide_rockets()
