from wave3 import *
from terrain_watch import hazards
from collections import defaultdict,Counter
import re
AMi='asianalliance_militia';TR='tkm_rifleman';AR='ra1_allies_rifleinfantry';SR='ra1_soviets_rifleinfantry';ARG='ra1_allies_ranger';Ht='ra1_allies_mediumtank';gt='ra1_soviets_gatlingtank';QB='tkm_quadtruck';TC='tkm_technical';W2='ts_gdi_wolverinemkii';qu='asianalliance_quasar';pul='asianalliance_pulverizer';T2='ts_gdi_titanmkii';lynx='asianalliance_lynxtank';spider='cabal_laserspider';dev='scrin_devourer_tank'
def four():
 a=[AMi,TR,L,TL,AR,SR];out=[]
 for i,n in enumerate(a):
  good=[G1,B];bad=[gun if n!=L else gt,WL if n!=L else 'ra1_allies_reconranger',ARG if n!=AR else 'ts_nod_attackbuggy'];peer=[AMi if n==AR else a[(i+1)%len(a)]]
  note='Line rifle versus unarmored and Flak launchers. Check advertised vehicle weakness separately on anti-infantry hulls. Compare early rifle peer and same targets at actual spend. '+{'asianalliance_militia':'Check short shotgun range before upgrades.','tkm_rifleman':'Single-shot stock only. Semi-auto upgrade excluded.','ts_gdi_lightinfantry':'Compare same TSMinigun carried by Nod. GDI opposition substituted to avoid a duplicate.','ts_nod_lightinfantry':'Stock TSMinigun. Exclude upgrade laser.','ra1_allies_rifleinfantry':'Carbine baseline. Same-family scout substitution.','ra1_soviets_rifleinfantry':'Early line before promotion and doctrine.'}[n]
  out.append((n,good,bad,peer,note))
 return out
def checkf(spec,num=4):
 x=pack(num,spec,'screen',False)
 ids={v[k]for v in x for k in ['actor_id','opponent']}
 seen={frozenset((t['actor_id'],t['opponent']))for k in range(1,num)for t in readcsv(D/f'wave3-{k:02}/pairs.csv')if (D/f'wave3-{k:02}/pairs.csv').is_file()}
 print('overlap',[(v['actor_id'],v['opponent'])for v in x if frozenset((v['actor_id'],v['opponent']))in seen])
 print('hazards',[(n,[(j[1],j[2],j[3])for j in hazards(n) if not j[3] or j[3] not in ('BruteMutate','TiberiumDeath','Infected','VirusDeath','MutationDeath')][:3])for n in sorted(ids)if hazards(n)][:26])
 print('special',[(n,[t for t in traits(n)if t in ('EjectOnDeath','SpawnActorOnDeath','SpawnActorsOnDeath','Explodes','SpawnActorOnDisguise','ProductionAirdrop','MineLayer','Helicopter')])for n in ids if set(traits(n))&{'EjectOnDeath','SpawnActorOnDeath','SpawnActorsOnDeath','Helicopter'}])

def danger(n):
 ds=set();hooks=[];chain=[]
 from terrain_watch import resolve_fields,wc
 explored=set()
 def walk(w):
  if w in explored:return
  explored.add(w)
  for k,t in W[w].items():
   if not k.startswith(('Warhead','Projectile'))or not isinstance(t,dict):continue
   ds.update(spl(t.get('DamageTypes','')))
   for key,v in t.items():
    if 'Weapon' in key or key in ('Fragments','Clusters','Cluster','Missile'):
     for nested in spl(v if isinstance(v,str)else''):
      if nested.lower()in wc:chain.append((w,nested));walk(wc[nested.lower()])
 for trait,g,death,req in resolve_fields(n):
  if not death:walk(g)
 for k,v in A[n].items():
  if not isinstance(v,dict):continue
  if k.startswith(('SpawnActorOnDeath','FireWarheadsOnDeath','FireProjectilesOnDeath','SpawnActorsOnDeath','EjectOnDeath','SpawnActorOnDeploy','SpawnActorOnKill','SpawnActorOnAttack','Explodes')):
   gate=spl(v.get('DeathType',v.get('DeathTypes','')))
   hooks.append((k,gate,v.get('RequiresCondition',''),v.get('Actor','')))
 return ds,hooks,chain
def guard(spec,write=None):
 ids={a for n,good,bad,other,note in spec for a in [n]+good+bad+other}
 subjects={z[0]for z in spec}
 data={n:danger(n)for n in ids};alltypes=set.union(*(v[0]for v in data.values()))
 sources=[];alerts=[]
 for n,(dmg,hooks,chain)in sorted(data.items()):
  active=[(k,d,c,a)for k,d,c,a in hooks if (not d or set(d)&alltypes)and 'wc2_cond_polymorph'not in c and not k.startswith('FireWarheadsOnDeath')]
  deaths=[w for t,w,d,c in __import__('terrain_watch').resolve_fields(n)if t.startswith('FireWarheadsOnDeath')and (not d or set(spl(d))&alltypes)and c!='schwarzermond_upgrade_helium3']
  for w in deaths:
   for k,v in W[w].items():
    if k.startswith('Warhead')and v.get('$')not in ('AreaDamage','SpreadDamage','GlowImpact','LeaveSmudge','CreateEffect','GrantExternalCondition','DamagesConcrete'):active.append((w,k,v.get('$')))
  items=[e for e in hazards(n)if not e[3] or set(spl(e[3]))&alltypes]
  if items or chain or n in ban or active:alerts.append((n,active[:3],chain[:3],[(i[1],i[2])for i in items]))
  sources.append(dict(actor=n,human_role=r[n]['player_description'],price=price(n),start=attrs(n)['ai'],field_weapons=many(w for t,w,death,c in __import__('terrain_watch').resolve_fields(n)if 'Armament'in t),damage_tags=many(sorted(dmg)),typed_death_paths=len(hooks),ordinary_death_effects=many(deaths),applicable_triggers=str(active),products=str(chain),possible_hazards=str(items),stance='AI stance release after HoldFire only. No powers, garrison, upgrades or emergency products allowed.',source=r[n]['source']))
 print('alerts',len(alerts),alerts[:8])
 if write:
  assert not alerts and not ({'FireDeath','TiberiumDeath','BruteMutate','QuestionMutate','QueenBroodlingSpawn'}&alltypes)
  strict(write/'safety.csv',encode(sources))
 return alerts

def freeze(num,spec,title):
 check=pack(num,spec,title,False);assert len(check)==36
 overlap={frozenset((e['actor_id'],e['opponent']))for j in range(1,num)for e in readcsv(D/f'wave3-{j:02}/pairs.csv')}
 assert not any(frozenset((e['actor_id'],e['opponent']))in overlap for e in check),[(e['actor_id'],e['opponent'])for e in check if frozenset((e['actor_id'],e['opponent']))in overlap]
 folder=D/f'wave3-{num:02}'
 guard(spec,folder)
 if not (folder/'pairs.csv').is_file():pack(num,spec,title,True)
 else:assert (folder/'pairs.csv').read_bytes()==encode(check)
 source=D.parent/'foreman/field1026/actors.csv';seats=readcsv(source)
 field=[]
 for n,good,bad,other,note in spec:
  used=[u for u in seats if u['actor']==n and u['seat_matches_roster']==u['producer_matches_roster']=='True'and u['first_queued']and u['first_ready']and int(u['first_queued'])<=int(u['first_ready'])and u['earliest_above_start_count']and int(u['created'])]
  field.append(dict(actor_id=n,cost=price(n),targets=many(good),counters=many(bad),peers=many(other),claims=note,gate=r[n]['prerequisites'],job_text=r[n]['player_description'],known_owners=many(sorted(fits(n))),native_subjects=many(sorted({v['uid']for v in used})),native_opponents=many(sorted({u['opponent']for u in used})),native_enemies=len({u['opponent']for u in used}),prior_evidence=lp.hashfile(source),limitation='One scripted job sample, two native AI stances. Real field signals describe exposure only. Credit unverified until combat is checked.'))
 strict(folder/'before.csv',encode(field))
 print('multi',sum(x['native_enemies']>=2 for x in field),[x['actor_id']for x in field if x['native_enemies']>=2])

def five():
 out=[]
 for n in [QB,TC,W2,WL,gt,spider]:
  good=[GL,TL];bad=[GT,S1];other=[]
  if n==QB:other=[gt,W2]
  if n==TC:other=[ARG,'ts_nod_attackbuggy']
  if n==W2:good+=[RR];other=[spider]
  if n==WL:good=[GL,GN,RR];other=[ARG]
  if n==gt:good+=[RR];other=[spider]
  if n==spider:good+=[RR];other=[TC]
  note={QB:'Base anti-infantry Quad Truck. Compare the 1100 Gatling Tank and 950 Wolverine MKII. Dedicated AA is a separate role.',TC:'Early $400 Technical versus two scout cars. Inspect MG, leave AP branch separate.',W2:'Promoted anti-personnel walker. Recon Ranger is Light armor. Sonic branch excluded.',WL:'Anti-personnel walker versus two TD rifle packs. Check real Light and same-price range, no AA assumption.',gt:'Promoted infantry and light-armor hunter. Check warm-up, first casualty and aim. AA separate.',spider:'Frontal laser scout. Separate rifle delivery and armored light targets from heavier counters. Air weakness open.'}[n]
  out.append((n,good,bad,other,note))
 return out
def rough(num,fn):
 spec=fn();rows=pack(num,spec,'draft',False);guard(spec)
 for n,_,_,_,_ in spec:print(n,r[n]['player_description'][:94],price(n),r[n]['armor'])

def six():
 out=[]
 for n,b in [(T,GT),(T2,Ht),(GT,dev),(NL,T),(Ht,NL),(dev,T2)]:
  good=[RR,TC if n!=GT else "ts_nod_attackbuggy"]if n!=Ht else [WL,TC];bad=[B,K,S1 if n!=NL else G1]
  note={T:'Walker vs two lighter vehicle types, then three launcher counters. Base weapon excludes rail.',T2:'Promoted Titan shooter. Preserve launcher exposure. Check incremental hard-target result against Heavy peer.',GT:'Stock main tank, peer Devourer on clear desert. Distinguish base anti-vehicle role from missile upgrade.',NL:'Medium armor despite name. Preserve early anti-light role and test three real anti-tank threats.',Ht:'Vehicle targets and three real counters. Medium Tank is Heavy armor. Assess rifle overmatch separately.',dev:'Uncharged clear ground only. Compare anti-vehicle response and counters to a promoted Heavy peer. No Tiberium activation claim.'}[n]
  out.append((n,good,bad,[b],note))
 return out

if __name__=='__main__':
 for num,fn,key in [(4,four,'line-infantry'),(5,five,'infantry-escort'),(6,six,'armor-targets')]:freeze(num,fn(),key)
