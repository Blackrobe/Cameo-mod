"""Use full match and co-deployment records to review exact stock roles. No inferred building wins, promotion, upgrade or ground effects."""
from risk1042 import *
from decisionio import read_bundle
import gzip
from pathlib import Path
origin=D.parent/'foreman/field1150';z=D/'field-1150-early';o=z/'scrin';mix=D/'mixed-proof-03'
walk='scrin_gun_walker';rush='scrin_disintegrator';swarm='scrin_buzzers';heal='scrin_corrupter';seek='scrin_seeker';tank='scrin_devourer_tank'
ids=[walk,rush,swarm,heal,seek,tank]; e0='wave3-08-orders'
def field():
 m=jload(origin/'match-index.json')
 assert all(lp.hashfile(origin/f)==sha for f,sha in m['files'].items())and len(m['proof'])==31
 assert all(lp.hashfile(D.parent/k)==sha for k,sha in jload(z/'proof.json')['raw'].items())
 refs={x['uid']:x for x in m['proof']};links={}
 for num,report in [('01','field01-image-use-29-32'),('02','field02-image-use-33-34')]:
  p=D.parent/'foreman'/(report+'.json');im=D.parent/('foreman/field-build-'+num+'/manifest.json')
  q=jload(p);assert lp.hashfile(im)==q['build']
  for x in q['groups']:
   if not x['run'].startswith(('economy_31_','economy_32_','economy_33_','economy_34_')):continue
   uid=x['uid'];sc=refs[uid];rep=D.parent/sc['source_path'];launch=D.parent/'economy'/x['launch']
   assert lp.hashfile(launch)==x['driver'] and 'field-build-'+num in launch.read_text() and sc['seed']==x['seed']and x['run']==rep.name
   assert x['source']==lp.hashfile(rep/'proof.json')and jload(rep/'proof.json')['started_utc']==x['started']
   links[uid]=dict(image=num,source=x['source'],wrapper=x['driver'],started=x['started'],uid=uid,run=x['run'],yaml=jload(im)['candidate_yaml'],seed=x['seed'])
 assert len(links)==4
 strict(o/'image.csv',encode(list(links.values())))
 events=readcsv(origin/'events.csv');c=readcsv(z/'chronology.csv');up=readcsv(z/'upgrade-windows.csv')
 scoped=[];rows=[]
 for n in ids:
  use=[v for v in c if v['actor_id']==n and v['ordered_more_than_starters']=='True']
  uids={v['uid']for v in use};maps={v['map']for v in use};opps={v['opponent']for v in use}
  if n in (walk,rush,swarm):
   assert len(use)==9 and (len(uids),len(maps),len(opps))==(8,2,4)and uids>=set(links)
   assert all(int(v['queued'])<=int(v['ready'])<=int(v['above_start']) for v in use)
   assert not [x for x in up if x['actor_id']==n]
  for x in c:
   if x['actor_id']!=n:continue
   uid=x['uid'];seat=x['seat'];extra=links.get(uid,{})
   ev={y['actor']:y for y in events if y['seat']==seat and y['uid']==uid}
   p='scrin_portal'if n in (swarm,rush)else'scrin_warp_gate'
   gate=ev.get(p,{}).get('first_placed','')
   if uid in links and n in (walk,rush,swarm):assert gate and int(gate)<=int(x['queued']) and float(x['insurance_pct'])>0
   scoped.append(dict(**x,image=extra.get('image','unlinked'),run=extra.get('run',''),producer_checked=p,producer_placed=gate,acquisition_note='Ordered and ready with above-starter observation'if x['ordered_more_than_starters']=='True'else 'Outside ordered and observable set. Exclude from qualifying totals.'))
  rows.append(dict(actor_id=n,matched_seats=len(use),distinct_uids=len(uids),distinct_enemies=len(opps),maps=len(maps),linked=sum(v['uid']in links for v in use),**{k:sum(int(x[k])for x in use)for k in ['created','lost','combat_kill_credit','all_kill_credit']},scope='Includes both seats of one mirror where applicable. Explicitly excludes other images from stock linkage. No per-shot, upgrade, charge or effect credit.'))
 strict(o/'field.csv',encode(scoped));strict(o/'summary.csv',encode(rows))
 return {x['actor_id']:x for x in rows}
def tactics():
 v=jload(mix/'proof.json')
 assert v['outcome_match']==15 and v['first_difference']==1
 assert all(lp.hashfile(mix/k)==s for k,s in v['outputs'].items())
 assert all(lp.hashfile(D.parent/k)==s for m in ('ai','human')for k,s in v[m]['files'].items())
 comp=jload(D.parent/'foreman/combined-comparison-03.json')
 assert comp['identical_result']==15 and comp['seed']==880603
 cases=readcsv(mix/'cases.csv');groups=readcsv(mix/'groups.csv')
 assert len(cases)==52 and len(readcsv(mix/'units.csv'))==632
 results=[]
 for x in cases:
  members={a['actor_id']:a for a in groups if a['mode']==x['mode']and a['round']==x['round']}
  assert x['winner'] in {'A','B'}
  if x['package']=='one-walker':
   assert (x['winner']=='A')==(x['profile']=='armor-escort')
   if x['winner']=='A' and x['mode']=='ai':assert int(members[rush]['alive'])==7 and float(members[rush]['pct'])>=64
  if x['package']=='two-walkers' and x['profile']=='disc-seven':
   assert (x['winner']=='B')==(x['mode']=='ai' and x['round']=='15')
   assert int(members[rush]['alive'])==0
   if x['winner']=='A':assert float(members[walk]['pct'])>=22.68
  if x['package']in ['walkers','disintegrators']:
   assert (x['winner']=='A')==((x['profile']=='armor-escort')==(x['package']=='disintegrators'))
  results.append(dict(**x,**{ab+'_'+k:members.get(n,{}).get(k,'')for ab,n in [('walker',walk),('demolition',rush)]for k in ('count','alive','hp','hp0','pct')}))
 strict(o/'mixed.csv',encode(results))
 q=read_bundle('wave3-03-orders');p=read_bundle('wave3-04-orders');q2=read_bundle(e0)
 assert sum(int(x['wins'])for x in q if x['actor_id']==walk and x['role']=='intended')==12
 assert sum(int(x['losses'])for x in q if x['actor_id']==walk and x['role']=='counter')==8
 assert sum(int(x['losses'])for x in p if x['opponent']==walk)==20
 assert all(x['timeouts']=='0'for x in p if x['opponent']==walk)
 hold=[x for x in q2 if x['opponent']in [rush,K]]
 assert len(hold)==12 and all(int(x['losses'])==4 for x in hold)
 raw=readcsv(D/'native'/e0/'rounds.csv');hh=[x for x in raw if x['opponent']in [rush,K]]
 assert len(hh)==48
 assert [(x['round'],x['count'],x['enemy_count'],x['enemy_survived'],x['enemy_hp'],x['enemy_hp_pct']) for x in hh if x['round']in ['12','28']]==[('12','2','15','5','53844','19.145'),('28','3','16','1','2696','1.872')]
 strict(o/'armor-controls.csv',encode(hh))
def record():
 o.mkdir(exist_ok=True);s=field();tactics()
 refs=['../foreman/combined-comparison-03.json','../foreman/field1150/match-index.json','../foreman/field01-image-use-29-32.json','../foreman/field02-image-use-33-34.json','../foreman/field-build-01/manifest.json','../foreman/field-build-02/manifest.json','combined-03/readiness.csv','combined-03/adapter.json','combined-03-human/plan.json']
 refs+=['mixed-proof-03/'+x for x in ['proof.json','cases.csv','groups.csv','units.csv']]+['field-1150-early/'+x for x in ['proof.json','chronology.csv','credit.csv','upgrade-windows.csv','opponent-snapshots.csv']]+['native/'+p+'/pairs.csv'for p in ['wave3-03-orders','wave3-04-orders',e0,'escort-probe-01-stock-orders','dune-01-stock-orders']]+['native/'+e0+'/rounds.csv']+['field-1150-early/scrin/'+v for v in ['image.csv','summary.csv','field.csv','armor-controls.csv','mixed.csv']]
 note='Two maps and two starts versus TS GDI on each, different seeds, insurance active. No global or human approval. Only the four named games linked to specific builds in this review. Starting and reserve counts are distinct from unique purchases. Mixed co-presence is a subset of each actual formation. Rifle counts differ between teams and stance traces diverge in the first row. Natural opposing factions include the mirror.'
 strict(o/'proof.json',jsonb(dict(summary=s,limits=note,refs={k:lp.hashfile(D/k)for k in refs})))
 refs+=['field-1150-early/scrin/proof.json']
 for n,i in ((walk,1),(rush,4)):
  info=s[n];gg=n==walk
  assert (info['created'],info['lost'],info['combat_kill_credit'])==((112,99,54080) if gg else (1042,933,58610))
  price_text='At 500 for 60000 Medium HP, speed 75, Mantis buys speed 120 and only 35000 Light at 500. The Walker wins the matched 3000 duel 4/4, floor 24.549%. Against stock GDI rifles at 1500 vs 1540 it wins 4/4, floor 23.84%, compared with cheaper or more mobile escorts failing that job. Its 800 Shard peer retains dual aircraft utility and weaker rifle reliability. Both tanks defeat it. Seven line infantry plus anti-infantry support still threaten the 1450 mix.' if gg else jload(D/'decisions/scrin_disintegrator-004.json')['price_basis']
  reason='Solo anti-infantry and fighter role 12/12, losses to armor 0/8 wins. Five opposite rifle subjects lost 20/20 to this unit. 3 Walkers beat the Disc screen 4/4 and lost to armor 4/4. Two with three Disintegrators beat seven rifles plus two Disc Throwers in 3/4 AI, 4/4 Defend, retaining at least 22.688% walker HP in wins. All accompanying Disintegrators died in those tests.'if gg else 'The earlier 12/12 armor, 0/8 rifle and 8/8 unguarded structure findings hold. Another 24/24 as the counter against six tanks. Heavy Koda gap12 negative start finished with 5 of 15 alive, 19.145%. Ten demolition infantry alone beat Titan and Wolverine in 4/4 at 1500 but lost 4/4 against a dense rifle and Disc screen. In the one-Walker line all seven survived armor encounters on AI.'
  risk='Counter pressure changes if TD rifles, TS rifles or Disc Throwers, Wolverine, TS Buggy, tank anchors, upgrades or escort prices change. Teams do not isolate damage by actor. Trial composition is not proof of individual AI escort orders.'if gg else 'Very high attrition including 193/193 and 175/175 in two losses. A tower-screened approach remains open. No general damage increase. Separate Heavy Koda adverse control from the disputed TKM floor. Armor probes had the tank as subject.'
  goal='Keep 500 unchanged for the current stock anti-infantry and air escort. Reopen on altered rifle, screen or scout controls.'if gg else'Keep 150 unchanged for base anti-armor and unprotected structure pressure. Verify a defended objective separately.'
  e='TS GDI four games ordered after verified Gate. 67 created, 60 lost with 38540 combat credit. Falcon and Jumpjet credit in #31, Falcon, Hammerhead and Zone Orca in #32. Pitbull credited against Walkers in both.'if gg else'TS GDI four games ordered after verified Portal. 670 created, 589 lost, 45070 combat credit. #32 included 5000 in harvester and 1000 in Barracks and Power Plant credit. The two losses and two wins use different seeds.'
  change=dict(stage='base_role_price_and_field_reviewed'if gg else'base_role_price_field_defense_pending',technical_scope=goal,decision='retain',integration='unchanged_stock_field_builds_01_02',phase_review='field_review_stock'if gg else'field_review_siege_defense_open',field_gate='field-1150-early/scrin/proof.json',field_recommendation=goal,field_scope=note,field_games=8,field_opponents=4,field_maps=2,field_owner_review='pending',field_evidence=e,field_gate_risk=risk,price_basis=price_text,price_status='verified',pricing_scope='Base role, matched counter, peer and cost-weighted mixed outcomes. No manual or late-tier judgment.',mixed_receipt='mixed-proof-03/proof.json',mixed_ai_cases=28,mixed_default_human_stance_cases=16,reason=reason,risks=risk,blocker='Independent stock review, upgrade risk and player acceptance remain.'if gg else'Protected building check missing. Keep general price separate from guarded penetration.',retest=goal+' '+risk,field_retest=risk)
  if not gg:change['mixed_ai_cases']=28
  supersede(n,i,change,refs)
 supersede(K,5,dict(price_watch='Heavy Koda r28 2696/144000 = 1.872%, one survivor. R27 kept 21.847%. Different 3200 vs 3300 and orientation from the 150 Scrin comparison. Do not average with repeated Titan results.',blocker='Keep 200 in existing technical scope. Do not broaden price clearance with a 1.872% win and few pre-modifier field observations.',retest='One new four-start Rocketeer-as-subject job check, 16x200 against three 1100 Heavy Koda. Contrast casualties, first contact and HP with tank-as-subject r25-28, then verify a direct upgrade branch and ordinary stock exposure.',counter_confirmation='24/24 as the opposing launcher in W3-08. No independent price clearance attributed to these wins.'),refs)
 print(lp.hashfile(o/'proof.json'))
if __name__=='__main__':record()
