"""A finite composition challenge grounded in queued units and recorded opposing contact. No runner."""
from price_second import *
from stance_audit import attrs
from ledger import encode
from collections import Counter,defaultdict
from full_reach import all_traits
import itertools
mp=D/'combined-01';ctx=D.parent/'foreman/natural03'
side_info=readcsv(ctx/'sides.csv');meta=jload(ctx/'match-index.json')
assert all(lp.hashfile(ctx/f)==s for f,s in meta['files'].items())
camps={'armymen':(B,3,'army_grunt',8,'army_barracks'),'asianalliance':(U,5,'asianalliance_militia',6,'asianalliance_barracks'),'tkm':(K,7,'tkm_rifleman',6,'tkm_barracks'),'ts_nod':(S1,5,'ts_nod_lightinfantry',5,'ts_nod_handof'),'cabal':(C,2,'cabal_devout',1,'cabal_cyborgfactory')}
# Special late gate, using the promoted support that may actually coexist with Ascended.
def bundle_map():
 for fac,(n,c,s,d,b)in camps.items():yield fac,fac,{n:c,s:d}
 for suffix,tank_count,rifle_count,shield_count,td_count in [('ordinary',2,2,10,8),('late',3,3,11,5)]:
  yield suffix+'-armor','ts_gdi',{T:tank_count,L:rifle_count}
  yield suffix+'-screen','ts_gdi',{T:tank_count-1,L:shield_count}
  yield suffix+'-td','td_gdi',{GT:tank_count-1,GL:td_count}
sources={'ts_gdi':{T:'ts_gdi_warfactory',L:'ts_gdi_barracks'},'td_gdi':{GT:'td_gdi_weaponsfactory',GL:'td_gdi_barracks'}}
def cost(group):return sum(price(n)*c for n,c in group.items())
def phrase(group):return '|'.join(f'{n}*{c}'for n,c in group.items())
def timer(n):
 a=A[n]['Buildable']
 assert 'BuildDuration'not in a
 return price(n)*int(a.get('BuildDurationModifier','60'))/100
def stock():
 rows=[]
 all_units={n for _,_,group in bundle_map()for n in group}
 a={c[4]for c in camps.values()}|{j for g in sources.values()for j in g.values()}
 actual={k:v for k,v in all_traits()if k in a}
 assert set(actual)==a
 for tag,f,group in bundle_map():
  assert sum(group.values())<=16
  for n,count in group.items():
   x=A[n]['Buildable'];prod=sources[f][n]if f in sources else camps[f][-1]
   assert f in fits(n)and prod in producers(n,f)and count<=limit(n)
   assert attrs(n)['ai']=='AttackAnything'
   tp=next(s for s in spl(x['Queue'])if not s.startswith('RA'))
   assert any(k.startswith('ProductionQueue')and q.get('Type')==tp and q.get('BuildDurationModifier','100')=='100'for k,q in actual[prod].items())
   rows.append(dict(package=tag,owner=f,actor=n,count=count,price=price(n),spend=price(n)*count,queue=tp,producer=prod,producer_gate=field(A[prod],'Buildable','Prerequisites'),gate=x.get('Prerequisites',''),build_time_modifier=x.get('BuildDurationModifier',60),ticks_before_other_modifiers=timer(n)*count,unit_hp=field(A[n],'Health','HP'),ai='AttackAnything',human=attrs(n)['human'],source=A[n]['__source']))
 return rows
def signals():
 rows=[];verified={}
 for s in side_info:
  f=s['faction'];seat=s['seat'];uid=s['uid']
  if f not in set(camps)|set(sources):continue
  proof=next(z for z in meta['proof']if z['uid']==uid)
  g=(D.parent/proof['source_path']).resolve()
  assert g.is_relative_to(D.parent.resolve())
  def get(k):
   p,=g.rglob('cameo-ai-'+k+'*.jsonl')
   sha=lp.hashfile(p);assert sha==proof['sources'][k]
   verified[p.relative_to(D.parent).as_posix()]=sha
   with p.open(encoding='utf-8-sig')as fh:
    for line in fh:
     if not line.strip():continue
     v=json.loads(line);assert v['game_uid']==uid;yield v
  ready=defaultdict(list);placed=defaultdict(list)
  for x in get('unit-queue-'):
   if x['seat']==seat and x['kind']=='ready':ready[x['type'].lower()].append(x['tick'])
  for x in get('placements'):
   if x['seat']==seat and x['kind']=='placement':placed[x['actor'].lower()].append(x['placed_tick'])
  for items in list(ready.values())+list(placed.values()):items.sort()
  outcomes=[]
  for x in get('engagements'):
   if x.get('record')!='engagement' or x['seat']==seat:continue
   assert x['seat']==next(z['seat']for z in side_info if z['uid']==uid and z['seat']!=seat)
   for moment in ['start','end']:
    v=x.get('truth',{}).get(moment)or{}
    c=(v.get('composition')or{}).get('units')or{}
    if c:outcomes.append((v['tick'],x['record_id']+'@'+moment,{n.lower():v for n,v in c.items()}))
  for tag,fac,group in bundle_map():
   if f!=fac:continue
   actors=list(group);pr=sorted({sources[f][n]if f in sources else camps[f][-1]for n in actors})
   nth=[ready[n][cnt-1]if len(ready[n])>=cnt else None for n,cnt in group.items()]
   t=max(nth)if None not in nth else ''
   both=sorted((tick,k,c)for tick,k,c in outcomes if all(c.get(a,0)>0 for a in actors))
   full=sorted((tick,k,c)for tick,k,c in both if all(c.get(a,0)>=group[a]for a in actors))
   enemy=sorted((tick,k,c)for tick,k,c in outcomes if c.get(actors[0],0)>0)
   gate=''
   if f=='cabal':
    for a in ['cabal_promotion_devout','cabal_promotion_ascended']:
     assert ready[a]
    assert ready['cabal_promotion_devout'][0]<ready['cabal_promotion_ascended'][0]<ready[C][0]
    gate='Devout@'+str(ready['cabal_promotion_devout'][0])+'|Ascended@'+str(ready['cabal_promotion_ascended'][0])
   rows.append(dict(package=tag,uid=uid,map=s['map'],seat=seat,faction=f,enemy=s['opponent'],outcome=s['outcome'],insurance_pct=s['insurance_pct'],ticks=s['ticks'],gate_ready=gate,producer_placed='|'.join(j+'@'+str(placed[j][:1])for j in pr),units=phrase(group),first_ready='|'.join(n+'@'+str(ready[n][:1])for n in actors),nth_ready='|'.join(n+'@'+str(when) for n,when in zip(actors,nth)),all_required_ready_by=t,remaining_after_ready=int(s['ticks'])-t if t else '',first_observed=enemy[0][0]if enemy else'',first_seen_together=both[0][0]if both else'',joint_record=both[0][1]if both else'',joint_mix=phrase({k:both[0][2][k]for k in actors})if both else'',first_seen_full=full[0][0]if full else'',full_record=full[0][1]if full else''))
 return rows,verified
def cases():
 groups={k:g for k,_,g in bundle_map()}
 rows=[]
 for f in camps:
  tag='late'if f=='cabal'else'ordinary'
  a=groups[f]
  for name in ['armor','screen','td']:
   b=groups[tag+'-'+name];p=cost(a);q=cost(b)
   assert abs(p-q)*20<=min(p,q)
   orig=next(iter(a))
   assert all(arms(n)and attrs(n)['ai']=='AttackAnything'for n in [*a,*b])
   assert harms(orig,next(iter(b))) and harms(list(b)[1],orig)
   rows.append(dict(package=f,profile=tag+'-'+name,owner=f,opponent='td_gdi'if name=='td'else'ts_gdi',subject=phrase(a),opposition=phrase(b),subject_total=p,opponent_total=q,gap_pct=round(abs(p-q)*100/min(p,q),3),screen_spend_pct=round(price(list(b)[1])*list(b.values())[1]*100/q,2),status='availability_hold'if f=='armymen'else 'late_gate'if f=='cabal'else'ordinary',role_test='Can the rocket line stop armor before it crosses its screen?'if name!='screen'else'Can the rifle-heavy counter break the same line?',start='symmetric and adverse, swap ends',cap_ticks=1750))
 return rows
def output():
 a=stock();b,proof=signals();c=cases()
 mp.mkdir(exist_ok=True)
 for name,row in [('purchases.csv',a),('readiness.csv',b),('challenges.csv',c)]:strict(mp/name,encode(row))
 strict(mp/'receipt.json',jsonb(dict(sources=proof,natural03=lp.hashfile(ctx/'match-index.json'),baseline=acq['hash'],files={f:lp.hashfile(mp/f)for f in ['purchases.csv','readiness.csv','challenges.csv']},field_status='Unlaunched composition proposals, actual observed ticks and gates reported separately. Nominal train ticks = price × duration modifier × queue modifier on an empty, powered, 100% speed local queue before buffs or bot modifiers. No assertion that a team fielded or retained all actors based on ready events.',scope='Production and trace evidence for five technically retained stock purchases. No individual buy matching, gameplay or owner sign-off.')))
 print('verified',len(proof),len(a),len(b),len(c))
 for v in b:print(v['package'],v['enemy'],v['all_required_ready_by'],v['first_seen_together'],v['first_seen_full'])
if __name__=='__main__':output()
