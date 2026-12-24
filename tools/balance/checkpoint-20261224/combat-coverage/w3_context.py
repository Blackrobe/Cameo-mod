"""Evidence from ordinary opponents and common objectives. Log events are not per-unit provenance."""
from wave3 import *
import json,re
from collections import defaultdict,Counter
out=D/'price-04';field_dir=D.parent/'foreman/field1000'
tags3=['wave3-01-orders','wave3-02-orders']
names=[dis,shock,cb,sch,S1,R2,rpg,'trooper',AM,Bike,Cycle,FL,Y,PB]
stages={'tkm':['tkm_upgrade_twinrocketsupgrade','tkm_upgrade_cryorocketsupgrade','tkm_upgrade_incendiaryrocketsupgrade'],'ts_nod':['ts_nod_upgrade_tiberiumcoremissiles'],'td_nod':['td_nod_upgrade_blackmarketupgrades','td_nod_promotion_chemicalattackbike'],'forgotten':['forgotten_upgrade_chemicalweapons'],'schwarzermond':['schwarzermond_upgrade_vrilinfusion'],'ra1_soviets':['ra1_soviets_doctrine_inferno','ra1_soviets_doctrine_conscription']}
def rawfield():
 meta=jload(field_dir/'match-index.json')
 assert all(lp.hashfile(field_dir/f)==sha for f,sha in meta['files'].items())
 sides=readcsv(field_dir/'sides.csv'); results=readcsv(field_dir/'actors.csv')
 item=[];mins=[];files={};check=[];gates=[];skipped=[]
 for entry in meta['proof']:
  uid=entry['uid'];seatdata=[z for z in sides if z['uid']==uid]
  assert len(seatdata)==2
  root=(D.parent/entry['source_path']).resolve()
  assert root.is_relative_to(D.parent.resolve())
  def get(key):
   f,=root.rglob('cameo-ai-'+key+'*.jsonl');sha=lp.hashfile(f)
   assert sha==entry['sources'][key]
   files[f.relative_to(D.parent).as_posix()]=sha
   with f.open(encoding='utf-8-sig')as file:
    for line in file:
     if not line.strip():continue
     v=json.loads(line);assert v['game_uid']==uid;yield v
  for u in seatdata:
   seat=u['seat'];owner=u['faction'];foe=u['opponent']
   opp,=[z['seat']for z in seatdata if z['seat']!=seat]
   buys=defaultdict(list);placed=defaultdict(list);contacts=defaultdict(list)
   subject=[n for n in names if owner in fits(n)]
   rec=[v for v in results if v['uid']==uid and v['seat']==seat and v['actor']in names]
   for v in rec:
    if v['actor']not in subject or v['producer_matches_roster']!='True'or v['seat_matches_roster']!='True':
     skipped.append(dict(uid=uid,seat=seat,faction=owner,actor=v['actor'],created=v['created'],source='outside normal purchase seat or producer'))
   if not subject:continue
   for v in get('unit-queue-'):
    if v['seat']==seat and v['kind']=='ready':buys[v['type'].lower()].append(v['tick'])
   for v in get('placements'):
    if v['seat']==seat and v['kind']=='placement':placed[v['actor'].lower()].append(v['placed_tick'])
   for v in get('engagements'):
    if v.get('record')!='engagement'or v['seat']!=opp:continue
    for when in ['start','end']:
     m=v.get('truth',{}).get(when)or{};c=(m.get('composition')or{}).get('units')or{}
     for a,z in c.items():
      if a.lower()in subject and z:contacts[a.lower()].append((m['tick'],v['record_id']+'@'+when,z))
   ordered={a:min(buys[a])for a in stages.get(owner,[])if buys[a]}
   for n in subject:
    row=[v for v in rec if v['actor']==n and v['seat_matches_roster']=='True'and v['producer_matches_roster']=='True']
    assert len(row)<=1
    v=row[0] if row else {}
    times=sorted(buys[n]);obs=sorted(contacts[n])
    if v.get('first_ready'):assert int(v['first_ready'])==times[0]
    if obs and v:assert str(obs[0][0])==v.get('first_opposing_contact'),(n,obs[0],v)
    actor_gates=[a.lstrip('~')for a in r[n]['prerequisites'].split('|')if not a.lstrip('~').startswith('!')]
    packages=ordered if n in (Y,S1,Cycle,FL,sch,rpg,Bike)else{}
    first_change=min(packages.values(),default=10**9)
    pre=[t for t in obs if t[0]<first_change];post=[t for t in obs if t[0]>=first_change]
    if not(v or obs or times):
     gates.append(dict(uid=uid,owner=owner,actor=n,gate='|'.join(actor_gates),placements='|'.join(a+'@'+str(min(placed[a]))for a in actor_gates if placed[a]),status='No same-seat appearance or ready signal. No conclusion about strength.'))
     continue
    item.append(dict(actor=n,uid=uid,seat=seat,owner=owner,opponent=foe,match_ticks=u['ticks'],result=u['outcome'],insurance_pct=u['insurance_pct'],gate='|'.join(actor_gates),placements='|'.join(a+'@'+str(min(placed[a]))for a in actor_gates if placed[a]),first_ready=times[0]if times else'',ready_count=len(times),created=v.get('created',''),lost=v.get('lost',''),opposing_events=v.get('opposing_engagements',''),opposing_snapshots=len(obs),first_opposing=obs[0][0]if obs else'',upgrade_ready='|'.join(a+'@'+str(k)for a,k in packages.items()),before_ready_boundary=len(pre),at_or_after_boundary=len(post),first_observed_post=post[0][0]if post else'',combat_credit=v.get('combat_kill_credit',''),kill_credit=v.get('kill_credit',''),credit_by_target=v.get('opponents_credited',''),loss_by_attacker=v.get('credited_attackers',''),status='Timing boundary only. A ready event is not proof of an active individual effect. Contacts are enemy start/end snapshots.'))
    for t,k,c in obs:mins.append(dict(uid=uid,seat=seat,actor=n,record=k,tick=t,count=c,known_upgrade_ready_before_snapshot=bool(packages and t>=first_change)))
    for action,label in [(v.get('opponents_credited','{}'),'target'),(v.get('credited_attackers','{}'),'attacker')]:
     for who,credit in json.loads(action).items():
      check.append(dict(actor=n,uid=uid,seat=seat,faction=owner,opponent=foe,relation=label,other=who,other_class=r.get(who,{}).get('class','other'),credit=credit,relative_to_purchase=round(int(credit)/price(n),3)if label=='attacker'else'',interpretation='Kill credit only. No per-object timing, inflicted damage or guaranteed individual kill.'))
 for file,rows in [('field.csv',item),('contacts.csv',mins),('field-credits.csv',check),('gates-without-usage.csv',gates),('outside-seat.csv',skipped)]:
  if rows:strict(out/file,encode(rows))
 strict(out/'field.json',jsonb(dict(sources=files,index=lp.hashfile(field_dir/'match-index.json'),diagnostic='Original field1000. Timing boundaries apply only to listed weapons. Untracked promotions, rank, support, starting units, captures, insurance and timing remain separate from individual controller tests.')))
 for v in item:
  if v['actor']in [Y,PB,dis,shock,S1]:print(v['actor'],v['uid'][:5],v['placements'],v['first_ready'],v['first_opposing'],v['upgrade_ready'],v['before_ready_boundary'],v['at_or_after_boundary'])
def common():
 # Side-by-side comparisons with physical traits, preserving different starting budgets and actual starts.
 pairs=[];lines=[]
 for tag in tags3+['default-01-orders','calibration-02-base','w2-p-04']:
  for v in read_bundle(tag):
   if v['actor_id']not in set(names+[U,K,J,LC]):continue
   n=v['actor_id'];w=r[n]
   pairs.append(dict(actor=n,opponent=v['opponent'],orders='both native AI stances'if tag.endswith('-orders')else'controlled Defend',cost=w['cost'],hp=w['hp'],armor=w['armor'],speed=w['speed'],count=v['count'],enemy_count=v['enemy_count'],spend=v['spend'],enemy_spend=v['enemy_spend'],wins=v['wins'],losses=v['losses'],timeouts=v['timeouts'],own_min_pct=v['own_min_win_pct'],own_median_pct=v['own_median_win_pct'],enemy_min_pct=v['enemy_min_win_pct'],ticks=v['ticks'],first_in=v['first_in'],first_out=v['first_out'],group_id=tag,source_sha256=v['raw_sha256']))
 for n in names+[K,J,U,LC]:
  for key,v in A[n].items():
   if not key.startswith('Armament')or 'Weapon'not in v:continue
   wep=v['Weapon'];w=W[wep];damage='|'.join(q+'='+str(y['Damage'])+'@'+y.get('PercentageScale','unset')for q,y in w.items()if q.startswith('Warhead')and isinstance(y,dict)and 'Damage'in y and q!='Warhead@Concrete')
   lines.append(dict(actor=n,owner=r[n]['regular_factions'],gate=r[n]['prerequisites'],producer=r[n]['producers'],cost=price(n),at_3000=3000//price(n),hp=A[n]['Health']['HP'],armor=r[n]['armor'],speed=r[n]['speed'],sight=field(A[n],'RevealsShroud','Range'),arm=key,mode=v.get('Name','primary'),requires=v.get('RequiresCondition',''),weapon=wep,range=w.get('Range',''),targets=w.get('ValidTargets',''),burst=w.get('Burst','1'),burst_delay=w.get('BurstDelays',''),reload=w.get('ReloadDelay',''),damage_and_scale=damage,source=w.get('__source',''),warning='Listed armaments include conditional, garrison and alternate shots. Do not sum them or assume range across branches.'))
 strict(out/'objective.csv',encode(pairs));strict(out/'arms.csv',encode(lines))
 assert {k for k in W['PitbullRockets'].keys()|W['as42rockets'].keys()if W['PitbullRockets'].get(k)!=W['as42rockets'].get(k)}=={'Burst','BurstDelays','ReloadDelay','Report','__source'}
if __name__=='__main__':
 out.mkdir(exist_ok=True)
 rawfield();common()
