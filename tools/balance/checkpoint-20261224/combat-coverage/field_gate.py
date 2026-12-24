"""Small analysis of actual owner seats and purchase timing. A decision is not a cumulative counter."""
from w3_context import *
import hashlib
from collections import defaultdict,Counter
from pathlib import Path
import re,datetime
src=D.parent/'foreman/field1026';fout=D/'field-1026'
roster={v['actor_id']:v for v in readcsv(D/'actors.csv')};scope={n for n,v in roster.items()if v['scope_verification']=='native_verified'}
all_qualified={n for n in scope if roster[n]['price_status']=='verified'}
# Fixed six-ID cohort in the 1026/1042 audits. Later actor decisions cannot change that denominator.
approved={U,K,Y,PB,B,C}
assert approved-{K}<=all_qualified
assert K in all_qualified or (roster[K]['price_status']=='reopened_margin' and jload(D/'decisions/tkm_rocketeer-006.json')['price_status']=='verified')
idx=jload(src/'match-index.json')
assert all(lp.hashfile(src/p)==sha for p,sha in idx['files'].items())
sides={(v['uid'],v['seat']):v for v in readcsv(src/'sides.csv')}
units=readcsv(src/'actors.csv');events=readcsv(src/'events.csv')
def field_image():
 proof=D.parent/'foreman/field-build-01';manifest=jload(proof/'manifest.json');data=jload(D.parent/'economy/field-build-01-private-verification.json')
 expected=proof/'expected-yaml.json';pack=Path(data['runtime'])
 assert lp.hashfile(expected)==manifest['manifest_sha256']
 assert not data['yaml_mismatches'] and not data['yaml_missing']
 checks=jload(expected);sha=hashlib.sha256()
 t=pack/'mods/cameo'
 files=sorted(v for v in t.rglob('*.yaml')if v.relative_to(t).parts[0]!='maps')
 assert len(checks)==len(files)==779
 for v in files:
  b=v.read_bytes();assert checks[v.relative_to(pack).as_posix()]==hashlib.sha256(b).hexdigest()
  sha.update(v.relative_to(t).as_posix().encode()+b'\0'+b)
 dll=hashlib.sha256();assemblies=sorted(pack.glob('OpenRA*.dll'));assert len(assemblies)==15
 for v in assemblies:dll.update(v.name.encode()+b'\0'+v.read_bytes())
 assert dll.hexdigest()==manifest['dll']==data['dll_aggregate']
 assert sha.hexdigest()==manifest['candidate_yaml']==data['yaml_aggregate']
 assert manifest['baseline_yaml'].startswith('d9bca9e2fa09800d')
 assert all('AsianAlliance/'not in v and 'TiberianSun/GDI/'not in v and '/TKM/'not in v for v in manifest['paths'])
 driver=D.parent/'economy/run_pair_asianalliance_tsgdi_nuclearwinter_20261224T0315Z.py'
 assert str(pack) in driver.read_text()and "[(False,21),(True,22)]"in driver.read_text()
 return dict(yaml=sha.hexdigest(),dll=dll.hexdigest(),manifest=lp.hashfile(proof/'manifest.json'),sha_expected=lp.hashfile(expected),launch_script=lp.hashfile(driver),notes='Named two-direction driver script and verified runtime image. The match common DLL hash alone does not bind all YAML. No assertion of identical seeds or of this image in older field games.')
def directions():
 image=field_image();files={};timing=[];before=[];gates=[];foreign=[];losses=[]
 for rec in idx['proof']:
  uid=rec['uid'];seats={k[1]:v for k,v in sides.items()if k[0]==uid}
  ex=[v for v in units if v['uid']==uid and v['actor']in scope]
  if not ex:continue
  srcdir=(D.parent/rec['source_path']).resolve();assert srcdir.is_relative_to(D.parent.resolve())
  def checked(k,p):
   assert lp.hashfile(p)==rec['sources'][k]
   files[p.relative_to(D.parent).as_posix()]=rec['sources'][k];return p
  def channel(key):
   p,=srcdir.rglob('cameo-ai-'+('matches'if key=='match'else key)+'*.jsonl')
   with checked(key,p).open(encoding='utf-8-sig')as f:
    for line in f:
     if line.strip():
      x=json.loads(line);assert x['game_uid']==uid;yield x
  play,=srcdir.rglob('*.orarep');payload=checked('replay',play).read_bytes()
  seeds=re.findall(rb'\bRandomSeed:\s*(-?\d+)\s',payload);assert len(seeds)>=2 and {int(t)for t in seeds}=={rec['seed']} and uid.encode()in payload
  source,=srcdir.glob('variants/**/map.yaml');layout=checked('map',source).read_text(encoding='utf-8-sig')
  logs={x['player']['seat']:x for x in channel('match')}
  assert len(logs)==2 and logs.keys()==seats.keys()
  mapping={v['player']['home']:seat for seat,v in logs.items()}
  tokens=re.findall(r'(?m)^\t(Multi[01])_(base|u\d+): (\S+)\n\t\tOwner: (Multi[01])\n\t\tLocation: (\d+,\d+)',layout)
  choice={name:mapping[xy]for name,tag,a,owner,xy in tokens if tag=='base'}
  assert all(a==b for a,_,_,b,_ in tokens)and len(choice)==2
  starters=Counter((choice[owner],a.lower())for name,tag,a,owner,xy in tokens)
  train=defaultdict(list);placed=defaultdict(list);observed=defaultdict(list)
  for x in channel('unit-queue-'):train[x['seat'],x['type'].lower(),x['kind']].append(x['tick'])
  for x in channel('placements'):
   if x.get('kind')=='placement':placed[x['seat'],x['actor'].lower()].append(x['placed_tick'])
  for x in channel('engagements'):
   if x.get('record')!='engagement':continue
   enemy,=[k for k in logs if k!=x['seat']]
   for when in ['start','end']:
    d=x.get('truth',{}).get(when)or{}
    for n,z in ((d.get('composition')or{}).get('units')or{}).items():
     if z and n.lower()in scope:observed[enemy,n.lower()].append((d['tick'],x['record_id']+'@'+when,int(z)))
  for v in ex:
   n=v['actor'];seat=v['seat'];side=seats[seat];detail=logs[seat];player=detail['player']
   assert player['home']==side['home']==v['home']and rec['seed']==int(side['seed'])and player['faction']==v['faction']==side['faction']and detail['duration_ticks']==int(side['ticks'])
   if v['seat_matches_roster']!='True'or v['producer_matches_roster']!='True':
    foreign.append(dict(actor_id=n,uid=uid,seat=seat,faction=v['faction'],created=v['created'],scope='foreign, captured or unconfirmed producer'));continue
   assert v['faction']in fits(n)
   record,=[e for e in detail['arsenal']if e['type'].lower()==n]
   assert (record['created'],record['lost'],record['killed_value'])==(int(v['created']),int(v['lost']),int(v['kill_credit']))
   assert starters[seat,n]==int(v['map_start_count'])
   q=train[seat,n,'queued'];ready=train[seat,n,'ready'];first=min(ready,default=None)
   assert str(min(q,default=''))==v['first_queued']and str(min(ready,default=''))==v['first_ready']
   valid=bool(q and ready and min(q)<=min(ready) and record['created'])
   sightings=sorted(observed[seat,n]);after=[e for e in sightings if first is not None and e[0]>=first]
   above=[e for e in after if e[2]>starters[seat,n]]
   assert str(min((x[0]for x in above),default=''))==v['earliest_above_start_count']
   active=bool(above and valid)
   arr=r[n];tech=[(s.lstrip('~'),min(placed[seat,s.lstrip('~')] or train[seat,s.lstrip('~'),'ready'],default=''))for s in arr['prerequisites'].split('|')if not s.lstrip('~').startswith('!')]
   mods={p:min(train[seat,p,'ready'])for k,trait in A[n].items()if k.startswith('GrantConditionOnPrerequisite')and isinstance(trait,dict) for p in spl(trait.get('Prerequisites',''))if train[seat,p,'ready']}
   branch={p:d for p,d in mods.items()if any(p in v1.get('RequiresCondition','')for k,v1 in A[n].items()if k.startswith('Armament'))}
   bound=min(branch.values(),default=10**10)
   pre=[x for x in above if x[0]<bound]
   for tick,k,z in after:before.append(dict(actor_id=n,uid=uid,seat=seat,tick=tick,signal=k,seen=z,starting=starters[seat,n],greater_than_start=z>starters[seat,n],before_first_known_weapon_choice=tick<bound))
   for p,t in sorted(mods.items()):
    gates.append(dict(actor_id=n,uid=uid,owner=side['faction'],prerequisite=p,queue_ready=t,armament_condition=p in branch,status='Timing boundary only. Rank, active instantiation, initial gifts and support unverified. No upgrade pricing.'))
   credited=json.loads(v['opponents_credited']);taken=json.loads(v['credited_attackers'])
   assert sum(credited.values())==int(v['kill_credit'])
   for relation,refs in [('target',credited),('attacker',taken)]:
    for unit,amount in refs.items():losses.append(dict(actor_id=n,uid=uid,owner=side['faction'],relation=relation,other=unit,value=amount,role=r.get(unit,{}).get('class','other'),armor=r.get(unit,{}).get('armor','')))
   timing.append(dict(actor_id=n,uid=uid,seat=seat,owner=side['faction'],opponent=side['opponent'],map=side['map'],home=side['home'],actual_seed=rec['seed'],build='field-build-01 linked driver'if uid.startswith(('2fdb3','a3aa7'))else'earlier or other full game',outcome=v['outcome'],ticks=side['ticks'],insurance_pct=side['insurance_pct'],spent=side['spent'],direct_gate_observed='|'.join(p+'@'+str(t)for p,t in tech),queued=min(q,default=''),ready=min(ready,default=''),ready_count=len(ready),map_starters=starters[seat,n],created=record['created'],lost=record['lost'],first_contact_after_ready=v['first_contact_after_ready'],above_start=v['earliest_above_start_count'],first_reinforcement_record=above[0][1]if above else'',peak_after_ready=v['max_seen_after_ready'],ordered_more_than_starters=active,known_weapon_choice='|'.join(p+'@'+str(t)for p,t in branch.items()),above_start_pre_choice_snapshots=len(pre),above_start_post_choice_snapshots=len(above)-len(pre),combat_kill_credit=v['combat_kill_credit'],all_kill_credit=v['kill_credit'],enemy_credits=sum(taken.values()),global_final=side['global_final']))
 for name,data in [('chronology.csv',timing),('opponent-snapshots.csv',before),('upgrade-windows.csv',gates),('excluded.csv',foreign),('credit.csv',losses)]:
  if data:strict(fout/name,encode(data))
 strict(fout/'proof.json',jsonb(dict(field_image=image,raw=files,index=lp.hashfile(src/'match-index.json'),checks='Verify raw queue, placement, observer snapshots, actor stats, owners, map starts, home and replay seeds. More than starters after queue and ready is strong evidence of reinforcements, not individual purchase attribution. Kill credits are not inflicted damage or a causal assessment. Bot insurance is included. Match global final flag is retained.')))
 for v in timing:
  if v['actor_id']in approved:print(v['actor_id'],v['uid'][:5],v['above_start'],v['known_weapon_choice'],v['above_start_pre_choice_snapshots'],v['above_start_post_choice_snapshots'])
if __name__=='__main__':
 fout.mkdir(exist_ok=True)
 directions()
