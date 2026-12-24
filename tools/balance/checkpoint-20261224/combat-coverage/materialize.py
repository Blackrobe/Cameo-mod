"""Materialize the sole current roster. Activities and unit decisions are separate."""
from role_pairs import *
from verify_decisions import rel,hashfile,recordtime
from datetime import datetime,timezone
from pathlib import Path
import itertools,json
p=D.parent/'harness/actors-d3b167a46a47.csv'
assert hashfile(p)=='d3b167a46a474cc753266903e82604485dc911852400e6b56a037cf7d351f6a7'
source=readcsv(p);assert sorted(x['actor_id']for x in source)==eligible
powers=readcsv(D/'powers.csv')
dels=readcsv(D/'dependencies.csv')
pby=collections.defaultdict(list);hosts=collections.defaultdict(set)
for row in powers:pby[row['host_id']].append(row['power_id'])
for row in dels:
 if row['child']in jobs and row['trait'].split('@')[0]not in ('SpawnActorOnDeath','GrantConditionOnPrerequisite'):hosts[row['child']].add(row['host'])
e={}
for f in sorted((D/'decisions').glob('*.json')):
 event=json.loads(f.read_bytes());n=event['actor_id']
 assert n in eligible and event['decision'] in ('unresolved','retain','change')
 if n in e:
  assert event['at_utc']>e[n]['at_utc'];assert event['event']!=e[n]['event']
 e[n]=event
matches={};sourcepath={};appeared=collections.defaultdict(set);frows=[]
def match_current():
 candidates=[]
 for pf in (D.parent/'foreman').glob('*/match_appearances.csv'):
  s=pf.parent/'summary.json'
  if not s.is_file() or not (pf.parent/'games.json').is_file():continue
  try:stamp=datetime.fromisoformat(json.loads(s.read_bytes())['until'])
  except (ValueError,KeyError):continue
  candidates.append((stamp,pf))
 assert candidates
 return [max(candidates)[1]]
for pf in match_current():
 if not (pf.parent/'games.json').is_file():continue
 for g in json.loads((pf.parent/'games.json').read_bytes()):
  if g['classification']!='decisive' or not g.get('uid')or min(g.get('spent',[1]))==0:continue
  k=g['uid'];matches[k]=g;sourcepath[k]=rel(pf)
 for x in readcsv(pf):
  if x['game_uid']in matches and int(x['created'])>0:appeared[x['actor']].add(x['game_uid'])
def support_job(n):
 t=traits(n)
 if 'MindControllerCA' in t:return 'control'
 if n in pby:return 'power_host'
 if re.search('repair|medic|medivac|mechanic|broodweaver|resonancedrone',n):return 'sustain'
 if re.search('spy|infiltrat|hijacker',n):return 'infiltration'
 if 'Captures'in t or re.search('engineer|assimilator|^e6$',n):return 'capture'
 if 'Cargo'in t or any(k in t for k in ('Carryall','AutoCarryall'))or re.search('transport|carryall|dropship|shuttle',n):return 'transport'
 if 'Transforms'in t or 'TransformsInto'in t or re.search('constructionvehicle|_mcv|nexus|_core|convec|commandcenter|explorer|drone_ship|hatcherydrone|dozer',n):return 'deployment'
 if re.search('observer|sensor|scout|flyingmachine|zeppelin|radar',n):return 'recon'
 return 'utility'
def verify_path(n):
 if n=='tsprobe':return 'payload','Trigger CABAL Core hunter-seeker and observe target, interception, loss and cooldown.'
 if klass(n)=='economy':return 'economy','Compare first delivery, income, pathing, danger and replacement cost.'
 if klass(n)=='defense':return 'defense','Test powered and unpowered, approach range, similar cost and response to counters.'
 if klass(n)=='structure':return 'structure','Check availability, footprint, payment timing, power, durability and strategic effect.'
 if kind(n)=='upg':return 'upgrade','Use the same units before and after. Check costs, stacking, unlocks and affected families.'
 if klass(n)=='support':
  j=support_job(n)
  steps={'sustain':'Compare preservation on identical damage, stacked repair, allied use and downtime.','control':'Track first acquisition, legal victims, capacity and release on loss.','deployment':'Test arrival, deploy time, disruption and resulting production or build area.','infiltration':'Check approach, exposure, effect, recovery and detection.','capture':'Check capture and repair thresholds, approach and sacrifice.','transport':'Compare loaded delivery, unload, speed, losses and counterfire.','power_host':'Verify each available power, delivery and cooldown, then deny the host.','recon':'Check reveal and detection radii, concealment, pursuit and survival.'}
  return j,steps.get(j,'Identify intended effect and verify it with a relevant opposing or allied unit.')
 if n not in fighters:return 'other','Resolve non-purchasable, placeable or game-mode effect.'
 if n=='ixian_ixprojector':return 'control','Measure EMP and radar downtime, decoy uptime, reveal and recovery.'
 if 'Aircraft'in traits(n)and kind(n)!='air':return 'airborne_infantry','Spawn at native altitude. Verify target type and anti-air counter.'
 if field(A[n],'Cargo','InitialUnits'):return 'loaded_transport','Score cargo and hull while loaded, during unload and after ejection.'
 if n in extra and extra[n]in ('suicide','mine','munition','explosives','seismic'):return 'delivery','Track survival until detonation, actual damage, interception and cost exchanged.'
 if kind(n)=='nav':return 'naval','Use water, ship classes, submarine detection, interception and a shoreline test where applicable.'
 if jobs[n]=='carrier' or 'MissileSpawnerMasterCA'in traits(n):return 'carrier','Measure launched damage, child survival, rearm, loss and interceptors.'
 if limit(n)==1:return 'limited','Use one legal subject. Test whole purchases near its cost and named role counters.'
 if n in extra or re.search('deploy|cloak|stealth|burrow|decoy|stasis|mind control|jam radar|allegiance',desc(n),re.I):return 'conditional','Check base, trigger, active and expired states, movement and appropriate detection.'
 if jobs[n]=='siege' or n=='army_grenadier':return 'objective','Time against same Wood and Concrete targets, then test a defended approach, spotter cost and mobile counters.'
 if kind(n)=='air':return 'air','Check passes against legal targets, active AA, airborne or landed state, ammo and timeout.'
 if arenas[n]!='direct':return 'scenario','Resolve the actual effect with its trigger and counter before pricing.'
 return 'direct','Test advertised job, genuine counter and comparable peers, both starts, weakest surviving HP and legal credit spend.'
def exception(n):
 notes=[]
 if n in utility:notes.append('Armed utility or alternate loadout. Track skill separately.')
 if n in econ and n in weaponscope:notes.append('Armed economy actor.')
 if n=='tsprobe':notes.append('No producing queue. CABAL Core support-power payload.')
 if n in extra:notes.append('Special attack via '+extra[n]+'.')
 if n in ('army_bazooka','schwarzermond_lunarrocket'):notes.append('Inherited scout tooltip conflicts with launcher.')
 if n in ('army_grenadier','td_gdi_grenadier','ra1_soviets_grenadier'):notes.append('Grenade is aimed at stationary and slow targets.')
 if n in ('army_biplane','army_plane'):notes.append('Vehicle target access missing in baseline.')
 if n=='army_medic':notes.append('Heal is the actual weapon. Scout tooltip is misleading.')
 if n=='army_radio':notes.append('Support powers, not direct shots.')
 if n in ('army_halftrack','ra1_soviets_flaktruck'):notes.append('Paid starting cargo must be counted.')
 if n in ('ordos_deviatorartillery','ixian_ixprojector','ts_gdi_mobileemp'):notes.append('Control, not siege damage.')
 if n=='scrin_eradicator_hexapod':notes.append('All-round superunit. Measure overmatch instead of requiring equal-cost defeats.')
 if n in ('scrin_corrupter','scrin_shard_walker'):notes.append('Small-purchase loss against rifles in revised-serial 871004.')
 return ' '.join(notes)

def human_role(n):
 if klass(n)=='support':return support_job(n)
 if n in ('army_grenadier','td_gdi_grenadier','ra1_soviets_grenadier'):return 'grenadier'
 if n in ('army_biplane','army_plane','army_helicopter'):return 'air_close_support'
 if n in ('ixian_ixprojector','ts_gdi_mobileemp','ordos_deviatorartillery'):return 'control'
 if n in ('tkm_t30','futuretech_futuretank'):return 'heavy_assault'
 if n=='japan_exorcistoitank':return 'epic'
 if n=='army_halftrack':return 'loaded_flak_transport'
 return jobs[n]
def accepted_text():
 path=D.parent/'foreman/intake/army-bazooka-01/applied.json'
 applied=json.loads(path.read_bytes())
 src=D/'army-bazooka-tooltip'
 receipt=src/'receipt.json'
 assert applied['proof']['combat-coverage/army-bazooka-tooltip/receipt.json']==hashfile(receipt)
 assert applied['paths']==json.loads(receipt.read_bytes())['files']
 yaml='mods/cameo/ContentPacks/ArmyMen/yaml/infantry.yaml'
 assert applied['paths'][yaml]['after']==hashfile(src/'after'/yaml)
 assert applied['paths'][yaml]['before']==hashfile(src/'before'/yaml)
 patch=(src/'change.patch').read_text()
 assert '+\t\tDescription: actor_e3.description\n' in patch and '-\t\tDescription: template_scout_infantry.description\n' in patch
 old=json.loads((D/'decisions/army_bazooka-004.json').read_bytes())
 assert old['integration_time']==applied['integrated_at']
 return {'army_bazooka':dict(description='actor_e3.description',player_description=old['player_text'],role_source=old['player_text_source'],role_exception=old['role_note'],text_intake=rel(path),text_intake_sha256=hashfile(path))}
accepted=accepted_text()
def intake_lunar():
 path=D.parent/'foreman/intake/lunar-tooltip-01/applied.json'
 applied=json.loads(path.read_bytes())
 key='schwarzermond_lunarrocket'
 src=D/'lunar-tooltip-01'
 evidence=json.loads((src/'intent.json').read_bytes())
 assert applied['proof']['combat-coverage/lunar-tooltip-01/receipt.json']==hashfile(src/'receipt.json')
 assert all(hashfile(D.parent/k)==v for k,v in applied['proof'].items())
 assert json.loads((src/'resolved.json').read_bytes())['actor_changes']=={key:{'/Buildable/Description':[evidence['from_key'],evidence['to_key']]}}
 assert applied['paths']==json.loads((src/'receipt.json').read_bytes())['files']
 entry=evidence['active']
 assert evidence['actor']==key and entry['line']==75 and evidence['to_key']=='actor_schwarzermond_lunarrocket.description'
 return {key:dict(description=evidence['to_key'],player_description=entry['value'],role_source=entry['file']+':'+str(entry['line']),role_exception='Corrected test-tree text. Vril, rank and garrison behavior remain separate.',text_intake=rel(path),text_intake_sha256=hashfile(path))}
accepted.update(intake_lunar())
def qualify_matches():
 root=D.parent/'foreman'
 paths=[]
 for path in itertools.chain(root.glob('natural*/match-index.json'),root.glob('field*/match-index.json')):
  meta=json.loads(path.read_bytes())
  if all(k in meta.get('files',{}) for k in ['sides.csv','actors.csv','foreign.csv','events.csv']) and 'roster_seat_and_producer'in meta.get('summary',{}):
   paths.append((meta['at'],path,meta))
 _,path,meta=max(paths)
 for k,sha in meta['files'].items():assert hashfile(path.parent/k)==sha
 accountable=collections.defaultdict(set);others=collections.defaultdict(set);foreign=collections.defaultdict(set)
 rows=readcsv(path.parent/'actors.csv')
 for z in rows:
  if z['scope']!='primary_combat' or z['first_queued']==''or z['first_ready']=='' or int(z['first_queued'])>int(z['first_ready']):continue
  if not(int(z['opposing_engagements'])or int(z['combat_kill_credit'])or json.loads(z['credited_attackers'])):continue
  n=z['actor']
  if z['seat_matches_roster']!='True'or z['producer_matches_roster']!='True':
   foreign[n].add(z['uid']);continue
  accountable[n].add(z['uid']);others[n].add(z['opponent'])
 assert len(accountable)==meta['summary']['roster_seat_and_producer']
 assert sum(len(others[n])>=2 and len(u)>=2 for n,u in accountable.items())==meta['summary']['distinct_opponents_at_least_2']
 return path,accountable,others,foreign
natural_path,eligible_games,other_factions,foreign_games=qualify_matches()
def row0(x):
 n=x['actor_id'];v=e.get(n,{});u=appeared[n];c=x['class'];applies=fits(n)
 jobname=human_role(n);family,follow=verify_path(n)
 quality='reviewed_scope' if n in e else 'named'if n in override else 'inferred'
 path='decisions/'+v['event']+'.json'if v else ''
 evidence=v.get('proof','')
 def hpath(n):return rel(SCRIN/n)
 if not evidence and n.startswith('scrin_')and n in fighters:
  evidence=hpath('scorecard.csv')if n in score else hpath('effects.csv')if n!='scrin_devastator_warship'else hpath('matchups.csv')
 if n in ('scrin_corrupter','scrin_gun_walker','scrin_shard_walker'):evidence=many([evidence,'../harness/revised-serial/batch-0001-seed-871004/actor_receipts.json'])
 if n in ('scrin_repair_drone','scrin_harvester'):evidence=hpath('effects.csv')
 if n.startswith('scrin_')and n in fighters and n not in e:
  follow={'scrin_annihilator_tripod':'Investigate 12.9% weakest heavy win under spread formations. Check rockets and combined arms.','scrin_reaper_tripod':'Check 13.9% heavy outlier and 2/8 rocket wins. Compare escort reach against Annihilator.','scrin_eradicator_hexapod':'Repeat upgraded, spread and rotating rocket starts. Check one-unit cap, reinforcement timing, mixed formations and focus fire.','scrin_ravager':'Check the 450 price using loaded moving harvesters, escape, rifles and poor-angle tank exposures.','scrin_mothership':'Use same-credit Devastator purchases, approach, AA and first unit timing.','scrin_planetary_assault_carrier':'Separate fighters, parent survival, defended approach, re-arm and interceptors.','scrin_stormrider':'Separate AA flyby passes from time-limited ground pressure. Compare normal and escorted targets.','scrin_corrupter':'Repeat 1 versus 10 GDI rifles and grouped attacks. Inspect automatic ally spray and anti-armor exposure.','scrin_shard_walker':'Repeat 2 versus 15 GDI rifles and 5 versus 3 Battle Tanks. Keep anti-air and ground evidence separate.','scrin_gun_walker':'Check 25.4% weakest win, hit timing, rifle spread, anti-air and escorts.'}.get(n,follow)
 if n in bodies and not applies:x['acquisition']='delivered' if n in hosts else 'unverified'
 if n=='tsprobe':x['factions']='cabal';x['regular_factions']='';x['assignment']='powers'
 if n in e and v.get('tested_intended'):x['intended_targets']=v['tested_intended']
 if n in e and v.get('tested_counters'):x['counters']=v['tested_counters']
 if n=='army_grenadier':x['intended_targets']='td_gdi_barracks|td_nod_handofnod';x['counters']='td_gdi_humvee|td_nod_buggy'
 if n in ('army_biplane','army_plane','army_helicopter'):x['intended_targets']='td_gdi_humvee|td_nod_buggy|td_gdi_minigunner|td_nod_minigunner';x['counters']='td_gdi_rocketsoldier|td_nod_rocketsoldier'
 if n=='army_halftrack':x['intended_targets']='td_gdi_minigunner|td_nod_apacheattackhelicopter';x['counters']='td_gdi_battletank|td_nod_lighttank'
 if n=='scrin_eradicator_hexapod':x['counters']=''
 if n=='ixian_ixprojector':x['intended_targets']='td_gdi_battletank|td_nod_lighttank';x['counters']=''
 if n=='army_machinegunner':x['intended_targets']='td_nod_minigunner|td_gdi_minigunner|td_nod_rocketsoldier|td_gdi_rocketsoldier';x['counters']='td_nod_lighttank|td_gdi_battletank|td_gdi_humvee|td_nod_buggy'
 if v.get('same_job_peer'):x['peers']=v['same_job_peer']
 if n=='scrin_buzzers':x['peers']='ra1_soviets_dog|scrin_gun_walker'
 if n in e:x['status']='decision_recorded'if v['decision']!='unresolved'else 'review_open'
 x.update(job=jobname,role_basis=quality,evidence=evidence,display_name=name(n),player_description=' '.join(desc(n).split()),role_source=labels[n]['description_ref'],role_exception=exception(n),decision=v.get('decision','unresolved'),decision_at=v.get('at_utc',''),decision_record=path,technical_scope=v.get('technical_scope',''),decision_reason=v.get('reason',''),verified_cases=v.get('case_count',''),technical_stage=v.get('stage','not_reviewed'),price_rationale=v.get('price_basis',''),retest=v.get('retest',follow),blocker=v.get('blocker','role-specific assessment pending'),risks=v.get('risks','Verify prerequisites, upgrade conditions and real target behavior.'),integration=v.get('integration','no_decision'),owner_acceptance=v.get('owner_acceptance','pending'),test_route=family,producer_factions=many(sorted(applies)),producers=many(sorted(set().union(*(producers(n,f)for f in applies)))),queue_hosts=many(sorted(set().union(*(queues(n,f)for f in applies)))),power_keys=many(pby[n]),delivered_by=many(sorted(hosts[n])),initial_cargo=many(spl(field(A[n],'Cargo','InitialUnits'))),base_price_for_cargo=sum(price(g.lower())for g in spl(field(A[n],'Cargo','InitialUnits'))if g.lower()in A),match_uids=many(sorted(u)),distinct_full_matches=len(u),match_evidence=many(sorted({sourcepath[j]for j in u})),match_review='appearance_only'if u else 'no_linked_observation',purchasable_mobile=int(n in bodies and bool(applies)),unit_count_scope='special_payload' if n=='tsprobe'else 'primary_combat'if n in fighters else c,baseline_hash=acq['hash'])
 x['initial_cargo']='|'.join(spl(field(A[n],'Cargo','InitialUnits')))
 x['scope_verification']=v.get('scope_verification','unverified')
 x['owner_proof']=v.get('owner_proof','pending')
 x['price_status']=v.get('price_status','unreviewed')
 x['primary_cases']=v.get('primary_cases',0)
 x['counter_cases']=v.get('counter_cases',0)
 x['peer_cases']=v.get('peer_cases',0)
 x['comparison_cases']=v.get('comparison_cases',0)
 x['integration_at']=v.get('integration_time','')
 x['tested_revision']=v.get('validated_revision','')
 x['measured']=v.get('measured','')
 for k in ('description','player_description','role_source','role_exception'):x['baseline_'+k]=x[k]
 x.update(text_intake='',text_intake_sha256='')
 if n in accepted:x.update(accepted[n])
 x.update(effective_description=x['description'],effective_player_description=x['player_description'],effective_role_source=x['role_source'])
 # Raw hp remains the historical common arena input. Scope a changed value to a checked intake only.
 x.update(baseline_hp=x['hp'],effective_hp=x['hp'],hp_intake='',hp_intake_sha256='')
 if v.get('hp_intake'):
  path=D/v['hp_intake']
  assert hashfile(path)==v['hp_intake_sha256'] and int(v['hp_before'])==int(x['hp'])
  assert v['integration_time']==json.loads(path.read_bytes())['integrated_at']
  x.update(effective_hp=str(int(v['hp_effective'])),hp_intake=v['hp_intake'],hp_intake_sha256=v['hp_intake_sha256'])
 if v.get('tested_peers'):x['tested_peers']=v['tested_peers']
 else:x['tested_peers']=''
 x['technical_reviewed_cases']=x['verified_cases']
 for key in ['phase_review','field_gate','field_recommendation','field_evidence','field_games','field_opponents','field_maps','field_gate_risk','field_retest','field_owner_review']:
  x[key]=v.get(key,'')
 x.update(stock_default_cases=v.get('native_ai_cases',0),stock_default_scope=v.get('native_ai_default','unverified'),stock_default_result=v.get('native_ai_result',''),qualified_matches=many(sorted(eligible_games.get(n,[]))),qualified_opponents=many(sorted(other_factions.get(n,[]))),foreign_or_unconfirmed=many(sorted(foreign_games.get(n,[]))),match_qualification_source=rel(natural_path) if n in eligible_games or n in foreign_games else '',qualified_match_count=len(eligible_games.get(n,[])),qualified_opponent_count=len(other_factions.get(n,[])),multiple_opponents=int(len(eligible_games.get(n,[]))>=2 and len(other_factions.get(n,[]))>=2))
 if x['scope_verification']!='native_verified':x['verified_cases']=0
 if v:x['gaps']=many(['native_owner' if x['owner_proof']!='confirmed'else '', 'combat_role' if x['scope_verification']!='native_verified' and n in fighters else '', 'price' if x['price_status']!='verified'else '', 'retest' if x['retest']else '', 'integrate'if x['integration']=='isolated'else '', 'paired_full_match_review','human_review'])
 return x
def materialize():
 stamp=recordtime()
 from role_labels import align
 data=[align(row0(x.copy()))for x in source]
 assert len({x['actor_id']for x in data})==len(data)==len(eligible)
 assert all(x['decision']=='unresolved'or(x['evidence']and x['decision_record']and x['decision_at']and x['risks'] and x['retest'])for x in data)
 for x in data:
  for k in ('peers','intended_targets','counters'):
   for item in filter(None,x[k].split('|')):assert item in jobs and item!=x['actor_id'],(x['actor_id'],k,item)
 phases=[]
 for faction in sorted(acq['options']):
  potential=[x for x in data if faction in x['factions'].split('|')]
  played=[g for g in matches.values()if faction in g['teams']]
  phases.append(dict(faction=faction,accessible_mobile=len([x for x in potential if x['purchasable_mobile']]),purchased_combat=len([x for x in potential if x['unit_count_scope']=='primary_combat']),defense=len([x for x in potential if x['class']=='defense']),support=len([x for x in potential if x['class']=='support']),economy=len([x for x in potential if x['class']=='economy']),tech=len([x for x in potential if x['kind']=='upg']),structure=len([x for x in potential if x['class']=='structure']),ability_providers=len([k for k in powers if faction in k['factions'].split('|')]),full_match_uids=many(g['uid']for g in played),cross_starts=sum(len(set(g['teams']))>1 for g in played),mirror_starts=sum(len(set(g['teams']))==1 for g in played),decision='unresolved',retest='Both starting sides per opponent, mirrored controls, legal opening, income and production, access to counters, mixed forces, map and timing exposure.',risks='Shared IDs overlap. Presence never proves a role or a cause.'))
 raw=encode(data)
 save(D/'actors.csv',raw)
 save(D/'factions.csv',encode(phases))
 cols=list(dict.fromkeys(key for row in e.values()for key in row))
 save(D/'decisions.csv',encode([{col:e[k].get(col,'')for col in cols}for k in sorted(e)]))
 save(D/'noncombat-routes.csv',encode([{k:x[k]for k in ('actor_id','class','kind','factions','test_route','cost','producers','power_keys','retest','decision','decision_record','source')}for x in data if x['unit_count_scope']!='primary_combat']))
 print('actors',len(data),hashlib.sha256(raw).hexdigest(),'decisions',collections.Counter(x['decision']for x in data))
 print('modes',collections.Counter(x['test_route']for x in data))
 print('full',len(matches),sum(bool(x['match_uids'])for x in data),'powers',len(powers))
if __name__=='__main__':materialize()
