"""Center-hit estimates and independent native tick accounting. No automatic gameplay edits or certification."""
from actor_subset import *
from math import prod,ceil
from fractions import Fraction
from statistics import median
from functools import lru_cache
from collections import defaultdict,Counter
import csv,re
TT=selected();out=D/'pressure-01'
U4,U5,U6=[sorted({x['actor_id']for x in readcsv(G/f'wave3-{i:02}-orders/pairs.csv')})for i in [4,5,6]]
rifle=U4+[GL,GN]
esc=U5+[gun,'ra1_allies_reconranger','ra1_allies_ranger','ts_nod_attackbuggy']
tanks=U6
rocket=[K,B,'td_gdi_rocketsoldier','ts_nod_rocketinfantry']
sample=set(rifle+esc+tanks+rocket)
def mods(n,k):
 return [int(h['Modifier']) for a,h in TT[n].items() if a.split('@')[0]==k and not h.get('RequiresCondition')]
def apply(base,factors):return int(Fraction(int(base)*prod(factors),100**len(factors)))
def tag(s):return set(re.split(r'\s*,\s*',s.strip()))
def world(templates):
 return sum(map(int,templates.split('c')[:1]))*1024+int(templates.split('c')[1])if 'c'in templates else int(templates)
def good(o,t):
 return (not o.get('ValidTargets') or tag(o['ValidTargets'])&t)and not tag(o.get('InvalidTargets',''))&t
def arms0(n):
 for key,tr in TT[n].items():
  if key.split('@')[0]!='Armament'or tr.get('Name')=='garrisoned':continue
  if any(not z.strip().startswith('!')for z in tr.get('RequiresCondition','').split('&&')if z.strip()):continue
  w=tr['Weapon'];yield key,w,tr,W[w]
def heads(o):
 return [(key,h)for key,h in o.items()if key.startswith('Warhead')and isinstance(h,dict)and 'Damage'in h and h.get('$')in ('SpreadDamage','AreaDamage','AreaDamagePercentage')]
def calc(n,h,ar,hp):
 typ=h['$'];d=int(h['Damage']);vo=int(h.get('Versus',{}).get(ar,'100'))
 fp=mods(n,'FirepowerMultiplier')
 assert 'Heaviness'not in h
 if typ=='AreaDamagePercentage':
  return 0,0,apply(hp,fp+[d,vo])*100//int(h.get('PercentageDenominator','100'))
 pl=int(h.get('PercentageScale',0));u=(d*pl+100000)//200000
 pct=apply(hp,fp+[u,int(h.get('PercentageVersus',{}).get(ar,'100'))])*100//int(h.get('PercentageDenominator','10000'))if pl else 0
 return apply(d,fp+[vo]),pct,0
def stats(n,tags,ar,hp):
 out=[]
 for k,w,v,o in arms0(n):
  if not good(o,tags):continue
  hds=[(k,h)for k,h in heads(o)if good(h,tags)and'Enemy'in tag(h.get('ValidRelationships','Enemy'))]
  if not hds:continue
  vals=[calc(n,h,ar,hp)for key,h in hds]
  flat,fold,legacy=(sum(v)for v in zip(*vals))
  burst=int(o.get('Burst',1));delay=[int(t)for t in o.get('BurstDelays','').split(',')if t.strip()]
  if burst>1:assert len(delay)in(1,burst-1)
  if len(delay)==1:delay=delay*(burst-1)
  reload=max(1,apply(o['ReloadDelay'],mods(n,'ReloadDelayMultiplier')))
  rng=apply(world(o.get('Range','5120')),mods(n,'RangeMultiplier'))
  p=o['Projectile'];p=p if isinstance(p,dict)else{'$':p}
  impacts=len(p.get('ImpactTicks','0').split(','));cycle=reload+sum(delay)
  strike=(flat+fold+legacy)*impacts
  assert strike>0
  need=ceil(hp/strike)
  out.append(dict(weapon=w,arm=k,tags=','.join(sorted(tags)),armor=ar,hp=hp,range_wu=rng,range_cells=round(rng/1024,4),reload=reload,burst=burst,burst_gaps=','.join(map(str,delay)),cycle=cycle,delay=v.get('FireDelay',0),projectile=p['$'],impacts=impacts,flat=flat,folded=fold,extra_pct=legacy,per_shot=strike,shots_for_one=need,excess_on_terminal=need*strike-hp,nominal_hp_per_1000_per_tick=round(strike*burst*1000/cycle/price(n),3),percent_parts=len([h for key,h in hds if h['$']=='AreaDamagePercentage']),power_pct='*'.join(map(str,mods(n,'FirepowerMultiplier')))or '100',damage_channels='|'.join(k for k,h in hds),weapon_source=o['__source']))
 return out
@lru_cache(None)
def hit(n,b):
 t=TT[b];a=t['Armor']['Type'];tags=tag(t['Targetable']['TargetTypes']);hp=int(t['Health']['HP'])
 return stats(n,tags,a,hp)
def archive(path):
 index=jload(path/'index.json');ctrl=jload(path/'controls.json')
 assert ctrl['index']==lp.hashfile(path/'index.json')and all(lp.hashfile(path/k)==sha for k,sha in index['hashes'].items())
 rows=readcsv(path/'rounds.csv')
 assert len(rows)==144 and all(v['rules_hash']=='d9bca9e2fa09800d'and v['subject_stance']==v['opponent_stance']=='AttackAnything'for v in rows)
 root=D.parent/rows[0]['map'];log=Path(jload(root/'receipt.json')['support'])/'Logs/lua.log'
 assert {lp.hashfile(log)}=={v['lua_log']for v in rows}
 signals=defaultdict(list);positions=defaultdict(dict);times=defaultdict(dict)
 for l in log.read_text(encoding='utf-8-sig').splitlines():
  if l.startswith('TRACE_DMG '):
   i,t,side,h,ct=l.split()[1].split(',');signals[int(i),side].append((int(t),int(h),int(ct)))
  elif l.startswith('TRACE_POS '):
   i,phase,t,side,num,x,y,z,h,hmax=l.split()[1].split(',')
   if phase=='FIRST_KILL':
    p=positions[int(i),side];assert num not in p
    p[num]=int(h)
  elif l.startswith('TRACE_TIME '):
   i,phase,t,*rest=l.split()[1].split(',')
   times[int(i)][phase]=int(t)
 return rows,signals,positions,times,log
def levels(n):
 if n in rifle:return 'rifle'
 if n in rocket:return 'launcher'
 if n in tanks:return 'armor'
 return 'vehicle'
def deliver(path):
 rows,dmg,pts,tm,log=archive(path)
 out=[]
 for x in rows:
  i=int(x['round']);end=int(x['ticks']);foes=[x['actor_id'],x['opponent']]
  if not all(n in sample for n in foes):continue
  assert 'FIRST_KILL'in tm[i] and tm[i]['END']==end,(i,tm[i])
  t=tm[i]['FIRST_KILL']
  for caller,target,n,b in [('A','B',*foes),('B','A',*reversed(foes))]:
   key=lambda s,cat:int(x[(''if s=='A'else'enemy_')+cat])
   count=key(caller,'count');cost=key(caller,'credits');enemy=key(target,'count');ec=key(target,'credits')
   hp=int(TT[b]['Health']['HP']);ownhp=int(TT[n]['Health']['HP']);total=enemy*hp
   assert cost==count*price(n) and ec==enemy*price(b)
   assert {key('A','first_loss'),key('B','first_loss')}&{t}
   sig=dmg[i,target];si=dmg[i,caller];pos=pts[i,target]
   assert all(0<h<=hp for h in pos.values())and len(pos)<=enemy
   e0=total-sum(pos.values());e1=total-key(target,'hp')
   losses=sum(h for tt,h,c in sig);diff=losses-e1
   assert diff>=0 and sum(h for tt,h,c in sig if tt<=t)>=e0
   first=sig[0][0]if sig else None
   first_in=si[0][0]if si else None
   profiles=hit(n,b);assert profiles,(n,b)
   floor=sum(v['nominal_hp_per_1000_per_tick']for v in profiles);full=sum(v['per_shot']for v in profiles)
   first_n=sig[0][1]if sig else 0
   one=len(profiles)==1 and profiles[0]['impacts']==1
   opening=min((tt for tt in (first,first_in)if tt is not None),default=0)
   own_at_first=len(pts[i,caller]);plateau=t-opening+1
   assert plateau>0
   rr=dict(wave=path.name,round=i,side=caller,actor_id=n,opponent=b,scenario=x['role'],gap=x['gap'],orientation=x['orientation'],family=levels(n)+'-'+levels(b),armor=TT[n]['Armor']['Type'],foe_armor=TT[b]['Armor']['Type'],count=count,spend=cost,foe_count=enemy,foe_spend=ec,hp_per_credit=round(ownhp/price(n),4),foe_hp_per_credit=round(hp/price(b),4),first_in=first_in or '',first_out=first or '',first_out_loss=first_n,first_out_per_unit=round(first_n/count,3),first_out_as_center_packets=round(first_n/full,4)if one else '',first_out_delay=first-opening if first is not None else '',first_death=t,contact_to_first_death=plateau,own_at_first_death=own_at_first,foe_at_first_death=len(pos),foe_injured_at_first_death=sum(q<hp for q in pos.values()),own_hp_first_pct=round(100*sum(pts[i,caller].values())/(count*ownhp),4),enemy_loss_at_first=e0,foe_damage_at_first_pct=round(100*e0/total,4),net_per1000_first_tick_avg=round(1000*e0/(plateau*cost),4),till_first_death_damage_ticks=sum(tt<=t for tt,h,c in sig),out_loss_ticks=len(sig),ticks=end,net_enemy_loss=e1,total_downward_ticks_hp=losses,upward_ticks_hp=diff,net_per1000_active_tick_avg=round(1000*e1/(max(1,end-opening+1)*cost),4),nominal_center_per1000_tick=round(floor,4),weapons='|'.join(v['weapon']for v in profiles),base_range_cells='|'.join(str(v['range_cells'])for v in profiles),nominal_single_shot=full if one else '',finishing_excess_model=profiles[0]['excess_on_terminal']if one else '',own_pct=x['hp_pct']if caller=='A'else x['enemy_hp_pct'],foe_pct=x['enemy_hp_pct']if caller=='A'else x['hp_pct'],won=key(caller,'survived')>0 and key(target,'survived')==0,sha=x['lua_log'])
   out.append(rr)
 return out
def aggregate(rows):
 buckets=defaultdict(list)
 for v in rows:buckets[v['actor_id'],v['opponent']].append(v)
 ans=[]
 for (n,b),q in sorted(buckets.items()):
  med=lambda k:round(median(float(x[k])for x in q if x[k]!=''),3)if any(x[k]!=''for x in q)else''
  p=hit(n,b)
  ans.append(dict(actor_id=n,opponent=b,role=q[0]['family'],starts=len(q),wins=sum(x['won']for x in q),low_winner=min(float(x['own_pct']if x['won']else x['foe_pct'])for x in q),first_out_absent=sum(x['first_out']==''for x in q),nominal_per1000=q[0]['nominal_center_per1000_tick'],range_cells=q[0]['base_range_cells'],first_kill_hp_per1000=med('net_per1000_first_tick_avg'),whole_hp_per1000=med('net_per1000_active_tick_avg'),pct_removed_by_first_kill=med('foe_damage_at_first_pct'),enemy_injured_at_first_kill=med('foe_injured_at_first_death'),own_lost_first=sum(x['own_at_first_death']<x['count']for x in q),foe_lost_first=sum(x['foe_at_first_death']<x['foe_count']for x in q),first_out_delay=med('first_out_delay'),duration_to_first=med('contact_to_first_death'),ticks=med('ticks'),outgoing_ticks=med('out_loss_ticks'),downward_hp=med('total_downward_ticks_hp'),upward_hp=med('upward_ticks_hp'),spend=med('spend'),foe_spend=med('foe_spend'),weapons=q[0]['weapons']))
 return ans
def write():
 allrows=[]
 for k in (3,4,5,6):
  f=G/f'wave3-{k:02}-orders';result=deliver(f);print(k,len(result)//2);allrows+=result
 grouped=aggregate(allrows)
 profiles=[dict(actor_id=g['actor_id'],opponent=g['opponent'],**p)for g in grouped for p in hit(g['actor_id'],g['opponent'])]
 curves=[dict(actor_id=n,reference=b,**z)for n in sorted(sample)for b,tags,ar,hp in [('line',{'Ground','Infantry'},'Flak',22000),('heavy foot',{'Ground','Infantry'},'Heavy',120000),('technical',{'Ground','Vehicle'},'Scout',27500),('wolverine',{'Ground','Vehicle'},'Light',30000),('gun walker',{'Ground','Vehicle'},'Medium',60000),('titan',{'Ground','Vehicle','Tank'},'Heavy',100000),('barracks',{'Ground','Structure'},'Wood',200000),('concrete reference',{'Ground','Structure'},'Concrete',400000)]for z in stats(n,tags,ar,hp)]
 out.mkdir(exist_ok=True)
 for name,rows in [('rounds',allrows),('pair',grouped),('center',profiles),('references',curves)]:strict(out/(name+'.csv'),encode(rows))
 print(len(grouped),len(profiles),len(curves))
if __name__=='__main__':write()
