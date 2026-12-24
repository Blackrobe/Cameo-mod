from teams01 import *
import csv
q=D/'combined-09-human';q.mkdir(exist_ok=True)
gi='ts_gdi_lightinfantry';wolf='ts_gdi_wolverine';ni='ts_nod_lightinfantry';bug='ts_nod_attackbuggy';nr='ts_nod_rocketinfantry';ti='tkm_rifleman';tech='tkm_technical';tr='tkm_rocketeer'
cases=[];orders=[];acc=[];gates={}
def make(f,team,d,g,side):
 rows=[]
 for n,count in team:
  assert attrs(n)['human']=='Defend'
  gates[n]=dict(id=n,owner=f,price=price(n),count_max=max(count,gates.get(n,{}).get('count_max',0)),prerequisites=r[n]['prerequisites'],queue=r[n]['queue'],source=r[n]['source'])
  rows.append(dict(actor=n,count=count,unit_hp=A[n]['Health']['HP'],price=price(n),owner=f,ai=attrs(n)['ai']))
 return layout(rows,d,g,side)
for profile,f,t in [('nodline','ts_nod',[(bug,1),(ni,9)]),('nodrocket','ts_nod',[(nr,2),(bug,1),(ni,4)]),('tkmline','tkm',[(tech,1),(ti,10)]),('tkmrocket','tkm',[(tr,3),(tech,1),(ti,5)])]:
 for g,d in [(4,1),(4,-1),(12,1),(12,-1)]:
  a=make('ts_gdi',[(wolf,2),(gi,4)],d,g,True);b=make(f,t,-d,g,False)
  rid=len(cases)+1
  sa,sb,ha,hb=[sum(x[k]for x in team)for k in ('cost','hp')for team in (a,b)]
  assert (sa,sb)==(1580,1530 if f=='ts_nod'else 1600)
  assert len({(x['x'],x['y'])for x in a+b})==len(a+b)
  cases.append(dict(round=rid,package='escort',profile=profile,owner_a='ts_gdi',owner_b=f,orientation=d,gap=g,a=a,b=b,spend_a=sa,spend_b=sb,hp_a=ha,hp_b=hb,cap_ticks=1750))
  for side,owner,units,opp in [('A','ts_gdi',a,b),('B',f,b,a)]:
   for j,x in enumerate(units,1):
    n=x['id'];orders.append(dict(round=rid,profile=profile,side=side,index=j,actor_id=n,owner=owner,hp=x['hp'],cost=x['cost'],native_ai='AttackAnything',staged='HoldFire',ai_control='AttackAnything',human_order='Defend',attack_move_x=opp[0]['x'],attack_move_y=48,source=r[n]['source']))
  acc.append(dict(round=rid,package='escort',profile=profile,mode='direct'if g==4 else'adverse',orientation=d,expected_owners='ts_gdi|'+f,count_a=len(a),hp_a=ha,count_b=len(b),hp_b=hb,spend_a=sa,spend_b=sb,cap=1750,objective='At fixed enemy spend trade five rifles for launchers. Compare vehicle survival and infantry damage by type.',gate='Full HP, clean world, owner, Defend and actual damage. No timeout wins.',review='Matched stock vs 07, identical placements. Watch counter loss or a universal sweep. No per-shot attribution.'))
for name,data in [('orders.csv',orders),('acceptance.csv',acc),('availability.csv',list(gates.values()))]:strict(q/name,encode(data))
strict(q/'teams.json',jsonb(dict(cases=cases,version=1)))
strict(q/'plan.json',jsonb(dict(cases=len(cases),units=len(orders),control='Same seed stock and 07. HoldFire then both human Defend. Actual TS GDI and TKM tech coexistence in bc036, TS Nod roster f4d63, 9a2b3. Do not infer exact co-formation. No promotions or upgrades.',data={k:lp.hashfile(q/k)for k in ['orders.csv','acceptance.csv','teams.json','availability.csv']})))
print(len(cases),len(orders),lp.hashfile(q/'teams.json'))
