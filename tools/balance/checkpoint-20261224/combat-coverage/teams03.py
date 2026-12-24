"""Mixed Scrin challenge. Data for the assigned driver. All compositions have actual ordinary field precedents."""
import mixed_challenge as mc
from teams01 import layout
from risk1042 import *
from collections import Counter
origin=D.parent/'foreman/field1140';dest=D/'combined-03';human=D/'combined-03-human'
w='scrin_gun_walker';d='scrin_disintegrator';disc='ts_gdi_discthrower';li='ts_gdi_lightinfantry';tit='ts_gdi_titan';wol='ts_gdi_wolverine'
teams={'one-walker':('scrin',{w:1,d:7}),'two-walkers':('scrin',{w:2,d:3}),'disintegrators':('scrin',{d:10}),'walkers':('scrin',{w:3}),'lead-walker':('scrin',{d:7,w:1}),'armor-escort':('ts_gdi',{tit:1,wol:1}),'disc-screen':('ts_gdi',{disc:2,li:8}),'disc-seven':('ts_gdi',{disc:2,li:7})}
sets=[('one-walker','armor-escort'),('two-walkers','armor-escort'),('one-walker','disc-screen'),('two-walkers','disc-seven'),('disintegrators','armor-escort'),('walkers','armor-escort'),('disintegrators','disc-screen'),('walkers','disc-screen'),('lead-walker','armor-escort')]
objectives={'armor-escort':'Does a Titan with one Wolverine stop close demolition? Compare the two mixed lines to mono-unit controls.','disc-screen':'Do eight light infantry and two Disc Throwers punish exposed demolition, and can an escort change the result?','disc-seven':'Two escorts vs seven infantry plus two Disc Throwers. The eighth rifle is omitted to keep price within five percent. Do not pool the difference as a causal control.'}
def collection():
 mc.sources={'scrin':{d:'scrin_portal',w:'scrin_warp_gate'},'ts_gdi':{wol:'ts_gdi_warfactory',tit:'ts_gdi_warfactory',disc:'ts_gdi_barracks',li:'ts_gdi_barracks'}}
 mc.camps={};mc.bundle_map=lambda:((k,v[0],v[1])for k,v in teams.items())
 mc.ctx=origin;mc.side_info=[v for v in readcsv(origin/'sides.csv')if v['uid'].startswith(('08361','35a13'))];mc.meta=jload(origin/'match-index.json')
 assert len(mc.side_info)==4 and all(lp.hashfile(origin/f)==s for f,s in mc.meta['files'].items())
 purchase=mc.stock();ready,files=mc.signals()
 events=readcsv(origin/'events.csv');maps=readcsv(origin/'actors.csv')
 for x in ready:
  own={v['actor']:v for v in events if v['uid']==x['uid']and v['seat']==x['seat']};ids=teams[x['package']][1]
  x['starters']=mc.phrase({n:int(next((v['map_start_count']for v in maps if v['actor']==n and v['uid']==x['uid']and v['seat']==x['seat']),'0'))for n in ids})
  x['queued']=mc.phrase({n:own.get(n,{}).get('first_queued','')for n in ids})
  x['negative_gates']='|'.join(pre.lstrip('~!')+'@'+own[pre.lstrip('~!')]['first_ready']for n in ids for pre in spl(field(A[n],'Buildable','Prerequisites'))if '!'in pre and own.get(pre.lstrip('~!'),{}).get('first_ready'))
  x['co_observation']='Subset in a snapshot. Not attribution to production, formation, engagement range or current upgrades.'
  x['paid_all_by_tick']=bool(x['all_required_ready_by']and all(own.get(n,{}).get('first_queued')and own[n].get('first_ready') and int(own[n]['first_queued'])<=int(own[n]['first_ready'])for n in ids)and all(int(t.split('@')[-1])>int(x['all_required_ready_by'])for t in x['negative_gates'].split('|')if t))
 for k in teams:
  rows=[x for x in ready if x['package']==k]
  print(k,[(v['uid'][:5],v['first_seen_full'],v['all_required_ready_by'],v['paid_all_by_tick'])for v in rows])
 return purchase,ready,files

def write():
 purchases,ready,files=collection()
 assert all(any(v['package']==name and v['paid_all_by_tick'] and v['first_seen_full'] and int(v['first_seen_full'])>=int(v['all_required_ready_by'])for v in ready)for name in teams)
 assert all(any(v['package']==n and v['uid'].startswith('08361') and v['first_seen_full']==6290 for v in ready)for n in ['one-walker','armor-escort'])
 cases=[];positions=[];windows=[];challenges=[];orders=[]
 for pa,pb in sets:
  fa,a=teams[pa];fb,b=teams[pb]
  ca,cb=mc.cost(a),mc.cost(b);assert abs(ca-cb)*20<=min(ca,cb)and fa!=fb
  for us,them in [(a,b),(b,a)]:
   for n in us:assert any(lock(n,k)for k in them) and attrs(n)['human']=='Defend'
  role=objectives[pb] if pa!='lead-walker' else 'Same composition as cases 1-4, walker ahead. Compare orientation and gap explicitly. Later random stream may have drifted.'
  challenges.append(dict(package=pa,profile=pb,owner=fa,opponent=fb,subject=mc.phrase(a),opposition=mc.phrase(b),subject_total=ca,opponent_total=cb,gap_pct=round(abs(ca-cb)*100/min(ca,cb),3),screen_spend_pct=round(sum(c*price(n)for n,c in list(b.items())[1:])*100/cb,2),status='ordinary',role_test=role,start='4 cells facing or 12 cells facing away, each direction',cap_ticks=1750))
  for gap,ori in [(4,1),(4,-1),(12,1),(12,-1)]:
   i=len(cases)+1;form=lambda tag,d,s:layout([v for v in purchases if v['package']==tag],d,gap,s)
   u=form(pa,ori,True);v=form(pb,-ori,False)
   assert len({(t['x'],t['y'])for t in u+v})==len(u+v)and max(len(u),len(v))<=16
   assert min(abs(l['x']-rr['x'])for l in u for rr in v)==gap
   c=dict(round=i,package=pa,profile=pb,owner_a=fa,owner_b=fb,gap=gap,orientation=ori,cap_ticks=1750,a=u,b=v)
   for side,team,foe in [('a',u,v),('b',v,u)]:
    c['hp_'+side]=sum(t['hp']for t in team);c['spend_'+side]=sum(t['cost']for t in team)
    for j,t in enumerate(team,1):
     positions.append(dict(round=i,side=side.upper(),index=j,owner=c['owner_'+side],**t))
     if i<=16:orders.append(dict(round=i,profile=pb,side=side.upper(),index=j,actor_id=t['id'],owner=c['owner_'+side],hp=t['hp'],cost=t['cost'],native_ai=attrs(t['id'])['ai'],staged='HoldFire',ai_control='AttackAnything',human_order=attrs(t['id'])['human'],attack_move_x=foe[0]['x'],attack_move_y=48,source=r[t['id']]['source']))
   assert (c['spend_a'],c['spend_b'])==(ca,cb);cases.append(c)
   windows.append(dict(round=i,package=pa,profile=pb,mode='direct'if gap==4 else'adverse',orientation=ori,expected_owners=fa+'|'+fb,count_a=len(u),hp_a=c['hp_a'],count_b=len(v),hp_b=c['hp_b'],spend_a=ca,spend_b=cb,cap=1750,objective=role,gate='Full pre-order HP, clean world, true owners and per-unit native stance. Every surviving index and HP. Timeout unresolved.',review='Compare survivor and initial-cost-weighted HP by actor ID and team. Separate Disintegrator and Walker HP. Check Titan and Wolverine separately. Compare only equal profiles and report any rifle count difference.'))
 assert len(cases)==36 and len(windows)==36
 for c,d in zip(cases[::2],cases[1::2]):
  for k in ('a','b'):
   for a,b in zip(c[k],d[k],strict=True):assert a['id']==b['id']and a['x']+b['x']==96 and a['y']==b['y']and a['facing']!=b['facing']
 dest.mkdir(exist_ok=True);human.mkdir(exist_ok=True)
 strict(dest/'teams.json',jsonb(dict(version=1,cases=cases)))
 for k,v in [('readiness',ready),('purchases',purchases),('challenges',challenges),('acceptance',windows),('formation',positions)]:strict(dest/(k+'.csv'),encode(v))
 strict(dest/'field.json',jsonb(dict(raw=files,field=lp.hashfile(origin/'match-index.json'),scope='Actual minimum joint counts and nth queue readiness evaluated separately. A captured producer is not stock acquisition. The observed subset need not fight alone. Both sides of one-walker versus armor-escort were observed as subsets at tick 6290. Disc line was seen later at tick 27617. No claim they directly fought. Counts include starters. No current condition, rank or shot attribution.')))
 strict(dest/'adapter.json',jsonb(dict(files={f:lp.hashfile(dest/f)for f in ['teams.json','formation.csv','acceptance.csv','purchases.csv','challenges.csv','readiness.csv']},source=lp.hashfile(Path(__file__)),history=lp.hashfile(dest/'field.json'),cases=len(cases),actors=len(positions),scope='First 16 contain mixed parties. Separate mono-unit controls and reversed front placement. Claims are limited to exact compositions and scripted approaches. Only seven rifles in disc-seven to preserve cost matching.')))
 assert all(v['native_ai']=='AttackAnything'and v['human_order']=='Defend'for v in orders)
 strict(human/'teams.json',jsonb(dict(version=1,cases=cases[:16])))
 strict(human/'orders.csv',encode(orders));strict(human/'acceptance.csv',encode(windows[:16]))
 strict(human/'plan.json',jsonb(dict(control='Repeat first 16 with identical full AI map roster, seed, placement and clock. Check all native getters before applying Defend to both.',control_source=lp.hashfile(dest/'teams.json'),data={k:lp.hashfile(human/k)for k in ['teams.json','orders.csv','acceptance.csv']},units=len(orders),cases=16,treatment='Same attack-move and cap as AI. Human-default stance only, no manual micro. Compare pressure on the same mixed formations. Flag earliest actual drift, do not assign later stochastic outcomes to a single cause.',risk='Reject owner, stance, health, order, cap, survivor or cleanup mismatches. A timeout blocks a terminal claim. No solo price credit.')))
 print(len(cases),len(positions),lp.hashfile(dest/'teams.json'),len(orders),lp.hashfile(human/'teams.json'))
if __name__=='__main__':write()
