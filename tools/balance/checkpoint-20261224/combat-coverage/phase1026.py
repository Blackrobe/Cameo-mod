"""Standing technical decisions and progression recommendations. Never infer approval from coverage."""
from field_gate import *
from order_outcomes import supersede
gates={
 U:('recommend_integrated_review','Keep 300. Credible live intended hits and opposing infantry response, dual-home use on the verified field image.','In 2fdb3a the modernized doctrine was ready at 15453. Only one of three above-start snapshots predates it. a3aa7e has 15 above-start observations and no logged Modernized purchase. Neither seat supplies exact rank or individual shot attribution. The two TS seeds differ.','Check an early rifle-heavy screen against an armor-heavy column and confirm whether the 300 launcher makes nearby counters obsolete. Preserve all existing infantry exposure.'),
 K:('field_review_margin_open','Keep 200 for controlled base findings. Two-map field presence is credible before and after Twin.','Both games include Twin, only one above-start snapshot before it against FutureTech. The worst native adverse Titan victory retained 21.583%.','Check a dispersed adverse armor approach, with and without an infantry line. Separate support and equipment.'),
 Y:('field_review_upgrade_open','Keep 400 stock price. Real field use in both native seats and continued losses to anti-vehicle infantry.','Both games reached Twin at 7120 or 7222 and AS42 survivors fell to 2/26. One additional foreign-seated use is excluded. Do not price upgraded damage from the match credit.','Verify a native role before any upgrade against a second line of screened armor. Check the same chassis after Twin separately.'),
 PB:('field_review_map_open','Keep 400 in the native scout role. Two enemy factions, both homes and credible field contact.','Only one observed map. In both TS GDI games vs Asian Alliance the maximum seen after ready was one at a time. Actual production of two or six does not establish group pressure.','Request Border Duel, preferably against TKM and a combined escort.'),
 C:('field_review_access_open','Keep 900 in controlled anti-armor and AA work.','First Ascended ready tick 10933 in 11580 ticks versus TD GDI with no contact. Five created in the Scrin game, one lost, no kill credit. Early standard test cannot substitute for two genuine promotions.','Verify another actual late promotion, two ready and in contact with an opposing push, then separate a Devout screen from Ascended.'),
 B:('field_review_access_open','Keep 440 technical role. Tooltip intake stands.','No qualifying Army Men purchase on this image. Broken deployment games are excluded.','Use repaired starts, verify native Barracks, paid rocket purchase and anti-armor use before field credit. Keep an Apache discharge clean-up control separate.')}
def review():
 q=readcsv(fout/'chronology.csv');m=[]
 for n in sorted(scope):
  v=roster[n];rows=[t for t in q if t['actor_id']==n];good=[t for t in rows if t['ordered_more_than_starters']=='True']
  tally=lambda k:many(sorted({t[k]for t in good}));count=lambda k:len({t[k]for t in good});total=lambda k:sum(int(t[k])for t in good)
  phase,held,risk,nextstep=gates.get(n,('role_only_price_open',v['technical_scope'],v['blocker'],v['retest']))
  state=v['price_status']
  evidence=[v['decision_record']]
  # Preserve source decision IDs across a second invocation after rollup regeneration.
  if n in gates:evidence=['decisions/'+n+'-'+str({U:3,K:3,Y:3,PB:1,B:7,C:3}[n]).zfill(3)+'.json']
  d=jload(D/evidence[0]);assert d['price_status']==state
  m.append(dict(actor_id=n,job_scope=d['technical_scope'],role='verified within stated role',price=d['price'],price_status=state,order_count=d.get('native_ai_cases',0),acquisition=d['gates'],phase=phase,actual_uids=count('uid'),own_seats=len(good),distinct_enemies=count('opponent'),distinct_maps=count('map'),enemies=tally('opponent'),maps=tally('map'),unique_match_ids=tally('uid'),created_in_eligible_seats=total('created'),lost_in_eligible_seats=total('lost'),combat_credit_in_eligible_seats=total('combat_kill_credit'),earlier_than_known_weapon_choice=total('above_start_pre_choice_snapshots'),at_or_after_known_weapon_choice=total('above_start_post_choice_snapshots'),access='ordered and above starters'if good else'ready without above-starter signal'if rows else'no qualified purchase proof',position=held,risk=risk,decisive_next=nextstep,integrated_decision='pending independent review',owner='pending',full=False,technical_proof=evidence[0],field_proof='field-1026/chronology.csv#actor_id='+n))
 assert len(m)==18 and sum(x['price_status']=='verified'for x in m)==6 and all(not x['full']for x in m)
 strict(fout/'phases.csv',encode(m))
 docs=['phases.csv','proof.json','chronology.csv','opponent-snapshots.csv','upgrade-windows.csv','credit.csv','excluded.csv']
 pf=['field-1026/'+name for name in docs]+['../foreman/field1026/match-index.json']
 for u in m:
  n=u['actor_id']
  if n not in gates:continue
  d=jload(D/u['technical_proof']);cnt=u['actual_uids'];role=u['phase']
  level=f"{cnt} distinct matches against {u['distinct_enemies']} opponents on {u['distinct_maps']} maps with native queue, ready and observed presence above map starters. {u['created_in_eligible_seats']} created, {u['lost_in_eligible_seats']} lost. {u['combat_credit_in_eligible_seats']} combat kill credit across these seats, including starters and any upgraded play."
  data=dict(field_evidence=level,phase_review=role,field_gate='field-1026/phases.csv#actor_id='+n,field_games=cnt,field_opponents=u['distinct_enemies'],field_maps=u['distinct_maps'],field_recommendation=u['position'],field_gate_risk=u['risk'],field_retest=u['decisive_next'],field_owner_review='pending',field_scope='Recomputed stronger exposure signal. Does not certify a finished unit or price beyond its existing scope. Active technique, insurance and reinforcement attribution remain limited.',blocker=u['risk'],retest=u['decisive_next'],risks=d['risks']+' '+u['risk'])
  if n==U:data.update(reason=d['reason']+' '+level+' 3800 and 7600 Titan kill credit on opposite TS homes. TKM rifle and sniper received 3300 and 1200 kill credit in the lost game. Retain 300 for integrated field review. No price or gameplay edit.')
  supersede(n,int(d['event'][-3:]),data,pf)
 print('reviewed',len(m),lp.hashfile(fout/'phases.csv'))
if __name__=='__main__':review()
