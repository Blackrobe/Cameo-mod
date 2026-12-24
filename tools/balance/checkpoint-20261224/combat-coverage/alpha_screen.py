"""Separate single-hit diagnostics from equal-budget combat evidence. No game runner."""
from price_second import *
from ledger import encode
def report():
 shooter=R2
 wname='ra1_soviets_dragunovantimaterialsniper_dragunovsniper'
 arm=W[wname];hit=arm['Warhead@CannonAP_Heavy']
 assert int(hit['Damage'])==207030 and hit['PercentageScale']=='0'and arm['Range']=='5804' and arm['ReloadDelay']=='85'
 extras=[v for k,v in arm.items()if k.startswith('Warhead')and isinstance(v,dict) and v.get('$')=='AreaDamagePercentage']
 assert len(extras)==5 and all(v['PercentageDenominator']=='2500' and v['Damage']=='103'for v in extras)
 mod=int(field(A[shooter],'FirepowerMultiplier@GlobalBuffs','Modifier'));assert mod==50
 rows=[]
 for n in [O,T,GT,'td_gdi_mammothtank','ts_gdi_tiberiumharvester','td_gdi_tiberiumharvester',L,'ts_gdi_powerplant']:
  a=A[n];armor=field(a,'Armor','Type')
  assert not field(a,'Armor@Secondary','Type')
  hp=int(field(a,'Health','HP'));dmg=int(hit['Damage'])*mod*int(hit['Versus'][armor])/10000
  pct=sum(int(v['Damage'])/int(v['PercentageDenominator'])*int(v['Versus'][armor])*mod/100 for v in extras)
  rows.append(dict(shooter=shooter,target=n,shooter_count=1,target_count=1,shooter_price=price(shooter),target_price=price(n),armor=armor,hp=hp,weapon=wname,raw_flat=hit['Damage'],raw_versus=hit['Versus'][armor],global_modifier=mod,flat_center_proxy=dmg,flat_over_hp=round(dmg/hp,4),sum_extra_center_pct_proxy=round(pct,4),flat_exceeds_hp=dmg>=hp,source=a['__source'],scope='Single-shot hypothesis only. Unpriced, excluded from equal-budget role and pricing.'))
 root=D/'price-03'
 strict(root/'single-exposure.csv',encode(rows))
 print([(x['target'],round(x['flat_over_hp'],2))for x in rows])
 strict(root/'single-exposure.md',("""# Dragunov single-hit diagnostic

The group opening against a TS Orca Fighter has five shots available. First damage and elimination on the same tick cannot identify individual hits. In the resolved base sniper, the central flat component is 207030, the always-on firepower modifier is 50%, and the Helicopter coefficient is 78%. That gives 80741.7 before position, integer rounding, target effects or additional components, against 62500 HP. Five distinct percentage components read 103 over 2500 each before their separate versus coefficients. The estimate is a warning, never an observed kill.

Use one isolated stock shooter, correct owner and Conscription availability. Put one stock target at four cells, both orientations. Place air at real cruising altitude. Keep HoldFire through verified full health. Give only the shooter an explicit visible attack and record time, host health and target health at first shot and impact. Prevent a second shot with a bounded observation interval shorter than 85 ticks from first discharge. Require no second discharge, other damage or surviving products before the next round. No shooters in adjacent lanes. Misses, target movement and out-of-range are separate. Repeat against the moving target before inferring pressure. Use a stationary high-HP ground target as the nonlethal control. Check harm to same-armor harvesters without granting economic balance credit.

Treat every row as a mechanics probe with unequal spend. Combat evidence requires separate near-equal groups, upgraded branches checked separately and an infantry answer. Keep the five-shooter fighter outcome, single-impact controls and mixed screens separate. Wave3-01's 5460 versus 5480 Mammoth row is the grouped high-HP control.
""").encode())
if __name__=='__main__':report()
