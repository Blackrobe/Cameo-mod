"""Follow every concrete AirstrikePower level including unqueued powerproxy and defaults."""
from ornistrike import *
from full_reach import all_traits
from common import A,W,spl
from scoped_resolution import overlays,flat,emit,diff
from ledger import encode
import collections
def lev(q):
 return {k:v for k,v in q.items() if k.isdigit()}if isinstance(q,dict)else {}
def digest(data):return h(json.dumps(data,sort_keys=True,separators=(',',':')).encode())
def matrix(group):
 for n,x in sorted(group.items()):
  for k,t in x.items():
   if k.split('@')[0]not in ('AirstrikePower','AirstrikePowerRV','AirstrikePowerAS'):continue
   assert isinstance(t,dict)
   levels=lev(t.get('Prerequisites'));units=lev(t.get('UnitTypes'));squads=lev(t.get('SquadSizes'));posts=lev(t.get('BeaconPosters'))
   for m in sorted(set(levels)|set(units)|set(squads)|set(posts) or {'1'}):
    a=units.get(m,'');o=group.get(a,{})
    errors=[]
    if m not in levels:errors.append('no-numbered-level')
    if not a or a not in group:errors.append('no-exact-actor')
    if 'Aircraft' not in o:errors.append('no-Aircraft')
    if 'AttackBomber' not in o:errors.append('no-AttackBomber')
    if int(squads.get(m,0))<=0:errors.append('no-squad')
    if t.get('DisplayBeacon','false').lower()=='true' and not posts.get(m,''):errors.append('no-beacon-key')
    if t.get('CameraActor','') and t['CameraActor']not in group:errors.append('no-camera')
    z=o.get('AttackBomber')or {}
    names=spl(z.get('Armaments','primary, secondary'))
    arms={k:v for k,v in o.items()if k.split('@')[0]=='Armament'}
    linked=[v.get('Weapon','')for v in arms.values()if v.get('Name','primary')in names]
    unlinked=[v.get('Weapon','')for v in arms.values()if v.get('Name','primary')not in names]
    yield dict(host=n,trait=k,level=m,levels=','.join(levels),actor=a,count=squads.get(m,''),camera=t.get('CameraActor',''),poster=posts.get(m,''),singular_poster=t.get('BeaconPoster',''),image=t.get('BeaconImage','beacon'),aircraft='Aircraft'in o,bomber='AttackBomber'in o,ordinary='AttackAircraft'in o,auto='AutoTarget'in o,order_rejection='RejectsOrders'in o,names=','.join(names),linked=','.join(linked),unlinked=','.join(unlinked),problems=';'.join(errors),source=A[n]['__source'])
def check():
 rs=overlays(label);group={};orig={};d={}
 assert {n.lower()for n in rs.actors if not n.startswith(('^','$','-'))}==set(A)|{bomber}
 for n,x in all_traits():
  z=rs.resolve(n);now={k.key:flat(k)for k in z.children}
  if x!=now:d[n]=diff(x,now)
  if any('AirstrikePower'in k or k.split('@')[0] in ('AttackBomber','Aircraft')for k in set(x)|set(now))or n.startswith('camera'):
   orig[n]=x;group[n]=now
  if n==base_unit:equal=digest(x);assert equal==digest(now)
 assert list(d)==[host],[(n,list(d[n])[:3])for n in list(d)[:5]]
 assert set(d[host])=={'/AirstrikePower@orni/UnitTypes/1','/AirstrikePower@orni/BeaconPosters'}
 assert {n for n in rs.weapons if not n.startswith(('^','$','-'))}==set(W)
 for k,w in W.items():
  assert flat(rs.resolve_weapon(k))=={j:y for j,y in w.items() if not j.startswith('__')},k
 q=rs.resolve(bomber);group[bomber]=b={k.key:flat(k)for k in q.children}
 assert not {'Buildable','AttackAircraft','AutoTarget','Rearmable','AmmoPool','AttackMove'}&{k.split('@')[0]for k in b}
 assert {'AttackBomber','Aircraft','RejectsOrders','WithFacingSpriteBody','Targetable'}<=set(b)
 for tr,p in [('Health','HP'),('Armor','Type'),('Aircraft','Speed'),('Aircraft','CruiseAltitude'),('Aircraft','TurnSpeed'),('Aircraft','Repulsable'),('RenderSprites','Image'),('RenderSprites','PlayerPalette'),('SpawnActorOnDeath','Actor'),('Valued','Cost')]:
  assert b[tr][p]==group[base_unit][tr][p]
 prev=list(matrix(orig));post=list(matrix(group))
 a=[z for z in post if z['host']==host];assert len(a)==1 and a[0]['linked']=='OrniBomb,OrniGun' and not a[0]['problems'],a
 assert [z for z in prev if z['host']!=host]==[z for z in post if z['host']!=host]
 assert [z for z in post if z['problems']and 'no-numbered-level' not in z['problems']]==[]
 for name,data in [('before-levels.csv',prev),('after-levels.csv',post)]:
  write_new(ROOT/label/name,encode(data))
 print(len(post),'levels',len(set(z['host']for z in post)),len(set(z['actor']for z in post)),[(z['host'],z['problems'])for z in prev if z['problems']])
 emit(label,dict(scope='Static Python resolved complete traits on isolated overlay. No native utility or launch.',actor_count_before=len(A),actor_count_after=len(A)+1,weapon_count_unchanged=len(W),unchanged_player_aircraft=equal,actor_changes=d,new_bomber_traits=b,levels=len(post),hosts=len({z['host']for z in post}),referenced_planes=len({z['actor']for z in post}),all_attack_bomber_actors=sorted(n for n,t in group.items() if 'AttackBomber'in t),aircraft_checked=sum('Aircraft'in t for t in group.values()),unreached_cautions=[z for z in post if z['problems']]))
if __name__=='__main__':check()
