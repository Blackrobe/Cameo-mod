"""Specific job reviews on the first completed native cohort, with version-separated evidence."""
from decisionio import *
tags=['army-owner','army-lean-00','army-lean-01','army-lean-03','army-lean-04']
def peer_table():
 peers=['army_bazooka','td_gdi_rocketsoldier','td_nod_rocketsoldier','ra1_allies_rocketsoldier']
 rows=[]
 for n in peers:
  x=A[n];gun=x['Armament@PRIMARY']['Weapon'];w=W[gun]
  wh,=[h for h in vals(w,'Warhead')if isinstance(h,dict)and h.get('$')=='AreaDamage']
  assert int(w.get('Burst',1))==1 and int(wh.get('PercentageDenominator',10000))==10000 and wh.get('Heaviness','-1')=='-1'
  assert field(x,'FirepowerMultiplier@GlobalBuffs','Modifier')=='50'
  for target in ['td_nod_lighttank','td_gdi_battletank','td_nod_apacheattackhelicopter','td_gdi_orca','td_gdi_minigunner','td_nod_minigunner']:
   y=A[target];armor=field(y,'Armor','Type');hp=uint(field(y,'Health','HP'))
   damage=uint(wh['Damage']);vsf=uint(wh['Versus'][armor]);vsp=uint(wh['PercentageVersus'][armor])
   bp=(damage*int(wh['PercentageScale'])+100000)//200000
   # Compare nominal 50% flat and folded parts at direct impact before victim state and rounding.
   flat=damage*vsf/200;folded=hp*bp*vsp/2e6
   time=int(w['ReloadDelay'])
   rows.append(dict(actor_id=n,opponent=target,armor=field(x,'Armor','Type'),hp=field(x,'Health','HP'),speed=field(x,'Mobile','Speed'),cost=price(n),sight=field(x,'RevealsShroud','Range'),range=field(w,'Range'),reload=time,weapon=gun,opponent_armor=armor,opponent_hp=hp,flat=int(flat),folded_at_center=round(folded,2),center_per_tick=round((flat+folded)/time,2),per_tick_per_1000=round((flat+folded)/time*1000/price(n),2),flat_vs=vsf,pct_vs=vsp,pct_bp=bp,prerequisites=field(x,'Buildable','Prerequisites'),source=x['__source'],weapon_source=w.get('__source',''),scope='Standing, direct at center, continuous ideal fire, only common 50% outgoing. No rank, misses, victim modifiers, armor upgrades or production time. Do not infer results.'))
 strict(G/'army-rocket-peers.csv',encode(rows))
def owners():
 # Fixture parity under a wrong owner is a negative control only. It never certifies a faction.
 rows=[]
 for side in ('baseline','candidate'):
  old=lp.verify(R/'army-compare'/f'{side}-batch-00',R/f'army-{side}-plan',True)
  new=lp.native(R/'army-locked-compare'/side,R/f'locked-{side}-plan')
  for a,b in zip(old[:8],new):
   assert all(a[k]==b[k]for k in ['actor_id','opponent','role','gap','orientation','seed','count','enemy_count','dll_hash','rules_hash'])
   assert all(v==b[k] for k,v in a['result'].items())
   rows.append(dict(arm=side,actor_id=b['actor_id'],opponent=b['opponent'],round=b['round'],seed=b['seed'],orientation=b['orientation'],gap=b['gap'],same_result=True,raw_from='../harness/army-compare/'+side+'-batch-00/actor_receipts.json',raw_to=source(b),raw_sha256=b['raw_sha256'],scope='Exact full result including first damage, first losses, final HP and ticks for these rows only. Do not transfer faction credit.'))
 strict(G/'army-owner-control.csv',encode(rows))
def adjudicate(n):
 trial=select(tags,n,'army-01');old=select(tags,n,'base')
 assert [(x['opponent'],x['count'],x['enemy_count'],x['seed'])for x in trial]==[(x['opponent'],x['count'],x['enemy_count'],x['seed'])for x in old]
 comparable=['army-01/resolved.json','../foreman/army-01-native-proof.json','../foreman/lean-comparison.json']
 k={x['opponent']:x for x in trial}
 if n=='army_bazooka':
  assert len(trial)==6 and all(x['review']==('intended_met' if x['role']=='intended'else 'counter_met')for x in trial+old)
  v=draft(n,trial,old,['td_gdi_rocketsoldier','td_nod_rocketsoldier','ra1_allies_rocketsoldier'],comparable+['army-bazooka-tooltip/change.patch','army-bazooka-tooltip/receipt.json','native/army-rocket-peers.csv','native/army-owner-control.csv'])
  v.update(decision='retain',stage='combat_role_verified',technical_scope='Fresh, unsupported Bazooka at base stats and 440. Light and Battle Tanks, Apache and Orca, and rifle exposure. Tooltip correction only.',scope_verification='native_verified',integration='tooltip_patch_ready',reason='In both matched arms, all 16 tank and aircraft starts won and all eight rifle counters lost. Lowest winning army HP across arms 55.946%. Rifle counters retained at least 93.664%. Clean owners, legal purchase and direct and rear starts. Only the description changes for this unit. Later rounds share RNG with changed aircraft and are not identical repeats.',price_basis='Hold 440 provisionally. Army Barracks. 30k Flak and speed 50 with range 6910 against GDI 16k None, 42, 6500 at 450 and Nod 14k None, 48, 6028 at 390. Common sight 6500. A 13216 shot every 50 ticks vs 15800 or 16882 every 56 gives roughly 84% or 79% of their Heavy flat fire rate and 54% or 51% against Fighter, with higher fractional coefficients. Survival could still make it underpriced.',blocker='No blocker to tested combat role or tooltip. Final relative price awaits shared enemy trials of named peers.',retest='Join grouped TD GDI vs Nod light tank and rifles, TD Nod vs GDI Battle Tank and rifles, then corresponding air trials. Compare cost, first hit, time and surviving HP. Confirm actual opening and upgrade access.',risks='Twice the HP and Flak may overperform against splash or mixed fire. Same-seed later rounds can diverge. No endorsement of garrison, upgrades or faction win rate.',price_status='awaiting_matched_peers')
 elif n=='army_machinegunner':
  assert len(trial)==8 and all(x['wins']=='0'for x in trial if x['opponent'].endswith('tank'))
  v=draft(n,trial,old,['ra1_allies_machinegunner','td_gdi_humvee'],comparable+['native/army-full-00/pairs.csv','army-02/provenance.json','army-02/resolved.json'])
  v.update(decision='change',stage='first_candidate_rejected',technical_scope='Field gun, base rank only. Audit failed candidate and guard the garrison.',scope_verification='native_failure_verified',integration='isolated',reason='Base wins all eight tank trials but loses all eight rifle trials. 01 loses all eight tank trials but defeats just one of eight rifle screens at 10.487% HP and all four Nod Buggies. 02 tests faster retarget opportunities, infantry-only falloff and lower Scout efficiency. No support for promoting 01.',price_basis='Keep 560 for this A/B. Same cost as promoted Allied gunner and GDI Humvee. Army Barracks level two. Three vs sixteen GDI rifles is 1680 vs 1760. Compare the rifle role first.',blocker='Army 02 matched recheck pending.',retest='Require minimum HP and time per rifle and rocket orientation. Preserve anti-infantry vehicle and tank counters. Verify ground overlap, friendly fire, garrison and rank. Compare promoted Allied counterpart rather than silently buffing it.',risks='02 changes shot interval and localized infantry spill. Target reacquisition and friendly fire can differ in mixed combat. A 50% global firepower multiplier means 22800 nominal Flak is about 11400 before target defenses. No shot-by-shot overkill telemetry.',price_status='controlled')
 elif n in ('army_biplane','army_plane'):
  assert len(trial)==7 and sum(int(x['no_dmg_dealt'])for x in old if x['opponent'].endswith(('buggy','humvee','lighttank')))==12
  assert all(x['no_dmg_dealt']=='0'for x in trial if x['opponent'].endswith(('buggy','humvee','lighttank')))
  bi=n=='army_biplane'
  v=draft(n,trial,old,['army_plane'if bi else 'army_biplane','ra1_soviets_yakscoutplane','army_helicopter'],comparable+['native/army-owner-control.csv'])
  v.update(decision='change',stage='vehicle_acquisition_verified_combat_open',technical_scope='Aircraft acquire vehicle targets on AttackMove, without changing guns. Field jobs separately open.',scope_verification='native_partial',integration='isolated',reason=('With both native owners, zero damage in all twelve vehicle openings at baseline becomes twelve with damage. ' + ('Eight rifle games still time out. Scouts with AA win all eight at 68.949% HP or more. Rockets win six of eight. More value per short pass against normal infantry is justified.' if bi else 'Five rifle fights resolve before the cap and three time out. Aircraft win seven of eight against rockets despite being advertised as vulnerable to air defense. They also beat the tank without opposition. Avoid increasing napalm across the board.')),price_basis=('900 vs Plane at 1200 and hovering gunship at 1000. The slow twin-gun flyby has no bomb payload. Test primary delivery and keep its lower price as a control.' if bi else '1200 buys faster passes and four-bomb runs vs the 900 gun-only Biplane. Keep price stable while the anti-air and rifle contrast is measured.'),blocker='Mixed exposure unresolved. The two Scout controls shoot aircraft and cannot certify the ordinary light-vehicle job.',retest='Pair a light vehicle without AA with a genuine AA vehicle and rockets. Record damage per pass and remaining rifle health. Split ordnance from guns and check shared gunship and Yak consumers.',risks='Rifle controls lack return fire. A full-health timeout is not victory. The 1250 tick cap can hide slow re-engagement. Vehicle acquisition alone does not prove player-facing viability.',price_status='controlled')
 else:raise ValueError(n)
 return write_event(n,3,v,2)
if __name__=='__main__':
 peer_table();owners()
 for n in ('army_bazooka','army_machinegunner','army_biplane','army_plane'):adjudicate(n)
