"""First explicit acceptance routes. These predictions are not outcome evidence."""
from reference import *
import functools
project=D.parent
def mult(x,y):
 a,b=price(x),price(y)
 result=[]
 if min(a,b)<=0:return None
 for na in range(1,min(16,limit(x))+1):
  for nb in range(1,min(16,limit(y))+1):
   p,q=na*a,nb*b
   if 20*abs(p-q)<=min(p,q):
    aim=max(max(a,b),min(3000,16*min(a,b)))
    result.append((abs(aim-p)+abs(aim-q),abs(p-q),na+nb,na,nb))
 return min(result)[-2:] if result else None
def targets(n):
 if kind(n)=='air':return {'Air',field(A[n],'Armor','Type')}
 return vs(field(A[n],'Targetable','TargetTypes'))
def basic(x):
 req=x.get('RequiresCondition','')
 req=re.sub(r'!\s*[A-Za-z_][\w-]*','',req)
 return x.get('Name','primary').lower()not in ('garrisoned','dummy','superweapon','deployed','bunker','secondaryfire') and not re.search(r'(?<![!\w])(?:rank|ifv|deployed|veteran|heroic|elite|[a-z0-9_]+_upgrade|upgraded)[\w-]*',req,re.I) and not x.get('RequiresCondition','').startswith('upgrade')
@functools.lru_cache(maxsize=None)
def harms(x,y):
 tags=targets(y);ar=field(A[y],'Armor','Type')
 return list(dict.fromkeys(a['Weapon']for a in arms(x)if basic(a)and allowed(a,tags,', '.join(tags))and readshot(a['Weapon'],tags,ar)>0))
def unique(s):return list(dict.fromkeys(s))
def matchrow(a,b,claim,basis,tier,category):
 if a==b or not disjoint(a,b)or not fits(a)or not fits(b):return
 if not (mult(a,b)and (harms(b,a)if claim=='counter'else harms(a,b))):return
 na,nb=mult(a,b);pa,pb=na*price(a),nb*price(b)
 return dict(actor_id=a,opponent=b,role=claim,category=category,case=tier,prediction=basis,subject_count=na,opponent_count=nb,subject_spend=pa,opponent_spend=pb,gap_pct=round(100*abs(pa-pb)/min(pa,pb),2),subject_cap=limit(a)if limit(a)<999 else '',opponent_cap=limit(b)if limit(b)<999 else '',subject_queue=field(A[a],'Buildable','Queue'),opponent_queue=field(A[b],'Buildable','Queue'),subject_hit=many(harms(a,b)),opponent_hit=many(harms(b,a)),basis=labels[a]['description_ref'])
def pick(a,candidates,claim,basis,tier,cat,howmany=1):
 out=[];f=set()
 for b in candidates.split():
  if not b in eligible or factions(b)[0]in f:continue
  w=matchrow(a,b,claim,basis,tier,cat)
  if w:
   out.append(w);f.add(factions(b)[0])
   if len(out)>=howmany:break
 return out
H='td_gdi_battletank td_nod_lighttank ra1_allies_mediumtank ts_gdi_titan td_gdi_predatortank'
M='td_nod_lighttank ra1_allies_mediumtank ts_gdi_titan td_gdi_battletank'
F='td_gdi_minigunner td_nod_minigunner ts_gdi_lightinfantry ra1_allies_rifleinfantry'
I='td_gdi_rocketsoldier td_nod_rocketsoldier ra1_allies_rocketsoldier ts_nod_rocketinfantry'
A1='td_nod_apacheattackhelicopter td_gdi_orca ra1_allies_longbow ts_gdi_orcafighter'
C='td_gdi_humvee td_nod_buggy ts_gdi_wolverine scrin_gun_walker ra1_allies_ranger'
B='td_gdi_barracks td_nod_handofnod'
B2='td_gdi_weaponsfactory td_nod_airstrip'
AA='ra1_allies_heavyaatank scrin_seeker td_gdi_rocketsoldier td_nod_rocketsoldier'
def route_main():
 out=[];siege=[]
 def choose(a,cand,role,pred,cat,amount=1):
  out.extend(pick(a,cand,role,pred,'ordinary',cat,amount))
 for a in sorted(waveD):
  j=jobs[a];text=desc(a).lower()
  if j=='rocket'and a not in ('army_bazooka','schwarzermond_lunarrocket','steelconsortium_quantummissiletrooper'):
   choose(a,M,'intended','Defeat a medium-armored vehicle before rifle screening','rocket_medium')
   choose(a,H,'intended','Defeat a heavy-armored vehicle at equal credits','rocket_heavy')
   choose(a,F,'counter','Affordable rifles should punish unsupported rockets','rifle_screen')
   if re.search('aircraft|anti-air',text):choose(a,A1,'intended','Verify advertised AA separately','anti_air')
  if j=='rifle' and price(a)<=160:
   choose(a,I,'intended','Rifle screen beats exposed anti-tank infantry','rifle_screen')
   choose(a,C,'counter','A dedicated anti-personnel escort defeats exposed rifles','anti_personnel')
  if a in setof('ra1_allies_heavyaatank harkonnen_adp terran_valkyrie zerg_devourer'):
   choose(a,A1,'intended','Intercept airborne attackers independently of ground DPS','anti_air',2)
   choose(a,AA if kind(a)=='air' else H,'counter','Avoid the counter class when unsupported','counter')
  if a in setof('td_nod_buggy td_gdi_humvee ra1_allies_ranger ts_gdi_wolverine ts_gdi_wolverinemkii scrin_gun_walker scrin_shard_walker td_nod_flametank td_nod_flametankmkii scrin_corrupter forgotten_flametank asianalliance_flametank harkonnen_flametank tkm_rifleman') and j!='rifle':
   choose(a,F,'intended','Clear flak-armored rifles despite the adverse opening','anti_personnel',2)
   choose(a,I,'intended','Measure unarmored rocket infantry separately from Flak','anti_personnel_none')
   choose(a,H,'counter','Battle armor must stop an unsupported infantry hunter','armor_counter')
  if j=='siege' and re.search('building|structure|bombard',text)and not re.search('deploy|cloak|stealth|decoy|deviat',text) and not limit(a)==1:
   for b,cat in [(B,'wood'),(B2,'concrete')]:
    siege.extend(pick(a,b,'intended','Kill the fixed target quickly. Compare first hit, TTK and net HP lost to the same target by a peer. A win alone is insufficient.','objective',cat))
   choose(a,A1 if kind(a)!='air'else AA,'counter','Intercept an unescorted slow bombardment unit','intercept')
 for a,pri,negative,role in [
   ('futuretech_futuretank',H,A1,'single_ground_epic'),('japan_exorcistoitank',H,'','single_all_round_epic'),('ra1_soviets_volkov',H,A1,'single_cyborg'),('tkm_t30',H,A1,'single_armor')]:
  choose(a,pri,'intended','One legal purchase against comparable vehicle spend',role,2)
  if negative:choose(a,negative,'counter','Aircraft challenge the unescorted ground unit',role)
  else:choose(a,A1,'intended','All-round epic also needs an air test',role)
  choose(a,'td_gdi_mammothtankmkiii ts_gdi_mammothmkii scrin_reaper_tripod ra1_allies_tigerheavytank','peer','Compare armored pressure at the same spend','single_peer')
 def uniq(out):return list({(v['actor_id'],v['opponent'],v['role']):v for v in out}.values())
 return uniq(out),uniq(siege)
if __name__=='__main__':
 for suffix,rows in zip(('revised','siege'),route_main()):
  p=D/('wave1-'+suffix+'.csv')
  print(suffix,len(rows),len({x['actor_id'] for x in rows}),collections.Counter(x['category']for x in rows))
  print([(x['actor_id'],x['opponent'],x['role'],x['subject_count'],x['opponent_count'])for x in rows if x['actor_id']in waveD-covered])
  assert all(x['gap_pct']<=5 and x['subject_count']<=limit(x['actor_id']) and x['opponent_count']<=limit(x['opponent']) for x in rows)
  save(p,encode(rows))
  save(p.with_suffix('.ids'),('\n'.join(sorted({x['actor_id']for x in rows}))+'\n').encode())
