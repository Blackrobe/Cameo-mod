"""Mixed scout probes anchored to actual co-observations. Data only for the existing driver."""
import mixed_challenge as mc
from teams01 import layout
from risk1042 import *
from collections import Counter
dest=D/'combined-02';human=D/'combined-02-human'
TK='tkm_rifleman';INF='ts_gdi_lightinfantry';NOD='ts_nod_lightinfantry';RI='ts_nod_rocketinfantry';AC='ts_nod_attackcycle';LY='asianalliance_lynxtank';MIL='asianalliance_militia'
teams={
 'as42':('tkm',{Y:2,TK:2}),'pitbull':('ts_gdi',{PB:2,INF:2}),
 'lynx':('asianalliance',{LY:1,MIL:2}),'launcher-screen':('asianalliance',{U:2,MIL:4}),
 'cycle-screen':('ts_nod',{AC:1,NOD:4}),
 'rocketeer':('tkm',{K:4,TK:2}),'ts-launcher':('ts_nod',{RI:3,NOD:1})}
sets=[(n,p)for p in ('lynx','launcher-screen')for n in ('as42','pitbull')]+[('as42','pitbull'),('as42','cycle-screen'),('pitbull','cycle-screen'),('rocketeer','lynx'),('ts-launcher','lynx')]
objectives={'lynx':'Can the rocket line stop a Heavy tank with a two-person screen?', 'launcher-screen':'Can the rifle and rocket screen punish scouts even with a two-person escort?', 'pitbull':'What remains of each identical-cost scout and rifle package?', 'cycle-screen':'Can a less expensive rifle screen and one Attack Cycle stop the scouts?'}
def collection():
 mc.sources={'tkm':{Y:'tkm_warfactory',K:'tkm_barracks',TK:'tkm_barracks'},'ts_gdi':{PB:'ts_gdi_warfactory',INF:'ts_gdi_barracks'},'asianalliance':{LY:'asianalliance_warfactory',MIL:'asianalliance_barracks',U:'asianalliance_barracks'},'ts_nod':{AC:'ts_nod_warfactory',NOD:'ts_nod_handof',RI:'ts_nod_handof'}}
 mc.camps={};mc.bundle_map=lambda:((k,v[0],v[1])for k,v in teams.items())
 mc.ctx=origin;mc.side_info=readcsv(origin/'sides.csv');mc.meta=jload(origin/'match-index.json')
 assert all(lp.hashfile(origin/f)==s for f,s in mc.meta['files'].items())
 purchase=mc.stock();ready,files=mc.signals()
 # Same two rifles may be starters. Distinguish joint sightings from complete paid packages.
 events=readcsv(origin/'events.csv');maps=readcsv(origin/'actors.csv')
 for x in ready:
  own={v['actor']:v for v in events if v['uid']==x['uid']and v['seat']==x['seat']};ids=teams[x['package']][1]
  x['starters']=mc.phrase({n:int(next((v['map_start_count']for v in maps if v['actor']==n and v['uid']==x['uid']and v['seat']==x['seat']),'0'))for n in ids})
  x['queued']=mc.phrase({n:own.get(n,{}).get('first_queued','')for n in ids})
  x['negative_gates']='|'.join(pre.lstrip('~!')+'@'+own[pre.lstrip('~!')]['first_ready']for n in ids for pre in spl(field(A[n],'Buildable','Prerequisites'))if '!'in pre and own.get(pre.lstrip('~!'),{}).get('first_ready'))
  x['co_observation']='subset only, not attribution to purchases or stock'
  x['paid_all_by_tick']=bool(x['all_required_ready_by']and all(own.get(n,{}).get('first_queued')for n in ids)and all(int(t.split('@')[-1])>int(x['all_required_ready_by'])for t in x['negative_gates'].split('|')if t))
 for k in teams:
  rows=[x for x in ready if x['package']==k]
  print(k,len(rows),sum(bool(u['first_seen_full'])for u in rows),sum(u['paid_all_by_tick']for u in rows))
  assert any(u['first_seen_full'] for u in rows) and any(u['paid_all_by_tick'] for u in rows)
 assert {(v['package'],v['first_seen_full'])for v in ready if v['uid'].startswith('bc036')and v['package']in ('as42','pitbull')}=={('as42',4584),('pitbull',4655)}
 return purchase,ready,files
def write():
 purchases,ready,files=collection()
 cases=[];positions=[];windows=[];challenges=[];orders=[]
 for pa,pb in sets:
  fa,a=teams[pa];fb,b=teams[pb]
  ca,cb=mc.cost(a),mc.cost(b);assert abs(ca-cb)*20<=min(ca,cb)and fa!=fb
  for us,them in [(a,b),(b,a)]:
   for n in us:assert any(lock(n,k)for k in them) and attrs(n)['human']=='Defend'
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
     if i<=16:orders.append(dict(round=i,profile=pb,side=side.upper(),index=j,actor_id=t['id'],owner=c['owner_'+side],hp=t['hp'],cost=t['cost'],native_ai=attrs(t['id'])['ai'],staged='HoldFire',ai_control='AttackAnything',human_order=attrs(t['id'])['human'],attack_move_x=foe[0]['x'],attack_move_y=48,source=r[t['id']]['source']))
   assert (c['spend_a'],c['spend_b'])==(ca,cb);cases.append(c)
   windows.append(dict(round=i,package=pa,profile=pb,mode='direct'if gap==4 else'adverse',orientation=ori,expected_owners=fa+'|'+fb,count_a=len(u),hp_a=c['hp_a'],count_b=len(v),hp_b=c['hp_b'],spend_a=ca,spend_b=cb,cap=1750,objective=role,gate='Full pre-order HP, clean world, true owners and per-unit native stance. Every surviving index and HP. Timeout unresolved.',review='Compare survivor and initial-cost-weighted HP by actor ID and team. Preserve the two rifle escorts. Fatal scout losses before armor contact, rifle line doing all kills or losing counterplay require review.'))
 assert len(cases)==36 and len(windows)==36
 for c,d in zip(cases[::2],cases[1::2]):
  for k in ('a','b'):
   for a,b in zip(c[k],d[k],strict=True):assert a['id']==b['id']and a['x']+b['x']==96 and a['y']==b['y']and a['facing']!=b['facing']
 dest.mkdir(exist_ok=True);human.mkdir(exist_ok=True)
 strict(dest/'teams.json',jsonb(dict(version=1,cases=cases)))
 for k,v in [('readiness',ready),('purchases',purchases),('challenges',challenges),('acceptance',windows),('formation',positions)]:strict(dest/(k+'.csv'),encode(v))
 strict(dest/'field.json',jsonb(dict(raw=files,field=lp.hashfile(origin/'match-index.json'),scope='Actual minimum joint counts and nth queue readiness evaluated separately. A captured producer is not stock acquisition. The observed subset need not fight alone. TKM rifles may have been produced before NATO if present alongside AS42 later. No current condition, rank or shot attribution.')))
 strict(dest/'adapter.json',jsonb(dict(files={f:lp.hashfile(dest/f)for f in ['teams.json','formation.csv','acceptance.csv','purchases.csv','challenges.csv','readiness.csv']},source=lp.hashfile(Path(__file__)),history=lp.hashfile(dest/'field.json'),cases=len(cases),actors=len(positions),scope='Same stock identity and placement scheme as combined-01. Exact controls are the first 16 cases. Cross-faction changes in both escort and scout prevent actor-only attribution. TS launcher has a smaller screen and cannot be priced by this test alone.')))
 assert all(v['native_ai']=='AttackAnything'and v['human_order']=='Defend'for v in orders)
 strict(human/'teams.json',jsonb(dict(version=1,cases=cases[:16])))
 strict(human/'orders.csv',encode(orders));strict(human/'acceptance.csv',encode(windows[:16]))
 strict(human/'plan.json',jsonb(dict(control='Repeat first 16 with identical full AI map roster, seed, placement and clock. Check all native getters before applying Defend to both.',control_source=lp.hashfile(dest/'teams.json'),data={k:lp.hashfile(human/k)for k in ['teams.json','orders.csv','acceptance.csv']},units=len(orders),cases=16,treatment='Same attack-move and cap as AI. Human-default stance only, no manual micro. Compare opposite pressure on the same 2+2 formations. Flag earliest actual drift, do not assign later stochastic outcomes to a single cause.',risk='Reject owner, stance, health, order, cap, survivor or cleanup mismatches. A timeout blocks a terminal claim. No solo price credit.')))
 print(len(cases),len(positions),lp.hashfile(dest/'teams.json'),len(orders),lp.hashfile(human/'teams.json'))
if __name__=='__main__':write()
