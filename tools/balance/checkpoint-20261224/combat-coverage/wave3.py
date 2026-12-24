"""Curated stock role packs, checked against actor and opponent's real stance, weapon and spend."""
from decisionio import *
from mobile_changes import casefile
from role_pairs import matchrow,harms,targets
from stance_audit import attrs,r
from ledger import encode
from price_second import B,C,R2,F2,U,K,Y,S1,T,L,O,GT,GL,G1,N1,I,Q,J,H,CR,LC
from functools import lru_cache
NL='td_nod_lighttank';GN='td_nod_minigunner';GM='td_gdi_mammothtank';GH='td_gdi_humvee';NB='td_nod_buggy';GO='td_gdi_orca';TL='ts_nod_lightinfantry'
shock='scrin_shock_trooper';dis='scrin_disintegrator';dev='scrin_devourer_tank';gun='scrin_gun_walker';shard='scrin_shard_walker';buzz='scrin_buzzers';rpg='ra1_soviets_rocketsoldier';cb='corrino_sardaukar_bazooka';sch='schwarzermond_lunarrocket'
ban={x['actor_id']for f in ['product-terrain-paths','product-tint-paths']for x in readcsv(D/'hazards'/(f+'.csv'))}
def priority(n):
 a=A[n];st=attrs(n)['ai']
 assert st in ('AttackAnything','Defend')and n not in ban and not field(a,'AutoTarget','RequiresCondition'),(n,st,n in ban)
 assert 'AttackMove'in traits(n) and 'AutoTarget'in traits(n)and n in fighters and not field(a,'Cargo','InitialUnits'),(n,'traits')
 def pos(k,v):
  if k.split('@')[0]!='AutoTargetPriority' or not isinstance(v,dict):return False
  cond=v.get('RequiresCondition','')
  return not cond or (st=='AttackAnything'and cond in ('stance-attackanything || assault-move','stance-attackanything')) or (st=='Defend'and cond in ('!stance-attackanything && !assault-move','!stance-attackanything'))
 return [(k,v)for k,v in a.items()if pos(k,v)]
def lock(n,b):
 tags=targets(b)
 ids=[k for k,v in priority(n)if set(spl(v.get('ValidTargets','')))&tags and not set(spl(v.get('InvalidTargets','')))&tags]
 return ids if harms(n,b)else []
def pack(num,spec,focus,freeze=False):
 folder=D/f'wave3-{num:02}'
 rows=[];stances=[];scope=[];seen=set();fail=[];players=set()
 for n,good,bad,other,note in spec:
  for role,grp in [('intended',good),('counter',bad),('peer',other)]:
   for b in grp:
    pair=frozenset({n,b});assert len(pair)==2 and pair not in seen,(n,b)
    seen.add(pair)
    try:
     c=matchrow(n,b,role,note,'both_ai',focus);assert c,(n,b,'cost or damage')
     aa,bb=attrs(n)['ai'],attrs(b)['ai'];assert aa=='AttackAnything'and bb=='AttackAnything',(aa,bb)
     am=lock(n,b);bm=lock(b,n)
     assert am or role=='counter',(n,b,'no positive acquisition',am,bm)
     assert bm or role=='intended'and kind(b)=='air',(n,b,'no counter acquisition',am,bm)
    except AssertionError as ex:
     fail.append((n,b,role,str(ex)));continue
    players.update([sorted(fits(n))[0],sorted(fits(b))[0]])
    rows.append(c)
    stances.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance=aa,opponent_stance=bb,baseline='native_order_primary',rounds='',control_sha256='',control_seed='',subject_spend=c['subject_spend'],opponent_spend=c['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
    scope.append(dict(actor_id=n,opponent=b,role=role,actor_gate=r[n]['prerequisites'],opponent_gate=r[b]['prerequisites'],subject_auto=many(am),opponent_auto=many(bm),subject_weapons=c['subject_hit'],opponent_weapons=c['opponent_hit'],subject_price=price(n),opponent_price=price(b),peer_reference=many(other),question=note,source=r[n]['source'],opponent_source=r[b]['source']))
 print(num,len(rows),'pairs',len(players),'owners',fail[:15])
 if not freeze:return rows
 assert not fail and len(rows)==36 and len(players)<=24
 folder.mkdir(exist_ok=True)
 casefile(folder,rows)
 strict(folder/'stances.csv',encode(stances));strict(folder/'matchup.csv',encode(scope))
 strict(folder/'scope.json',jsonb(dict(files={k:lp.hashfile(folder/k)for k in ['pairs.csv','stances.csv','ids.txt','matchup.csv']},focus=focus,actors=len(spec),pairs=len(rows),roles=dict(collections.Counter(c['role']for c in rows)),baseline='d9bca9e2fa09800d',orders='Both stock AI initial stances. Real faction, HoldFire at placement, assert both getters on release, order attack move once and verify health, clean exit and recorded HP. No pilots, triggers, support powers, authority to launch or broad balance claim.',limits='Static auto acquisition checks for supplied stock masks and legal weapon targets. Observe first impact, contact, actual sight, trait gates, survivors and mixed acquisition separately. Equal spend within five percent on the cheaper side. Comparison groups need the same actual spend and number of opponents to be identical.')))
def first(freeze):
 items=[
 (cb,[GT,T,O],[GL,L],['naxis_antitankcannon'],'Heavy Sardaukar versus two tank packs, fighter and rifles. Compare same-price Naxis anti-tank cannon directly, plus Corrino laser sibling on joint objectives.'),
 (rpg,[GT,T,O],[GL,L],[B],'Soviet base launcher before doctrine replacement. Compare same-price Army Bazooka.'),
 (sch,[GT,T,O],[GL,L],[U],'Test the corrosion launcher and the competing inherited rifle tooltip. Rank and tooltip remain separate.'),
 ('trooper',[GT,T,O],[GL,L],[S1],'Dune common queue option. Check stock AA and armor versus the same-price TS launcher. Confirm normal availability separately.'),
 (shock,[GT,T,NL],[GL,L],[],'Scrin Stasis anti-armor specialist. Verify Medium and Heavy contacts and exposure to two rifle families. Compare with equal-price Japan Tankbuster and specialist cohorts on matching targets.'),
 (dis,[GT,T,NL],[GL,L],[],'Scrin close anti-armor specialist. Watch loss on approach, counters and contact after switching targets. Building job independent.'),
 (R2,[GM],[],[],'Observe anti-materiel heavy alpha versus high HP, tier and exchange. Grouped first hits do not establish individual shot damage.'),
 (S1,[NL],[],[],'Second armor class for the 300-credit anti-armor control. Keep hard rifle counters and aircraft evidence separate.')]
 return pack(1,items,'launcher-and-armor',freeze)
WL='ts_gdi_wolverine';RR='ra1_allies_reconranger';AM='army_lunar_buggy';Bike='td_nod_reconbike';Cycle='ts_nod_attackcycle';PB='ts_gdi_pitbull';FL='forgotten_m113adats'
def second(freeze):
 items=[
 (AM,[T,WL,O],[S1,G1],[Bike],'Light rocket scout. Compare same-gun Recon Bike speed, survivability and three shared objectives. Test ground fire and both launcher answers.'),
 (Bike,[T,WL,O],[S1,G1],[Cycle],'Recon and air denial before chemical promotion. Compare Lunar Buggy directly in its row. Check two launcher counters.'),
 (PB,[GT,NL,GO],[GL,S1],[Y],'Dual-use scout. Check both armor types and air. Rifle exposure is named, launcher is independent. Same-price AS42 is a direct peer.'),
 (Cycle,[GT,NL,WL],[GL,GO],[PB],'Raiding and exposed light armor. Actual stock launcher includes Air despite the aircraft weakness text. Test fighter response as a claim.'),
 (FL,[WL,RR,GO,O],[S1,G1],[],'ADATS stock. Test two light vehicles and both airframes, then independent launcher responses. Keep the dedicated AA shot separate from the ground missile.'),
 (Y,[GT,NL,GO],[GL,S1],[Cycle],'AS42 price control. Compare Pitbull on three identical objectives at the same price, then check infantry and independent launchers against the light chassis.')]
 return pack(2,items,'rocket-scout',freeze)
def third(freeze):
 items=[
 (gun,[GL,L,O],[GT,NL],['cabal_mantis'],'Anti-personnel and AA walker. Test two distinct rifles, air denial and tank weakness, then a 500-credit support vehicle.'),
 (shard,[GL,L,O],[GT,NL],['latinsyndicate_raiderbuggy'],'Heavier anti-personnel and AA walker. Test the same five objectives and a dual-weapon light peer.'),
 ('cabal_mantis',[GL,L,RR],[GT,GO],['ts_gdi_wolverine'],'Frontal beam intercept and light-armor job. Aircraft weakness and heavy armor are separate. Compare a line walker near the same price.'),
 ('latinsyndicate_raiderbuggy',[GL,L,RR],[GT,S1],['ts_gdi_wolverine'],'Promoted machine-gun and rocket vehicle. Validate the two real field weapons with rifles, light armor, heavier armor and anti-vehicle response.'),
 ('eden_scout',[GL,L,GN],[GT,NL],['plymouth_scout'],'Scout with machine gun. Match three rifle anchors and two armor classes before the shared chassis comparison.'),
 ('plymouth_scout',[GL,L,GN],[GT,NL],['atreides_trike'],'Scout with machine gun. Compare equal objectives across both Outpost houses. Review the 50-credit difference after timing, remaining health and scout utility.')]
 return pack(3,items,'escort-and-scout',freeze)
if __name__=='__main__':
 for f in [first,second,third]:f('write'in sys.argv)
