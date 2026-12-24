from decisionio import *
from pathlib import Path
import hashlib,json,subprocess
F=D.parent/'foreman';p=D/'cabal-02';out=D/'cabal-field-01';out.mkdir(exist_ok=True)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def j(f):return json.loads(f.read_bytes())
rec=j(p/'receipt.json');rel,=rec['files'];assert sha(p/'change.patch')==rec['patch']
proof=[p/k for k in ('receipt.json','change.patch','resolved.json')]
for side in ['before','after']:
 assert sha(p/side/rel)==rec['files'][rel][side]
 subprocess.run(['git','--no-optional-locks','-C',str(p/side),'apply','--check',*(['--reverse']if side=='after'else[]),str(p/'change.patch')],check=True)
m=[];g=[]
for arm in ['stock','trial']:
 q=F/('army-cabal-'+arm);meta=j(q/'proof.json');g.append(meta);proof.append(q/'proof.json')
 for k in ('pairs','rounds'):
  f=q/(k+'.csv');assert sha(f)==meta[k];proof.append(f)
 m.append(readcsv(q/'rounds.csv'))
assert g[1]['file_delta'][rel]==rec['files'][rel] and len(g[1]['file_delta'])==3
assert all(g[0][k]==g[1][k]for k in ['engine','seed','fixtures','questions'])
assert g[0]['map']['map.bin']==g[1]['map']['map.bin']
for a,b in zip(*m,strict=True):assert all(a[k]==b[k]for k in 'seed round actor_id opponent role gap orientation spend opponent_spend'.split())
assert any(m[0][0][k]!=m[1][0][k]for k in ['ticks','outcome','margin_pct'])
x=F/'routes1223/appearances.csv';y=F/'crosswalk1223/questions.csv';proof.extend([x,y])
dc='cabal_dissolver';rc='cabal_rocketcyborg';roster=[dc,rc]
seats=[s for s in readcsv(x)if s['id']in roster and s['own']=='1'and s['ordered']=='1']
assert len(seats)==10 and all(int(s['queued'])<int(s['ready']) for s in seats)
peers=[s for s in readcsv(y)if s['who']in ('army_bazooka','scrin_shock_trooper','scrin_disintegrator')and s['against']in ('td_gdi_battletank','td_nod_lighttank','td_gdi_orca')]
for nm,rows in [('stock-field',seats),('peers',peers)]:
 path=out/(nm+'.csv');strict(path,encode(rows));proof.append(path)
hashes={Path(__import__('os').path.relpath(f,D)).as_posix():sha(f)for f in proof}
for n in roster:
 rocket=n==rc;tr=[a for a in m[1]if a['actor_id']==n];assert len(tr)==20
 assert all(x['subject_stance']=='AttackAnything'and x['opponent_stance']=='AttackAnything'for x in tr)
 good=[x for x in tr if x['role']=='intended'];bad=[x for x in tr if 'minigunner'in x['opponent']]
 assert len(good)==(12 if rocket else 8) and all(x['outcome']=='won'for x in good)
 assert len(bad)==8 and all(x['outcome']=='lost'for x in bad)
 reason=('Air added to acquisition. Orca 0/4 with two timeouts to 4/4, minimum 84.624%. Both tank classes still 8/8, minimum 50%. Existing three-shot missile includes Air. No increase to damage.' if rocket else 'Restore standard ground auto acquisition. Two tank classes 0/8 to 8/8, minimum 36.619%. Default excludes NavalYard. AttackAnything also selects structures, ground and water. The spray cannot hit air. The Orca controls include two timeouts and zero damage inflicted.')
 risk=('Dark Armament increases burst from 3 to 4. Test air acquisition under Defend and mixed ground priority. Garrison uses original weapon.' if rocket else 'Stock lacked AutoTarget and stance getter. Human Defend, distracted ground targeting and incidental damage still require tests. Attack condition can heal 100 HP per tick and persists after fire, nominal revoke 15 ticks. No new armor or healing modifier.')
 price1=('Keep 650 provisional. 45k Flak vs Army Bazooka 30k at 440, close HP per credit, speed 40 vs 50, range 8.55 vs 6.75. AA at 3250 vs 3400. Need same-budget independent air and ground peers before pricing.'if rocket else 'Keep 725 provisional. 50k Flak, speed 40, range 5.02. Shock Trooper 400 with 44k None, 50 speed and 7 range. Against Light Tank 2900 vs 2790 floor 36.619%, Shock 2800 floor 45.134%. Higher spend buys sustained healing, not independently priced yet.')
 data=dict(decision='change',stage='acquisition_repair_support',scope_verification='native_verified',technical_scope='CABAL-02 only. Automated attack acquisition and rifle counter. Price and human play open.',reason=reason,risks=risk,price_basis=price1,price_status='provisional',owner_proof='confirmed',case_count=20,primary_cases=len(good),counter_cases=8,proof='|'.join(hashes),evidence_hash=sha(p/'change.patch'),integration='pending_foreman_intake',owner_acceptance='pending',blocker='Human and post-fix acquisition in an ordinary match. Co-loaded Army changes caused drift in round one. No Army actors in CABAL pairs.',retest='Single-file stock versus fix with full groups, both stance defaults, moving screens, tech path and post-upgrade field use.',tested_intended='|'.join(sorted(set(a['opponent']for a in good))),tested_counters='td_gdi_minigunner|td_nod_minigunner',validated_revision='cabal-02',field_scope='Five stock matches across three opponents. All pre-fix. No corrected field credit.',phase_review='isolated_repair_only',revision='cabal-02',measured=reason)
 data['evidence_hash']=hashlib.sha256(jsonb(hashes)).hexdigest()
 write_event(n,3 if rocket else 1,data,2 if rocket else None)
strict(out/'review.json',jsonb(dict(files=hashes,patch=rec['patch'],scope='Transfer CABAL infantry only. No Army paths. Earliest divergence round 1. Ledger holds price and human use.',forward=True,reverse=True)))
