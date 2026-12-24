"""Independent field gates and Corrino evidence. Preserve every older technical decision."""
from risk1042 import *
hold={
 U:('recommend_integrated_review','Retain 300 and existing anti-armor role for integrated review. Four games over two maps include both TS homes and no requirement for an upgrade before use.','Modernized changes rockets, power and reach to 105%, damage taken to 95%. Phalanx can cut incoming damage to 90%. Actual ranks and shot attribution unresolved.','Run combined-01 with sparse and heavy screens and its 12-case human-default comparison. Reopen on a real rifle leak, field contradiction or severe stance reversal.'),
 Y:('recommend_integrated_review','Retain 400 AS42 as an anti-armor scout with secondary air utility. All four own-seat games provide observations before a direct choice and continued losses after fielding.','Twin and Incendiary replace the weapon. No in-game unit-level split of damage, rank or survival. Captured FutureTech purchases excluded.','Screened mixed armor and rifle-heavy reversal at equal cost against the same objectives as Pitbull. Check actual own-seat production before weapon choices and separate improved rockets.'),
 K:('field_review_modifier_open','Keep 200 for the verified base job. Require a second opponent before a passive effect or a purchase-matched stock mixed challenge.','Only 3 of 64 above-starter observations came before any direct upgrade, all in 5b326. Berezka enables cloak and 150% speed, NATO cuts damage taken to 75%. Pre-weapon alone is misleading. Titan adverse minimum 21.583%.','Test stock and screen contribution with AS42 versus TS GDI. Keep upgraded observations and any captured-yard play separate.'),
 PB:('field_review_map_open','Keep 400 controlled price. Three pre-modifier opponents in observations across four games including one fully after a firepower upgrade.','Only A Nuclear Winter. Projectile improvements change power and range to 120%. Maintenance changes speed to 110%, incoming damage to 90% and adds two healing traits.','Verify a second ordinary map vs TKM with early contact, then matched AS42 and Pitbull screens before either weapon improvement.'),
 B:('field_review_access_open','Retain 440 and corrected tooltip at the existing controlled scope. The same 6 independent rifle types defeat Bazooka across 24 further starts.','No qualifying field acquisition. Deployment defect explains zero-spend games and excludes them. No clean Apache contribution assumed.','Verify deployment and native paid purchase after a Barracks. Confirm battle use and map access before field movement.'),
 C:('field_review_promotions_open','Retain 900 controlled anti-armor and air role pending real promotion windows. In afa28 one created and lost and 900 Quad Truck credit with no opposing observation.','Five created in one qualifying game, none credited. In afa28 Dark Armament ready 11221 preceded first Ascended ready 13391, Networked Combat Protocols ready 13507. Both can improve reload and the latter power. Opponent contact missing in 07835 and afa28.','Test a real two-promotion late push with supporting Devout and a second map or opponent. Require live contact and distinct conditional treatment.')}
def decide():
 rows=timing();items=[]
 refs=['field-1042/'+p for p in ['proof.json','upgrade-windows.csv','effect-orders.csv','effect-timing.csv','effect-traits.csv','chronology.csv','credit.csv','opponent-snapshots.csv','traits.json.gz']]+['../foreman/field1042/match-index.json']
 controls=readcsv(G/'wave3-04-orders/pairs.csv')
 assert 24==sum(int(v['wins'])for v in controls if v['opponent']==B)and len({v['actor_id']for v in controls if v['opponent']==B})==6
 for n in ACT:
  good=[t for t in rows if t['actor_id']==n and t['eligible']]
  lg=lambda k:len({t[k]for t in good})
  sm=lambda k:sum(int(t[k])for t in good)
  src=frozen(n);phase,pos,risk,follow=hold[n];seen=sm('observations');cnt=lg('uid')
  assert (sm('pre_modifier'),seen)=={U:(27,29),K:(3,64),Y:(28,84),B:(0,0),C:(2,8),PB:(17,27)}[n]
  msg=f"{cnt} native matches, {lg('opponent')} opponents, {lg('map')} maps with queued, ready and above-starter exposure. {sm('created')} created, {sm('lost')} lost, {sm('combat_credit')} combat credit in those seats. {sm('pre_modifier')} of {seen} above-starter observations before the first direct modifier ready."
  items.append(dict(actor_id=n,decision=src['decision'],stock_price=src['price'],scope=src['technical_scope'],peers=src['same_job_peer'],cases=src['native_ai_cases'],price_evidence='decisions/'+src['event']+'.json',human_default=attrs(n)['human'],bot_default=attrs(n)['ai'],phase=phase,actual_uids=cnt,opponents=lg('opponent'),maps=lg('map'),pre_modifier=sm('pre_modifier'),pre_weapon=sm('pre_weapon'),modifier=seen-sm('pre_modifier'),n_pre_opponents=len({t['opponent']for t in good if t['pre_modifier']}),created=sm('created'),lost=sm('lost'),combat_credit=sm('combat_credit'),summary=msg,position=pos,risk=risk,retest=follow,full=False,owner='pending'))
 strict(FO/'review.csv',encode(items))
 strict(FO/'direct.json',jsonb(dict(entries={p:lp.hashfile(D/p)for p in refs+['field-1042/review.csv']},boundaries='Verified queue-ready time for exact owner against native actor prerequisites. Conditions include aliases. Rank, proximity, auras, gifts, temporary support and activation on individual actors are unknown. No direct upgrade ready is not proof of a stock shot. Above-starter snapshots may repeat a unit or a game. Monetary credits include starters and all upgrade states. Do not price late technology here.',scope='Six controlled stock prices, two recommendations to review in mixed play, no global acceptance. Match IDs are unique within actor and seat.')) )
 print(lp.hashfile(FO/'direct.json'))
 for row in items:
  n=row['actor_id'];src=frozen(n);phase,pos,risk,follow=hold[n]
  extra=['native/wave3-04-orders/'+fn for fn in ('pairs.csv','index.json','controls.json')]if n==B else[]
  d=dict(phase_review=phase,field_gate='field-1042/review.csv#actor_id='+n,field_games=row['actual_uids'],field_opponents=row['opponents'],field_maps=row['maps'],field_evidence=row['summary'],field_recommendation=pos,field_gate_risk=risk,field_retest=follow,field_owner_review='pending',field_scope='Own purchases with opponent count above starters. Pre-modifier reflects recorded direct ready only. All ordinary matches include insurance. No per-shot rank or activation proof.',blocker=risk,retest=follow,risks=risk+' Keep previous stock and delivery caveats in '+src['event']+'.',reason=src['reason']+' '+pos)
  supersede(n,precedents[n],d,refs+extra+['field-1042/review.csv','field-1042/direct.json'])
def blades():
 tag='corrino-extended-01-orders-2000';p=G/tag
 proof='../foreman/verified/0009-corrino-melee.json'
 run=R/'corrino-extended-01-candidate-2000-seed-880201'
 log=Path(jload(run/'receipt.json')['support'])/'Logs/lua.log'
 rounds=readcsv(p/'rounds.csv');data=[];sets=collections.defaultdict(list)
 for l in log.read_text(encoding='utf-8-sig').splitlines():
  if not l.startswith('TRACE_DMG '):continue
  i,t,s,amt,alive=l[10:].split(',');a=rounds[int(i)-1]
  if a['opponent']!='wc2_orcs_grunt':continue
  assert a['credits']==a['enemy_credits']=='3000'
  sets[a['actor_id'],s].append(int(amt))
  data.append(dict(actor_id=a['actor_id'],opponent=a['opponent'],round=i,tick=t,receiving=s,hp_loss=amt,alive=alive,aggregation='total hit point loss this tick, not individual hit'))
 assert len(data)>0
 strict(FO/'corrino-grunt.csv',encode(data))
 ctrl=readcsv(G/'wave3-04-orders/pairs.csv');wv=readcsv(G/'wave3-05-orders/pairs.csv')
 assert sum(int(z['wins'])for z in ctrl if z['opponent']=='ts_gdi_wolverine')==20
 assert sum(int(z['losses'])for z in wv if z['actor_id']=='ts_gdi_wolverine')==24
 for item in jload(D/proof)['items']:
  n=item['id'];assert item['state']=='role'and item['sha256']==lp.hashfile(D.parent/item['proof'])
  own=30400 if n.endswith('berserker')else 22800
  assert own in sets[n,'B']and 7988 in sets[n,'A']
  also=readcsv(p/'pairs.csv');by={x['opponent']:x for x in also if x['actor_id']==n}
  assert len(by)==6 and all(int(x['timeouts'])==0 for x in by.values())
  assert all(int(x['wins'])==(0 if k in ['ra1_soviets_dragunovantimaterialsniper','td_gdi_battletank']else 4)for k,x in by.items())
  a=by['wc2_orcs_grunt'];src=jload(D/'decisions'/f'{n}-003.json')
  text=f"Keep 600 provisionally. Five vs five at 3000 left {a['own_min_win_pct']}% or more. A 120k Heavy blade vs a 65k Plate Grunt has over 1.84 times the hull. At 50% base power, full flat damage to Plate is {own} vs Grunt 7520 to Heavy before percent and prone. Tick totals include {own} and 7988 respectively. The Grunt is not a neutral mirror."
  data=dict(scope_verification='native_verified',stage='pursuit_melee_role_verified_price_open',technical_scope='Retain repaired melee delivery in the isolated build. Native pursuit versus TS GDI line infantry. Dragunov and Battle Tank remain practical counters.',reason=src['reason']+' Wolverine separately lost 20/20 against five rifle types and 24/24 against the six W3-05 objectives. This is not a reliable blade price reference.',price_basis=text,risks='Melee vs Grunt and Tankbuster remain lopsided. The same Heavy armor affects incoming bullets and rockets. Exclude the earlier capped run, keep post-drift comparisons descriptive. No ordinary field acceptance.',blocker='Independent Heavy contact peer, role-credible comparison of Grunt versus those same objectives, and economic availability.',retest='Use both contact fighters against a second heavy melee peer or short-ranged anti-infantry unit, then confirm price against a working escort and a legal purchase. Keep 2000 tick limit and native attack orders.')
  supersede(n,3,data,[proof,'../'+item['proof'],'field-1042/corrino-grunt.csv',log.relative_to(D.parent).as_posix().join(['../','']),'native/wave3-04-orders/pairs.csv','native/wave3-05-orders/pairs.csv'])
if __name__=='__main__':decide();blades()
