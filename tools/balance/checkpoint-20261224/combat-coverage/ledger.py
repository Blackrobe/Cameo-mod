"""Make the role/counter ledger. Static estimates are routing hints and never count as matches."""
from common import *
import hashlib,io,math
from itertools import chain
SCRIN=D.parents[1]/'scrin-six-hours-20261223'/'handoff'
def readcsv(p):
 with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
scrindata={x['actor']:x for x in readcsv(SCRIN/'reference/roster.csv')}
score={'scrin_'+x['actor']for x in readcsv(SCRIN/'scorecard.csv')}
def many(xs):return '|'.join(dict.fromkeys(str(x)for x in xs if x))
def setof(text):return set(text.split())
def cells(s):
 s=str(s).split(',')[0].strip()
 if 'c'in s:
  x,y=s.split('c',1);return num(x)+num(y)/1024
 return num(s)/1024
def price(n):return int(num(field(A[n],'Valued','Cost')))
def kind(n):return A[n]['__kind']
def vs(a):return set(spl(a))
def allowed(obj,tags,default='Ground, Water'):
 return (not vs(obj.get('InvalidTargets',''))&tags and bool(vs(obj.get('ValidTargets',default))&tags) and 'Enemy'in vs(obj.get('ValidRelationships','Enemy, Neutral, Ally')))
def times(s):return max(1,num(s))
def readshot(w,tags,armor):
 d=W.get(w,{})
 if not allowed(d,tags):return 0
 total=0
 for wh in vals(d,'Warhead'):
  if not isinstance(wh,dict)or wh.get('$')in ('DamagesConcrete','AreaDamagePercentage') or not allowed(wh,tags): continue
  damage=num(wh.get('Damage',''))
  if damage<=0:continue
  mod=wh.get('Versus',{})
  if not isinstance(mod,dict):mod={}
  total+=damage*num(mod.get(armor,'100'))/100
 return total
profiles=[({'Ground','Infantry'},'Flak'),({'Ground','Infantry'},'None'),({'Ground','Vehicle','Tank'},'Medium'),({'Ground','Vehicle','Tank'},'Heavy'),({'Air','Aircraft','Helicopter'},'Helicopter'),({'Ground','Structure','Building','BaseBuilding'},'Wood'),({'Water','Ship'},'ShipHeavy')]
@lru_cache(maxsize=None)
def shots(n):
 return [max((readshot(w,t,ar) for w in weapons(n)),default=0) for t,ar in profiles]
direct=set(q)
extra={k:'suicide' for k in bodies if any('DemoTruck'in w or 'SuicideBomber'in w for w in weapons(k))}
extra.update({k:'indirect'for k in bodies if 'MissileSpawnerMasterCA'in traits(k)})
extra.update(dict(asianalliance_ksub='suicide',ra1_soviets_madtank='seismic',army_minelayer='mine',ra1_allies_minelayer='mine',ordos_saboteur='explosives',ra2_soviets_crazyivan='explosives',japan_waveforceartillery='projectile',zerg_lurker='burrow',tkm_flakbus='deployed',tsprobe='munition'))
econ={n for n in bodies if 'Harvester'in traits(n) or 'SlaveMinerSpawnerMaster'in traits(n)}|setof('wc2_orc_oil_tanker wc2_human_oil_tanker')
utility=setof('terran_medic forgotten_engineer ts_gdi_engineer ts_nod_engineer ra1_allies_raspy ts_nod_chameleonspy ra2_allies_ifv_repair cabal_radar_cruiser')
weaponscope=(direct|set(extra))&set(bodies)
fighters=weaponscope-econ-utility
def klass(n):
 if n in fighters:return 'combat'
 if n in econ:return 'economy'
 if n in bodies:return 'support'
 if kind(n)=='def':return 'defense'
 if kind(n)=='bld'or 'Building'in traits(n):return 'structure'
 return 'other'
role_overrides={
 'rifle':'td_gdi_minigunner td_nod_minigunner ra1_allies_rifleinfantry ra1_soviets_rifleinfantry ts_gdi_lightinfantry ts_nod_lightinfantry light_inf',
 'anti_infantry':'scrin_buzzers scrin_gun_walker scrin_shard_walker td_gdi_humvee td_gdi_humveemkii td_gdi_shotgunner td_nod_buggy td_nod_buggymkii ts_gdi_wolverine ts_gdi_wolverinemkii ra1_allies_ranger',
 'flame_assault':'scrin_corrupter td_nod_flametank td_nod_flametankmkii td_nod_flamethrower td_nod_blackhandflamer td_gdi_grenadier ts_gdi_discthrower',
 'anti_armor':'scrin_disintegrator scrin_shock_trooper scrin_devourer_tank ra1_allies_tankdestroyer',
 'heavy_assault':'scrin_annihilator_tripod scrin_reaper_tripod td_gdi_mammothtank td_gdi_mammothtankmkiii',
 'epic':'scrin_eradicator_hexapod ts_gdi_mammothmkii ts_gdi_kodiakcommandship',
 'tank':'td_gdi_battletank td_gdi_predatortank ra1_allies_mediumtank ts_gdi_titan ts_gdi_titanmkii',
 'light_armor':'td_nod_lighttank td_nod_lighttankmkii ra1_allies_lighttank',
 'raider':'scrin_ravager scrin_shock_trooper_blink_pack td_nod_reconbike',
 'rocket':'td_gdi_rocketsoldier td_nod_rocketsoldier ra1_allies_rocketsoldier trooper',
 'skirmisher':'scrin_seeker',
 'siege':'scrin_devastator_warship td_gdi_archerartillery td_nod_artillery td_nod_specterartillery ts_gdi_juggernaut ts_gdi_juggernautmkii',
 'flyby':'scrin_stormrider',
 'carrier':'scrin_planetary_assault_carrier',
 'superweapon':'scrin_mothership'}
override={a:b for b,o in role_overrides.items()for a in o.split()}
def job(n):
 if n in override:return override[n]
 g=klass(n);t=traits(n);c=kind(n)
 if g=='economy':return 'resource_collector'
 if g=='support':
  if 'Building'in t or 'Transforms'in t:return 'deployment'
  if any('MindControl'in s for s in t)or 'MindControl'in ''.join(weapons(n)):return 'control'
  if 'engineer'in n or 'Captures'in t:return 'capture'
  if re.search('repair|medic|mechanic|medivac|healer',n):return 'sustain'
  if 'Cargo'in t or 'Carryall'in t:return 'transport'
  return 'utility'
 if g not in ('combat','defense'):return 'upgrade'if c=='upg'else g
 if n in extra and extra[n]in ('mine','suicide','munition','seismic','explosives'):return extra[n]
 if any('CarrierMaster'in y for y in t):return 'carrier'
 f,u,m,h,aa,b,nav=shots(n);i=max(f,u);v=max(m,h);gr=max(i,v,b)
 if c=='nav':return 'naval'if 'submarine'not in n else 'submarine'
 if aa and not gr:return 'anti_air'
 if c=='air':
  if 'Bomber'==field(A[n],'Armor','Type')or 'bomber'in n:return 'bomber'
  return 'air_strike'if gr else 'special'
 if not gr:return 'special'
 if n.endswith(('sniper','marksman','sharpshooter')):return 'sniper'
 if re.search('flamer|flame|flammen|flamethrower',n):return 'flame_assault'
 if max((cells(field(W.get(w,{}),'Range'))for w in weapons(n)if quickhit(w)),default=0)>=9.5 and c!='inf' or any(k in n for k in ('howitzer','artillery','siegetank','catapult','mortar','trebuchet')):return 'siege'
 if c=='inf' and price(n)<=185 and i>=v and i>=b*0.75:return 'rifle'
 if c=='inf' and re.search('rocket|missile|bazooka|trooperat',n):return 'rocket'
 if i>=v*1.6 and i>=b*0.7:return 'anti_infantry'
 if v>=i*1.6 and v>=b*0.75:return 'anti_armor'
 if b>1.5*max(i,v):return 'siege'
 if c=='veh' and 'tank'in n:return 'light_armor' if field(A[n],'Armor','Type')in ('Light','Medium','Scout')else 'tank'
 if c=='inf':return 'assault'
 return 'skirmisher'

def arena(n):
 if n not in fighters:return 'none'
 if kind(n)=='nav':return 'naval'
 if (n in extra and extra[n] not in ('projectile',))or job(n)in ('carrier','superweapon','special')or (kind(n)=='air')!=('Aircraft'in traits(n)) or not price(n):return 'scenario'
 if kind(n) in ('inf','veh','air') and any(shots(n)):return 'direct'
 return 'scenario'
def identifiers(s):return [x for x in s.split() if x in eligible]
rifles='td_gdi_minigunner td_nod_minigunner ra1_allies_rifleinfantry'
tanks='td_nod_lighttank td_gdi_battletank ra1_allies_mediumtank'
killers='td_gdi_rocketsoldier td_nod_rocketsoldier scrin_disintegrator ra1_allies_tankdestroyer'
infkill='td_gdi_humvee td_nod_buggy scrin_gun_walker td_nod_flamethrower'
helicopters='td_nod_apacheattackhelicopter td_gdi_orca ra1_allies_longbow'
flak='ra1_allies_heavyaatank td_gdi_rocketsoldier td_nod_rocketsoldier scrin_seeker'
bases='td_gdi_barracks td_gdi_guardtower'
light='td_gdi_humvee td_nod_buggy scrin_seeker'
rockets='td_gdi_rocketsoldier td_nod_rocketsoldier'
routes={
 'rifle':(rockets,infkill),'anti_infantry':(rifles,tanks),'flame_assault':(rifles,tanks),'anti_armor':(tanks,rifles),'rocket':(tanks,rifles),'light_armor':(light,killers),'tank':(light,killers),'heavy_assault':(tanks,helicopters),'skirmisher':(light,tanks),'raider':(rifles,tanks),'sniper':(rockets,light),'air_strike':(tanks,flak),'flyby':(light,flak),'anti_air':(helicopters,tanks),'bomber':(tanks,flak),'assault':(rifles,infkill),'siege':(bases,light),'carrier':(tanks,flak),'epic':(tanks,killers)}
@lru_cache(maxsize=None)
def factions(n):
 regular=base.get(n,set())
 return sorted(opt.get(n,set())|regular,key=lambda f:(not (n.startswith(f+'_')or f in A[n]['__source'].lower()),f not in regular,f))
def disjoint(n,k):return n!=k and not (set(factions(k))&set(factions(n)))
jobs={n:job(n) for n in eligible}
arenas={n:arena(n)for n in eligible}
def comparable(n,k):return abs(math.log(max(price(k),1)/max(price(n),1)))
def peers(n):
 if klass(n)not in ('combat','defense','economy'):return []
 options=[k for k in groups[(jobs[n],kind(n))] if disjoint(n,k)and price(k)and arenas[k]==arenas[n]]
 return sorted(options,key=lambda k:(comparable(n,k),k))[:3]
groups=collections.defaultdict(list)
for n in eligible:groups[(jobs[n],kind(n))].append(n)
def match(n):
 if klass(n)not in ('combat','defense'):return [],[]
 role=jobs[n]
 yes,no=routes.get(role,('',''))
 if role=='anti_armor' and kind(n)=='veh':no=helicopters if not shots(n)[4] else killers
 if role=='rocket'and shots(n)[4]and not any(shots(n)[2:4]):yes=helicopters
 if role=='siege' and kind(n)=='air':no=flak
 if role=='raider'and n=='scrin_shock_trooper_blink_pack':yes=tanks;no=rifles
 if n=='scrin_seeker':yes=helicopters
 def could_hit(t,k):
  f,u,v,h,air,b,water=shots(t)
  return {'inf':f if field(A[k],'Armor','Type')=='Flak'else u,'veh':h if field(A[k],'Armor','Type')=='Heavy'else v,'air':air,'nav':water,'bld':b,'def':b}.get(kind(k),0)>0
 intended=[x for x in identifiers(yes)if disjoint(n,x) and could_hit(n,x)][:2]
 counters=[x for x in identifiers(no)if disjoint(n,x) and could_hit(x,n)and x not in intended][:2]
 return intended,counters
def make(n):
 d=A[n];t=traits(n);c=kind(n);g=klass(n);profile=shots(n)
 target,counter=match(n)
 wpmany=many(weapons(n));risk=[];evidence='';status='unmeasured'
 if g=='combat':
  if n.startswith('scrin_'):
   evidence='scrin-six-hours/scorecard'if n in score else 'scrin-six-hours/scenario'
   status='scripted_prior'
  risk+=['role_review'if n not in override else 'verify_role']
  if not target:risk.append('set_target')
  if not counter:risk.append('set_counter')
  if not peers(n):risk.append('peer_review')
  risk+=['direct_and_adverse'if arenas[n]=='direct'else 'scenario','full_match']
 else:risk=[{'defense':'powered_and_outage','structure':'structure_review','support':'support_scenario','other':'tech_review','economy':'economic_review'}.get(g)]
 if n not in base:risk.append('lobby_mode')
 forms=[k for k in sorted(t) if k.startswith(('Attack','CarrierMaster','MissileSpawner','Minelayer','GrantConditionOnDeploy','MindControl','Cloak','AmmoPool','Cargo','Transforms','Harvester','AutoTarget','Production','DetectCloaked','Aircraft','Mobile','Building','Turreted','Infector','ReloadAmmoPool','Slug','GainsExperience','ResourceCollector','Slaved','Captures','AirstrikePower','IonCannonPower')) and k!='AttackMove']
 modes='direct'if n in direct else ''
 if n in direct and not any(quickhit(w)for w in weapons(n)):modes='carrier'
 if n in extra:modes=extra[n]
 if n in utility and modes:modes+='-utility'
 if n in econ and modes:modes+='-economy'
 return dict(actor_id=n,factions=many(factions(n)),kind=c,acquisition='regular'if n in base else 'option',queue=many(spl(field(d,'Buildable','Queue'))),prerequisites=many(spl(field(d,'Buildable','Prerequisites'))),**{'class':g},job=jobs[n],cost=price(n),hp=int(num(field(d,'Health','HP'))),armor=field(d,'Armor','Type'),speed=int(num(field(d,'Mobile','Speed')or field(d,'Aircraft','Speed'))),range=f"{max((cells(field(W.get(w,{}),'Range')) for w in weapons(n)),default=0):.3f}".rstrip('0').rstrip('.'),weapons=wpmany,traits=many(forms),peers=many(peers(n)),evidence=evidence,gaps=many(risk),status=status,source=d['__source'],intended_targets=many(target),counters=many(counter),arena=arenas[n],attack=modes,role_basis='named' if n in override else 'inferred',regular_factions=many(sorted(base.get(n,set()))),description=field(d,'Buildable','Description'),build_limit=field(d,'Buildable','BuildLimit'),production_type=field(d,'Buildable','BuildAtProductionType'),weaponsource=many(W.get(w,{}).get('__source')for w in weapons(n)),assignment='mobile'if n in fighters else g)
def encode(rows):
 s=io.StringIO(newline='');f=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n');f.writeheader();f.writerows(rows);return s.getvalue().encode('utf-8')
def save(p,data):
 tmp=p.with_suffix(p.suffix+'.part');tmp.write_bytes(data);os.replace(tmp,p)
if __name__=='__main__':
 data=[make(n)for n in eligible]
 assert len(data)==len(set(eligible))
 for d in data:
  for key in ('peers','counters','intended_targets'):
   for other in filter(None,d[key].split('|')):assert other in jobs and other!=d['actor_id']
 raw=encode(data)
 print(len(data),hashlib.sha256(raw).hexdigest())
 print('class',collections.Counter(d['class']for d in data))
 print('combat',collections.Counter((d['acquisition'],d['arena'])for d in data if d['class']=='combat'))
 print('excluded',sorted(weaponscope-fighters));print('added',sorted(fighters-direct))
 print('roles', collections.Counter(jobs[n] for n in fighters))
 print('scrin',sum(1 for n in fighters if n.startswith('scrin_')))
 save(D/'actors.csv',raw)
