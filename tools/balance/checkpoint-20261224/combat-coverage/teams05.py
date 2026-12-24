"""Mixed Scrin challenge. Data for the assigned driver. All compositions have actual ordinary field precedents."""
import mixed_challenge as mc
from teams01 import layout
from risk1042 import *
from collections import Counter
origin=D.parent/'foreman/field1223';dest=D/'combined-05';human=D/'combined-05-human'
w='scrin_gun_walker';d='scrin_disintegrator';disc='ts_gdi_discthrower';li='ts_gdi_lightinfantry';tit='ts_gdi_titan';wol='ts_gdi_wolverine'
bz='scrin_buzzers';sk='scrin_seeker';dv='scrin_devourer_tank'
ln='ts_nod_lightinfantry';rn='ts_nod_rocketinfantry'
teams={'buzz-tank':('scrin',{dv:1,bz:5}),'dis-tank':('scrin',{dv:1,d:4}),'tank-only':('scrin',{dv:1}),'tank-line':('ts_gdi',{tit:1,wol:1,li:3}),'disc-line':('ts_gdi',{wol:1,disc:3,li:4}),'launcher':('ts_nod',{rn:5,ln:3}),'small-launcher':('ts_nod',{rn:3,ln:3}),'rockets':('ts_nod',{rn:4}),'small-line':('ts_gdi',{tit:1,disc:1})}
sets=[(a,b)for b in ['launcher','tank-line','disc-line']for a in ['buzz-tank','dis-tank']]+[('tank-only',k)for k in ['small-launcher','rockets','small-line']]
objectives={'launcher':'Same dry tank and opposing five launchers with three riflemen. Exchange the 600-credit screen only. Require concrete damage and losses by class.','tank-line':'Repeat the 1860 Titan escort line. Hold all target positions and tank placement constant between screen types.','disc-line':'Repeat the 1930 Wolverine, Disc Thrower and rifle line. Judge screen and tank HP separately.','small-launcher':'Solo Devourer at 1250 vs 1260 launcher and rifle mix. Distinct enemy count.','rockets':'Solo dry Devourer vs four rockets at 1200. Check approach and genuine anti-armor weakness.','small-line':'Solo against 1250 Titan and Disc. Separate context only.'}
def collection():
 mc.sources={'scrin':{bz:'scrin_portal',dv:'scrin_warp_gate',d:'scrin_portal'},'ts_nod':{ln:'ts_nod_handof',rn:'ts_nod_handof'},'ts_gdi':{wol:'ts_gdi_warfactory',tit:'ts_gdi_warfactory',disc:'ts_gdi_barracks',li:'ts_gdi_barracks'}}
 mc.camps={};mc.bundle_map=lambda:((k,v[0],v[1])for k,v in teams.items())
 mc.ctx=origin;mc.side_info=[v for v in readcsv(origin/'sides.csv')if v['uid'].startswith(('08361','35a13','93bbb','fccce','f34ac','9a2b3'))];mc.meta=jload(origin/'match-index.json')
 assert len(mc.side_info)==12 and all(lp.hashfile(origin/f)==s for f,s in mc.meta['files'].items())
 purchase=mc.stock();ready,files=mc.signals()
 events=readcsv(origin/'events.csv');maps=readcsv(origin/'actors.csv')
 for x in ready:
  own={v['actor']:v for v in events if v['uid']==x['uid']and v['seat']==x['seat']};ids=teams[x['package']][1]
  x['starters']=mc.phrase({n:int(next((v['map_start_count']for v in maps if v['actor']==n and v['uid']==x['uid']and v['seat']==x['seat']),'0'))for n in ids})
  x['queued']=mc.phrase({n:own.get(n,{}).get('first_queued','')for n in ids})
  x['negative_gates']='|'.join(pre.lstrip('~!')+'@'+own[pre.lstrip('~!')]['first_ready']for n in ids for pre in spl(field(A[n],'Buildable','Prerequisites'))if '!'in pre and own.get(pre.lstrip('~!'),{}).get('first_ready'))
  x['co_observation']='Subset in a snapshot. Not attribution to production, formation, engagement range or current upgrades.'
  x['queue_order_consistent']=bool(x['all_required_ready_by']and all(own.get(n,{}).get('first_queued')and own[n].get('first_ready') and int(own[n]['first_queued'])<=int(own[n]['first_ready'])for n in ids)and all(int(t.split('@')[-1])>int(x['all_required_ready_by'])for t in x['negative_gates'].split('|')if t))
 for k in teams:
  rows=[x for x in ready if x['package']==k]
  print(k,[(v['uid'][:5],v['first_seen_full'],v['all_required_ready_by'],v['queue_order_consistent'])for v in rows])
 return purchase,ready,files

def write():
 purchases,ready,files=collection()
 assert all(any(v['package']==name and v['queue_order_consistent'] and v['first_seen_full'] and int(v['first_seen_full'])>=int(v['all_required_ready_by'])for v in ready)for name in teams)
 cases=[];positions=[];windows=[];challenges=[];orders=[]
 for pa,pb in sets:
  fa,a=teams[pa];fb,b=teams[pb]
  ca,cb=mc.cost(a),mc.cost(b);assert abs(ca-cb)*20<=min(ca,cb)and fa!=fb
  for us,them in [(a,b),(b,a)]:
   for n in us:assert any(lock(n,k)for k in them) and attrs(n)['human']==('AttackAnything'if n==bz else'Defend')
  role=objectives[pb]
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
     if i<=24:orders.append(dict(round=i,profile=pb,side=side.upper(),index=j,actor_id=t['id'],owner=c['owner_'+side],hp=t['hp'],cost=t['cost'],native_ai=attrs(t['id'])['ai'],staged='HoldFire',ai_control='AttackAnything',human_order=attrs(t['id'])['human'],attack_move_x=foe[0]['x'],attack_move_y=48,source=r[t['id']]['source']))
   assert (c['spend_a'],c['spend_b'])==(ca,cb);cases.append(c)
   windows.append(dict(round=i,package=pa,profile=pb,mode='direct'if gap==4 else'adverse',orientation=ori,expected_owners=fa+'|'+fb,count_a=len(u),hp_a=c['hp_a'],count_b=len(v),hp_b=c['hp_b'],spend_a=ca,spend_b=cb,cap=1750,objective=role,gate='Full pre-order HP, clean world, true owners and per-unit native stance. Every surviving index and HP. Timeout unresolved.',review='Compare survivor and initial-cost-weighted HP by actor ID and team. Compare screen losses and residual tank HP. Do not allocate kills to a particular attacker.'))
 assert len(cases)==36 and len(windows)==36
 for c,d in zip(cases[::2],cases[1::2]):
  for k in ('a','b'):
   for a,b in zip(c[k],d[k],strict=True):assert a['id']==b['id']and a['x']+b['x']==96 and a['y']==b['y']and a['facing']!=b['facing']
 for i in [0,8,16]:
  for a,b in zip(cases[i:i+4],cases[i+4:i+8],strict=True):
   assert a['b']==b['b'] and a['a'][-1]==b['a'][-1] and a['spend_a']==b['spend_a']==1850
   assert sum(x['cost']for x in a['a'][:-1])==sum(x['cost']for x in b['a'][:-1])==600
   assert a['a'][-1]['id']==dv
 dest.mkdir(exist_ok=True);human.mkdir(exist_ok=True)
 strict(dest/'teams.json',jsonb(dict(version=1,cases=cases)))
 for k,v in [('readiness',ready),('purchases',purchases),('challenges',challenges),('acceptance',windows),('formation',positions)]:strict(dest/(k+'.csv'),encode(v))
 strict(dest/'field.json',jsonb(dict(raw=files,field=lp.hashfile(origin/'match-index.json'),scope='Actual minimum joint counts and nth queue readiness evaluated separately. A captured producer is not stock acquisition. The observed subset need not fight alone. Record first observed count separately from queue timing and readiness. No paid debit or unit identity claim. No claim they directly fought. Counts include starters. No current condition, rank or shot attribution.')))
 strict(dest/'adapter.json',jsonb(dict(files={f:lp.hashfile(dest/f)for f in ['teams.json','formation.csv','acceptance.csv','purchases.csv','challenges.csv','readiness.csv']},source=lp.hashfile(Path(__file__)),history=lp.hashfile(dest/'field.json'),cases=len(cases),actors=len(positions),scope='First 24 hold the tank and opposition fixed while replacing five Buzzers with four Disintegrators. Exclude Tiberium on every tile. Exact compositions and scripted approaches only.')))
 assert all(v['native_ai']=='AttackAnything'and v['human_order']==('AttackAnything'if v['actor_id']==bz else'Defend')for v in orders)
 strict(human/'teams.json',jsonb(dict(version=1,cases=cases[:24])))
 strict(human/'orders.csv',encode(orders));strict(human/'acceptance.csv',encode(windows[:24]))
 strict(human/'plan.json',jsonb(dict(control='Repeat first 24 with identical full AI map roster, seed, placement and clock. Check all native getters before applying AttackAnything on Buzzers and Defend on others.',control_source=lp.hashfile(dest/'teams.json'),data={k:lp.hashfile(human/k)for k in ['teams.json','orders.csv','acceptance.csv']},units=len(orders),cases=24,treatment='Same attack-move and cap as AI. Human-default stance only, no manual micro. Compare pressure on the same mixed formations. Flag earliest actual drift, do not assign later stochastic outcomes to a single cause.',risk='Reject owner, stance, health, order, cap, survivor or cleanup mismatches. A timeout blocks a terminal claim. No solo price credit.')))
 print(len(cases),len(positions),lp.hashfile(dest/'teams.json'),len(orders),lp.hashfile(human/'teams.json'))
if __name__=='__main__':write()
