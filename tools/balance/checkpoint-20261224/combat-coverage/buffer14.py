"""Native field roles only. Pack consumers must check exact patch hints and source versions."""
from wave3_buffer import *
from pathlib import Path
from terrain_watch import resolve_fields
import sys,json,hashlib
F=D.parent/'foreman'
def row(n,good,bad,other,note):return n,good,bad,other,note
T1='tkm_technicaltank';T2='corrino_combattank';T3='japan_igomediumtank';T4='ordos_combattank';T5='army_tank';T6='ra1_allies_tankdestroyer'
tanks=[T1,T2,T3,T4,T5,T6]
rifles=['cabal_cyborginfantry','cabal_devout','tkm_marine','tkm_sniper','corrino_lightinfantry','harkonnen_lightinfantry']
scouts=['atreides_sandbike','atreides_trike','japan_scoutcar','ra1_allies_ranger','td_gdi_humvee','ra1_allies_sheridanassaulttank']
special=['scrin_ravager','army_grunt','steelconsortium_clonetrooper','schwarzermond_lunarsoldier','schwarzermond_ubermensch','naxis_coneheadsknights']
tall=['scrin_annihilator_tripod','scrin_reaper_tripod','scrin_shock_trooper_blink_pack','corrino_sardaukar_javelin','ordos_lasertank','harkonnen_buzzsaw']
aa='ra1_allies_rifleinfantry';wt='ts_gdi_wolverine';hg='td_gdi_humvee';bn='td_nod_buggy';lb='ts_nod_lightinfantry';lg='ts_gdi_lightinfantry';ag='army_grunt';sn='tkm_sniper';li='tkm_rifleman';av='asianalliance_veteranarcher';sh='scrin_shock_trooper';sov='ra1_soviets_heavytank'
def spec(i):
 if i==14:
  return [row(n,[wt,NL,GT],[S1,G1 if n==T5 else B],[b],'Ordinary anti-vehicle role against Light, Medium and Heavy. Watch distance and effective damage against launcher infantry. Compare a second domestic or cross-pack armor peer. No inference for air or research.')for n,b in zip(tanks,[T3,T4,T2,T5,T6,T1])]
 if i==15:
  return [row(n,[GL,lb,B],[gun,GT],[b],'Infantry pressure against TD and TS lines and a Flak launcher. Base vs promoted Cyborg are separate mutually exclusive choices. Watch close loss and first hit. Command-supported cloak and tech benefits excluded.')for n,b in zip(rifles,[rifles[2],rifles[3],rifles[4],rifles[5],rifles[0],rifles[1]])]
 if i==16:
  return [row(n,[GN if n!=hg else aa,lg if n!='ra1_allies_ranger'else ag,B],[NL,S1],[b],'Early anti-personnel vehicle vs a three-way infantry spread. Look for armor or launcher leak. Cost of reconnaissance is separate. Sheridan is dual-purpose so Medium is a diagnostic peer.')for n,b in zip(scouts,[scouts[2],scouts[3],scouts[1],scouts[4],scouts[5],scouts[0]])]
 if i==17:
  return [row(n,[GL,lb,S1],[wt,hg],[b],'Infantry specialist or line pressure versus two lines and launcher. Observe hostile escort response separately. Ravager harvesting, sniper detection and late technologies not inferred from direct fighting.')for n,b in zip(special,[sn,rifles[4],rifles[2],rifles[0],rifles[1],rifles[3]])]
 if i==18:
  return [row(n,[GT,NL,T],[S1,B],[b],'Concentrated armor delivery, two genuine launcher exposures. Tripods can hit groups. Launchers are a diagnostic response for walkers. Anti-armor infantry need rifles as counters. Air, blink and structures require separate work.') if j in [0,1,4] else row(n,[GT,NL,T],[GL,lg],[b],'Specialist against three tank types. Two different rifle lines test infantry weakness. Blink ability, range, and AA need isolated checks.')for j,(n,b)in enumerate(zip(tall,[sov,'ts_gdi_titanmkii','ts_gdi_falconenforcer',av,dev,T1]))]
def check(num,write):
 sp=spec(num);root=D/f'wave3-{num:02}'
 planned=pack(num,sp,'peer-family',False)
 old=[(v['actor_id'],v['opponent'])for j in range(1,num)if (D/f'wave3-{j:02}/pairs.csv').exists()for v in readcsv(D/f'wave3-{j:02}/pairs.csv')]
 old+=[(v['who'],v['against'])for v in readcsv(F/'crosswalk1223/questions.csv')]
 seen={frozenset(x)for x in old}
 hits=[(t['actor_id'],t['opponent'])for t in planned if frozenset([t['actor_id'],t['opponent']])in seen]
 print('prior',hits)
 alerts=guard(sp)
 if not write:return
 assert not alerts and not hits and len(planned)==36
 ids={t[k]for t in planned for k in ['actor_id','opponent']}
 path=F/'routes1223/appearances.csv';sources=readcsv(path)
 evidence=[x for x in sources if x['id']in ids and x['own']=='1'and x['ordered']=='1']
 native=jload(F/'rules-reader/stock.json')
 actors={k.lower():v for k,v in native['rules'].items()}
 field=jload(F/'rules-reader/integration-03.json')
 current={k.lower():v for k,v in field['rules'].items()}
 excluded={'harkonnen_sardaukar_baron_elite','cabal_dissolver','cabal_rocketcyborg','corrino_sardaukar_sword','corrino_sardaukar_berserker','ixian_rockettrooper','ixian_twinrockettrooper'}
 assert not ids&excluded
 ledger=[]
 for n in sorted(ids):
  change=actors[n]!=current[n]
  assert not change or n==B,(n,'changed native')
  branch=[(tag,gun,death,req)for tag,gun,death,req in resolve_fields(n)]
  ledger.append(dict(actor=n,base_rules=hashlib.sha256(actors[n].encode()).hexdigest(),integration03_rules=hashlib.sha256(current[n].encode()).hexdigest(),required='stock. Bazooka tooltip differs only.'if change else'stock',branches=json.dumps(branch,separators=(',',':')),promotion_and_tech=r[n]['prerequisites'],cost=price(n),human=attrs(n)['human'],ai=attrs(n)['ai'],source=A[n]['__source']))
 del native,field
 root.mkdir(exist_ok=True)
 guard(sp,root);pack(num,sp,'peer-family',True)
 strict(root/'ordinary.csv',encode(evidence));strict(root/'activation.csv',encode(ledger))
 strict(root/'release.json',jsonb(dict(baseline='d9bca9e2fa09800d',exceptions='No CABAL auto-target, Hark Baron Elite, Corrino melee or Ixian Rocket Trooper. Bazooka tooltip text may differ, stock gameplay only. No grafted upgrades, grants or garrison orders. Keep raw native owner and order checks and reject stale templates.',prior_pairs=len(hits),matches=lp.hashfile(path),files={k:lp.hashfile(root/k)for k in ['pairs.csv','safety.csv','scope.json','ordinary.csv','activation.csv','matchup.csv','stances.csv','ids.txt']})))
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if arg.isnumeric():check(int(arg),'save'in sys.argv)
