"""Retain grade by scope. Per-unit actual orders and survivor telemetry are additional evidence."""
from price_second import *
from default01 import five,pursuit
from ledger import encode
g1='default-01-defend';g2='default-01-orders'
def supersede(n,prior,changes,proof):
 v=jload(D/'decisions'/f'{n}-{prior:03}.json')
 for key in ['at_utc','event','actor_id','supersedes']:v.pop(key,None)
 v.update(changes)
 v['proof']=many(list(v['proof'].split('|'))+proof)
 v['evidence_hash']=rawsha(jsonb({s:lp.hashfile(D/s.split('#')[0]) for s in v['proof'].split('|')}))
 return write_event(n,prior+1,v,prior)
def analyze():
 a=readcsv(G/g1/'rounds.csv');b=readcsv(G/g2/'rounds.csv')
 assert all(namekey(x)==namekey(y)and all(x[k]==y[k]for k in ['round','gap','orientation','rules_hash','seed','owner','opponent_owner','count','enemy_count','credits','enemy_credits']) for x,y in zip(a,b,strict=True))
 t=readcsv(G/g2/'contact.csv')
 p=G/'default-01-contrast.csv'
 items=[]
 for x,y,trace in zip(a,b,t,strict=True):
  assert trace['round']==y['round']
  items.append(dict(actor_id=y['actor_id'],opponent=y['opponent'],role=y['role'],treatment=y['case'],round=y['round'],gap=y['gap'],orientation=y['orientation'],a_credits=y['credits'],b_credits=y['enemy_credits'],arm_a_order=y['subject_stance'],arm_b_order=y['opponent_stance'],old=x['outcome'],ordered=y['outcome'],changed=x['outcome']!=y['outcome'],hp_old=x['hp_pct'],hp_ordered=y['hp_pct'],enemy_hp_old=x['enemy_hp_pct'],enemy_hp_ordered=y['enemy_hp_pct'],ticks_old=x['ticks'],ticks_ordered=y['ticks'],first_in=y['first_hurt'],first_out=y['enemy_first_hurt'],first_loss=y['first_loss'],enemy_first_loss=y['enemy_first_loss'],last_enemy_loss_hp=trace['last_enemy_hurt'],ending_gap_cells=trace['final_observed_distance_cells']))
 strict(p,encode(items))
 assert len(items)==144 and sum(i['changed']for i in items)==5
 assert all(i['treatment']=='pursuit_only'for i in items if i['changed'])
 assert jload(G/g2/'controls.json')['actor_stances']==2064
 proof=['native/'+f for f in ['default-01-contrast.csv',g1+'/index.json',g2+'/index.json',g2+'/controls.json',g2+'/contact.csv']]+['../foreman/default-01-contrast2.json']
 for n in five:
  s=[x for x in select([g2],n) if x['opponent']in (L,O,T)]
  w=cmp(s);assert len(w)==3
  ensure(w[T],4,21);ensure(w[L],0,51);ensure(w[O],4,85)
  msg=f"Bot-default stances in 12 matched openings. Four Titan wins at {w[T]['spend']}/{w[T]['enemy_spend']} with at least {w[T]['own_min_win_pct']}% HP, four fighter wins with at least {w[O]['own_min_win_pct']}%, four losses to TS rifles leaving at least {w[L]['enemy_min_win_pct']}% enemy HP."
  seq=6 if n==B else 2
  past=jload(D/'decisions'/f'{n}-{seq:03}.json')
  route={B:'Verify real purchases and mixed vehicle defense in both starts. Cover a clean Apache leaf and troop timing without crediting the earlier suspect pilot.',C:'Devout and Ascended promotions appeared with the Ascended ready at t10088. Unit queue 10321, ready 11227, opposing contact 12210. Confirm a second faction and ordinary play without forced tech. Check medium armor and infantry screens.',K:'Repeat poor-facing Titan with changed budget and formation. Verify infantry screens and rocket upgrades separately from stock.',U:'Check same-credit duel with TS Nod, plus an opponent beyond Yuri. Verify Modernized Equipment and elite separately.',R2:'Wave3-01 adds a high-HP Mammoth group. Require a separate single sniper and expensive target control. A group killing on first damage does not demonstrate one individual hit.'}[n]
  watch=' The adverse Titan floor is now 21.583% under native pursuit and 21.619% under the new Defend reference. Initial floor 37.779% did not hold. Keep a margin watch.'if n==K else ''
  extra=['../foreman/natural02/match-index.json','price-02/seat-evidence.csv']
  if n!=R2:extra+=['../foreman/verified/000'+('3'if n in [B,C]else '4')+'-specialist-prices.json']
  changes=dict(native_ai_default='verified_orders_only',native_ai_cases=12,native_ai_result=msg,reason=past['reason']+' '+msg+watch,order_scope='Primary counts are the original controlled-order starts. Twelve additional both-AI-default cases are a separate verification, never full-match proof.',retest=route,risks=past['risks']+watch,stance_reference='native/default-01-contrast.csv#actor_id='+n)
  if n==C:changes.update(blocker='No blocker for base price. One actual gated appearance only. Do not infer combat value from an appearance.',technical_scope='Keep 900 in the controlled base role. One actual promotion and production path observed against Scrin.')
  supersede(n,seq,changes,proof+extra)
 bld=[x for x in items if x['actor_id']==M];assert len(bld)==4
 assert [i['last_enemy_loss_hp']for i in bld]==['349','619','486','653']
 supersede(M,2,dict(reason='At 3000 versus 3000 in both arms, zero damage under Defend. With AttackAnything, hit all four times and destroyed three or four of six plants. Four timeouts. Last observed damage at ticks 349, 619, 486 and 653. Nearest remaining centers 7.254 or 8.515 cells at the end.',native_ai_cases=4,native_ai_default='subject_only_fixed',stage='siege_contact_verified_clearance_open',blocker='Single center order and four-cell plant spacing leave outlying targets beyond 6.846 range. Use a single visible objective before judging siege.',retest='One visible target, explicit attack order, elapsed time and range with and without spotter. Then check screened and powered defense.'),proof)
 print('case changes',sum(i['changed']for i in items),lp.hashfile(p))
if __name__=='__main__':analyze()
