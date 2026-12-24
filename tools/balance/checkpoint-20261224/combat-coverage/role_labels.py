"""Intent is independent of tested and verified scope. No changes to decision state."""
jobs_by_role={
'tank':'asianalliance_ptnk naxis_imperialturbotank schwarzermond_laserbeetle schwarzermond_lunarpanzer schwarzermond_lunartiger ra1_allies_lighttank ra1_soviets_heavytank ra1_soviets_hammertank japan_igomediumtank japan_shrineminitank ordos_combattank naxis_maus naxis_tiger tkm_abrams tkm_t72m',
'anti_armor':'asianalliance_plasmatrooper forgotten_warriortank futuretech_cannondroid protoss_atreus terran_marauder cabal_cyborgreaper cabal_heavyreaper asianalliance_veteranarcher cabal_dissolver corrino_sardaukar_laser forgotten_tankkiller harkonnen_buzzsaw naxis_panzerfausttrooper naxis_panzerschreck',
'heavy_assault':'cabal_avatar cabal_manticore cabal_widow',
'anti_air':'ra1_allies_heavyaatank td_gdi_boxer',
'anti_infantry':'asianalliance_quasar japan_scoutcar tkm_technical'}
roles={n:j for j,ids in jobs_by_role.items()for n in ids.split()}
def align(x):
 n=x['actor_id']
 x['prior_job']=x['job'];x['prior_intended_targets']=x['intended_targets'];x['prior_counters']=x['counters']
 x['role_review_note']=''
 if not x['decision_record'] and n not in roles:return x
 good=x['intended_targets'].split('|')if x['intended_targets']else []
 bad=x['counters'].split('|')if x['counters']else []
 notes=[]
 if n in roles:
  x['job']=roles[n]
  notes.append('Declared primary role. See effective player description for secondary duties.')
 if n in ('td_gdi_boxer','ra1_allies_heavyaatank'):
  good=['ts_gdi_orcafighter'if n=='td_gdi_boxer'else 'td_gdi_orca']
  notes.append('Aircraft objective. Ground rifle trials are off-role. Isolate aircraft ejection products.')
 if n in ('tkm_rocketeer','army_lunar_buggy','td_nod_reconbike'):
  good=[k for k in good if k!='ts_gdi_orcafighter']
  notes.append('Aircraft are a capability check only. Vehicle pressure is the declared job.')
 if n in ('corrino_sardaukar_sword','corrino_sardaukar_berserker'):
  good+=['army_grunt','japan_tankbuster']
  bad=[k for k in bad if k!='japan_tankbuster']
  notes.append('Tankbuster is infantry prey. Keep the Wolverine vehicle leak and ranged Dragunov response separate.')
 if n=='scrin_disintegrator':
  good+=['ts_nod_powerplant','td_gdi_weaponsfactory']
  notes.append('Building objectives require explicit structure orders. Compare screen separately.')
 if n=='cabal_cyborgreaper':
  notes.append('Vehicle and air missiles. Rifle line is a web-control diagnostic, no automatic counter claim.')
  bad=[k for k in bad if k!='td_gdi_minigunner']
 if n=='ra1_soviets_heavytank':
  notes.append('Anti-vehicle. Battle Tank peer parity open. Javelin timeouts are unresolved.')
 if n=='harkonnen_sardaukar':notes.append('Ground anti-vehicle reviewed. AA remains open.')
 if n=='scrin_ravager':
  good+=['td_gdi_tiberiumharvester']
  notes.append('Moving loaded harvesters require separate raid evidence.')
 if n in ('ra1_allies_ranger','td_gdi_humvee','japan_scoutcar','atreides_trike','atreides_sandbike'):
  notes.append('Rocket infantry is a mutual threat, separate from ordinary rifle targets and armor counters.')
 if notes:
  x['role_review_note']=' '.join(notes)+' Target lists express intended probes only. Decision and holds are separate.'
  x['intended_targets']='|'.join(dict.fromkeys(good));x['counters']='|'.join(dict.fromkeys(bad))
  assert not set(good)&set(bad)
 return x
