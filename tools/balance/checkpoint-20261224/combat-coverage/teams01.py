"""Composition data only. The assigned driver owns all launch, map, timing and run operations."""
from wave3 import *
import math
p=D/'combined-01'
pr=jload(p/'receipt.json')
assert all(lp.hashfile(p/k)==v for k,v in pr['files'].items())
purchases=readcsv(p/'purchases.csv')
combos=readcsv(p/'challenges.csv')
def group(tag,f,ids):
 a=[v for v in purchases if v['owner']==f and v['package']==tag]
 assert len(a)==2 and '|'.join(v['actor']+'*'+v['count']for v in a)==ids
 return a
def layout(rows,dir,gap,subject):
 # The order below is also the persistent actor index, screen first followed by main line.
 front=48-gap//2*dir
 facing='East'if (dir==1)^(subject and gap==12)else'West'
 ret=[];depth=0
 for r in reversed(rows):
  n=r['actor'];q=int(r['count']);h=int(r['unit_hp'])
  assert int(A[n]['Health']['HP'])==h and int(r['price'])==price(n)
  assert r['owner'] in fits(n)and r['ai']==attrs(n)['ai']=='AttackAnything'
  assert n not in ban and 0<q<=16 and priority(n)
  for k in range(0,q,7):
   m=min(q-k,7)
   for j in range(m):
    ret.append(dict(id=n,x=front-dir*depth,y=48+j-m//2,facing=facing,hp=h,cost=price(n)))
   depth+=1
 return ret
def write():
 cases=[];positions=[];windows=[]
 for x in combos:
  if x['status']!='ordinary':continue
  a=group(x['package'],x['owner'],x['subject']);b=group(x['profile'],x['opponent'],x['opposition'])
  for us,them in [(a,b),(b,a)]:
   for m in us:assert any(lock(m['actor'],n['actor']) for n in them),(m['actor'],them)
  assert lock(a[0]['actor'],b[0]['actor']) and lock(b[1]['actor'],a[0]['actor'])
  for gap,ori in [(4,1),(4,-1),(12,1),(12,-1)]:
   i=len(cases)+1;u=layout(a,ori,gap,True);v=layout(b,-ori,gap,False)
   assert len({(t['x'],t['y'])for t in u+v})==len(u+v)and max(len(u),len(v))<=16
   assert min(abs(l['x']-r['x'])for l in u for r in v)==gap
   c=dict(round=i,package=x['package'],profile=x['profile'],owner_a=x['owner'],owner_b=x['opponent'],gap=gap,orientation=ori,cap_ticks=int(x['cap_ticks']),a=u,b=v)
   for side,team in [('a',u),('b',v)]:
    c['hp_'+side]=sum(t['hp']for t in team);c['spend_'+side]=sum(t['cost']for t in team)
    for j,t in enumerate(team,1):
     positions.append(dict(round=i,side=side.upper(),index=j,owner=c['owner_'+side],**t))
   assert (c['spend_a'],c['spend_b'])==(int(x['subject_total']),int(x['opponent_total']))
   assert abs(c['spend_a']-c['spend_b'])*20<=min(c['spend_a'],c['spend_b'])
   cases.append(c)
   windows.append(dict(round=i,package=x['package'],profile=x['profile'],mode='direct'if gap==4 else'adverse',orientation=ori,expected_owners=c['owner_a']+'|'+c['owner_b'],count_a=len(u),hp_a=c['hp_a'],count_b=len(v),hp_b=c['hp_b'],spend_a=c['spend_a'],spend_b=c['spend_b'],cap=c['cap_ticks'],objective='Observe armor survival versus balanced-front mainline'if x['profile']=='ordinary-td'else ('Does a rifle-heavy screen restore counterplay?'if x['profile']=='ordinary-screen'else'Does the screened rocket line destroy the armor and remain operational?'),gate='Full pre-order HP, clean world, true owners and per-unit native stance both sides. Every surviving index + HP at end. Timeout is unresolved.',review='Report each armor and launcher survivor and remaining HP, screen count, total HP share and cost-weighted surviving HP share. Keep orientation and approach distinct. No unit-level price credit alone.'))
 assert len(cases)==36 and len(windows)==36
 for c,d in zip(cases[::2],cases[1::2]):
  for z in ('a','b'):
   for u,v in zip(c[z],d[z],strict=True):
    assert u['x']+v['x']==96 and u['y']==v['y'] and u['id']==v['id'] and u['facing']!=v['facing']
 strict(p/'teams.json',jsonb(dict(version=1,cases=cases)))
 strict(p/'formation.csv',encode(positions));strict(p/'acceptance.csv',encode(windows))
 strict(p/'adapter.json',jsonb(dict(files={f:lp.hashfile(p/f)for f in ['teams.json','formation.csv','acceptance.csv','purchases.csv','challenges.csv','readiness.csv']},source=lp.hashfile(Path(__file__)),cases=len(cases),actors=len(positions),scope='Data only. No launcher. Native locked actor and HP checks. The 12-cell start also reverses A, so gap and turning are a combined adverse condition. The front gap differs from the rocket to armor gap. Full-match membership and simultaneous survival are independent checks.')))
 print(len(cases),len(positions),lp.hashfile(p/'teams.json'))
if __name__=='__main__':write()
