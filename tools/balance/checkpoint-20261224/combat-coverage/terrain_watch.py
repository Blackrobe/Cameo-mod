"""Map and non-Health effects in baseline trials. Conservative graph, classify activation separately."""
from decisionio import *
from functools import lru_cache
import re
out=D/'hazards';out.mkdir(exist_ok=True)
wc={k.lower():k for k in W}
def names(v):
 if isinstance(v,str):return [t.strip().lower()for t in v.split(',')if t.strip()]
 return []
def resolve_fields(n):
 for t,v in A[n].items():
  if not isinstance(v,dict):continue
  if t.startswith(('Armament','LaserArmament','GatlingArmament','FireWarheadsOnDeath','Explodes','PeriodicExplosion','FireWarhead','KillsSelf','FireProjectilesOnDeath','FireWeaponOnDeath')):
   if 'Armament'in t and not basic(v):continue
   for f in ('Weapon','Weapons','EmptyWeapon','AmmoWeapon','WeaponName'):
    for a in names(v.get(f)):
     if a in wc:yield t,wc[a],v.get('DeathTypes',''),v.get('RequiresCondition','')
@lru_cache(None)
def hazards(n):
 def walk(w,root,seen):
  if w in seen:return
  for tag,v in W[w].items():
   if not tag.startswith(('Warhead','Projectile'))or not isinstance(v,dict):continue
   ty=v.get('$','')
   if ty in ('SpawnActor','SpawnActorOrWeapon','SpawnActorInArea','CreateResource','DestroyResource','CreateTintedCells','AttachDelayedWeapon','FireRadius','TriggerLayerWeapon','FireReverseRadius')or int(v.get('Delay','0').split(',')[-1]or 0)>120:
    detail=v.get('AddsResourceType')or v.get('Actors')or v.get('Actor')or v.get('Weapon')or ''
    yield root+'/'+w+':'+tag,ty,detail,v.get('Delay',''),v.get('Duration',''),W[w].get('__source')
   for key,val in v.items():
    if 'Weapon' in key or key in ('Fragments','Clusters','Cluster'):
     for child in names(val):
      if child in wc:yield from walk(wc[child],root+'/'+w+':'+tag,seen|{w})
 for_attack=[]
 for t,w,dt,cond in resolve_fields(n):
  for path,ty,arg,delay,duration,source in walk(w,t,set()):
   for_attack.append((path,ty,arg,dt,cond,delay,duration,source))
 return sorted(set(for_attack))
def runs():
 rows=[]
 for wave in ('primary','confirmation'):
  plan=jload(R/f'wave2-{wave}-mixed-plan/plan.json')
  for bi,b in enumerate(plan['batches']):
   groups=collections.defaultdict(list)
   for i,r in enumerate(b['records'],1):
    for n in (r['actor_id'],r['opponent']):
     for item in hazards(n):groups[(n,*item)].append(i)
   for (n,path,effect,value,trigger,condition,delay,duration,source),indices in groups.items():
    rows.append(dict(wave=wave,batch=bi,first=min(indices),last=max(indices),rounds=many(map(str,indices)),actor_id=n,trigger_death=trigger,condition=condition,path=path,effect=effect,value=value,delay=delay,duration=duration,source=source))
 return rows
def checkinit():
 d=R/'wave2-primary-mixed/batch-0003-seed-876003'
 log=next(d.glob('games/**/lua.log'))
 rec=jload(R/'wave2-primary-mixed-plan/plan.json')['batches'][3]['records']
 out0=[]
 for line in log.read_text(encoding='utf-8-sig').splitlines():
  if not line.startswith('BATCH_INIT'):continue
  i,a,h,b,t,*_=map(int,line.split()[1].split(','));x=rec[i-1]
  diff=(a*x['hp']-h,b*x['enemy_hp']-t)
  if any(diff):
   out0.append(dict(case=i,subject=x['actor_id'],opponent=x['opponent'],subject_short=diff[0],opponent_short=diff[1],evidence=os.path.relpath(log,D),log_sha=lp.hashfile(log)))
 deficits=[y[k] for y in out0 for k in ['subject_short','opponent_short']if y[k]]
 assert (len(out0),len(deficits),sum(deficits))==(11,13,840) and all(y%20==0 for y in deficits)
 strict(out/'pack3-init.csv',encode_all(out0))
if __name__=='__main__':
 rows=runs();checkinit()
 print('reachable',sorted({(r['actor_id'],r['effect'],r['value'])for r in rows if r['effect']=='CreateResource'}))
 for k in range(4):
  b=[x for x in rows if x['wave']=='primary' and x['batch']==k]
  print(k,collections.Counter((x['effect'],x['value'],x['trigger_death'])for x in b))
 strict(out/'wave2-effects.csv',encode_all(rows))
 other=[dict(actor_id=n,path=u,effect=e,value=v,death=dt,condition=c,source=src)for n in fighters for u,e,v,dt,c,delay,duration,src in hazards(n)if e=='CreateResource']
 strict(out/'combat-resources.csv',encode_all(other))
