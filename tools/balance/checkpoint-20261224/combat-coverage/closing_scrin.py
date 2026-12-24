from pathlib import Path
import json,collections,csv,hashlib
D=Path.cwd()
P=D.parent/'foreman/0809-control'
games=[g for g in json.loads((P/'games.json').read_bytes()) if 'scrin'in g['teams']and g['classification']=='decisive'and g['teams'][0]!=g['teams'][1]and min(g.get('spent',[1]))>0]
def log(g,n):return next((D.parent/g['path']/'games').glob('**/Logs/cameo-ai-'+n+'.jsonl'))
def rows(g,n):return [json.loads(x)for x in log(g,n).read_text(encoding='utf-8-sig').splitlines() if x.strip()]

from grouped import *
def extract(g):
 m=log(g,'matches');assert lp.hashfile(m)==g['match_sha256']
 results=rows(g,'matches')
 assert len(results)==2 and all(r['game_uid']==g['uid']and r['duration_ticks']==g['ticks']for r in results)
 assert {r['player']['faction']for r in results}==set(g['teams'])
 assert all(r['player']['outcome']==g['outcomes'][g['teams'].index(r['player']['faction'])]for r in results)
 sums=[];arsenal=[];places=[];inputs=[]
 files=['matches','players-*','situations','unit-queue-*']
 for stem in files:
  p=log(g,stem)
  inputs.append(dict(uid=g['uid'],path='../'+p.relative_to(D.parent).as_posix(),sha256=lp.hashfile(p)))
 for x in results:
  s=x['player'];seat=s['seat'];f=s['faction']
  def mine(stem):return [a for a in rows(g,stem)if a.get('game_uid')==g['uid']and a.get('seat')==seat]
  pl=mine('players-*');sit=mine('situations');que=mine('unit-queue-*')
  assert sit and all(y['faction']==f for y in sit)
  first={};ready={};end={}
  for v in pl:
   if v.get('kind')=='building_placed':first.setdefault(v['actor'],v['tick'])
  for v in que:
   if v.get('kind')=='ready':ready.setdefault(v['type'],v['tick']);end[v['type']]=v['tick']
  for a,t in first.items():places.append(dict(uid=g['uid'],faction=f,type=a,first_placed=t))
  for z in x['arsenal']:
   n=z['type'];victims=z.get('killed_by_victim',{})or{}
   assert sum(victims.values())<=z['killed_value']
   item=dict(uid=g['uid'],faction=f,actor=n,category=klass(n)if n in jobs else 'other',created=z['created'],lost=z['lost'],lost_value=z['lost_value'],killed_value=z['killed_value'],ready_first=ready.get(n,''),ready_last=end.get(n,''),**{c:sum(val for target,val in victims.items()if target in jobs and klass(target)==c)for c in ['combat','defense','economy','structure','support']})
   item['all_targets']=json.dumps(victims,sort_keys=True,separators=(',',':'))
   arsenal.append(item)
  for r in sit[-20:]:
   own=r['own'];ms=r.get('mission')or{}
   sums.append(dict(uid=g['uid'],faction=f,tick=r['tick'],end_tick=g['ticks'],last_sample=r==sit[-1],result=s['outcome'],seat=seat,style=r.get('personality_current',''),mission=ms.get('type',''),phase=own.get('director_phase',''),urgency=r.get('urgency',''),army=own['army_value'],buildings=own['buildings'],harvesters=own['harvesters'],defense=own['defence_value'],banked=own['banked_cash'],own_kill_window=own['kills_cost_window'],own_loss_window=own['deaths_cost_window']))
 return sums,arsenal,places,inputs
def pairs():
 # Actual opponents in three completed, spending cross games. Do not infer the cause from kills.
 a=[]
 def add(sub,tgt,role,why):
  s='scrin_'+sub;v=matchrow(s,tgt,role,why,'closing_pressure','cross_match')
  assert v and s in waveD and (tgt in waveD or tgt=='cabal_enlighted'),(s,tgt)
  if tgt=='cabal_enlighted':
   v.update(role='peer',case='critical_transition',prediction='Laser until critical health, then suicide. Track detonation and surviving enemy after death. Any direct win is diagnostic only.')
  a.append(v)
 for n in ['ts_nod_attackbuggy','ts_nod_attackcycle']:
  add('seeker',n,'intended','Early light hunter must trade into observed scout vehicles. Check whether it can hit before losing hulls.')
  add('devourer_tank',n,'peer','Later gate response. Check the practical value of a heavier slower unit against early mobile pressure.')
 add('disintegrator','ts_nod_attackbuggy','counter','Gun buggy punishes short-range infantry. Confirm the stated weakness.')
 add('disintegrator','ts_nod_attackcycle','intended','Cycle vulnerable to infantry. Check reach and exchange against ranged armor.')
 add('stormrider','ts_nod_attackcycle','peer','Check air access, intercept timing and explicit anti-air fire. Do not treat a held position as pursuit.')
 for s in ['gun_walker','shard_walker','corrupter','buzzers','ravager']:
  add(s,'ts_nod_elitecadre','intended'if s in ['gun_walker','shard_walker','corrupter']else 'peer','Unarmored elite infantry with rapid bullets. Check the armor-specific opening. Ravager also requires an unobserved Stasis Chamber.')
 for s in ['gun_walker','shard_walker','corrupter','devourer_tank','buzzers','stormrider']:
  add(s,'cabal_enlighted','peer' if s in ['devourer_tank','buzzers','stormrider']else 'intended','Flak cyborg with a high-damage laser and multiple percentage hits. Account for promotion and post-death behavior separately.')
 for s in ['seeker','devourer_tank','stormrider']:
  add(s,'cabal_artilleryspider','intended' if s!='devourer_tank'else 'peer','Light long-range walker. Test interception and first fire. Aircraft production was absent in the observed game.')
 for s in ['disintegrator','devourer_tank','gun_walker']:
  add(s,'cabal_ravager','peer','Plate on a vehicle. Check effective hit and burst damage against this mixed profile before assigning a counter.')
 return a
def produce():
 folder=D/'closing-scrin'
 assert len(games)==3
 data=[extract(g)for g in games]
 for file,group0 in zip(['snapshots','arsenal','first-placement','provenance'],zip(*data)):
  strict(folder/(file+'.csv'),encode([x for y in group0 for x in y]))
 a=pairs();assert len(a)==24
 for name,part in [('pairs',[x for x in a if x['case']!='critical_transition']),('conditional',[x for x in a if x['case']=='critical_transition'])]:
  strict(folder/(name+'.csv'),encode(part));strict(folder/('ids.txt' if name=='pairs'else 'conditional.ids'),('\n'.join(sorted({x['actor_id']for x in part}))+'\n').encode())
 print(len(games),len(a),'pairs',lp.hashfile(folder/'pairs.csv'))
 for z in readcsv(folder/'arsenal.csv'):
  if int(z['killed_value'])>=14000 and z['category']=='combat':print(z['actor'],z['killed_value'],z['combat'],z['economy'],z['structure'])
if __name__=='__main__':produce()
