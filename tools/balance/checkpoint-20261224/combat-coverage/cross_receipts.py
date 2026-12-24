"""Accept authorized isolated controls and keep technical, commercial and acquisition gates distinct."""
from risk1042 import *
from ledger import save
f=D.parent/'foreman'
def add(n,seq,data,paths):
 refs=[p.resolve().relative_to(D.resolve()).as_posix()if p.resolve().is_relative_to(D.resolve())else'../'+p.resolve().relative_to(D.parent.resolve()).as_posix()for p in paths]
 supersede(n,seq,data,refs)
def asian():
 p=f/'verified/0010-asian-field-review.json';v,=jload(p)['items']
 assert v['id']==U and v['state']=='integrated'
 report=D.parent/v['proof'];assert lp.hashfile(report)==v['sha256']
 rec=jload(report);assert all(lp.hashfile(D.parent/name)==digest for name,digest in rec['evidence'].items())
 assert set(rec['retained_on'])=={x['uid']for x in readcsv(FO/'stock-review/image-links.csv')if x['uid'].startswith(('2fdb3','a3aa7'))}
 field2=f/'field-build-02/manifest.json';m2=jload(field2)
 assert m2['candidate_yaml'].startswith('391f5fda5dfd7ee6')and m2['files']==779
 assert all(not any(label in path for label in ('AsianAlliance/','TiberianSun/GDI/','TiberianDawn/GDI/'))for path in m2['paths'])
 prior=jload(D/'decisions'/f'{U}-006.json')
 add(U,6,dict(integration='integrated_stock_review_no_gameplay_change',integration_time=v['asof'],phase_review='integrated_stock_review',stage='base_stock_reviewed_integrated',risks=prior['risks']+' '+v['open'],field_scope=prior['field_scope']+' The Foreman verified continuity to field-build-02. Matches 21 and 22 ran on field-build-01, not the newer build.',owner_acceptance='pending'),[p,report,field2])
def army():
 p=D.parent/'economy/armymen-no-bot-order-20261224T0408Z';meta=p/'proof.json';report=jload(meta)
 paths=[meta]
 for field,name in [('lua','army_no_bot_probe.lua'),('map','map.yaml'),('rules','duel_rules.yaml')]:
  at,=(p/'variants').rglob(name);assert lp.hashfile(at)==report[field+'_sha256'],(field,at)
  paths.append(at)
 assert report['exit_code']==0 and report['status']=='ok'and not report['exceptions']
 log=Path(report['logs'])/'lua.log';assert log.resolve().is_relative_to(p.resolve())
 lines=log.read_text(encoding='utf-8-sig').splitlines()
 text='\n'.join(lines)
 needed=['players sideA=Multi0 faction=armymen bot=false cash=12345','native-deploy-issued site=1 tick=148','hq-transformed tick=178 faction=armymen has_hq=true cash=12345','barracks-fixture-created type=army_barracks','bazooka-queue accepted=true barracks_fixture=true prerequisite=true','bazooka-produced=true type=army_bazooka count_before=2 count_after=3 elapsed_ticks=472 cash=11905','result success=true reason=bazooka-queue-complete tick=651 cash=11905']
 assert all(x in text for x in needed)and [text.index(s)for s in needed]==sorted(text.index(s)for s in needed)
 assert price(B)==12345-11905
 add(B,9,dict(field_recommendation='Keep 440 for the controlled role. A scripted deployment and actual purchase reached 651, with a supplied Barracks.',phase_review='cost_and_queue_seen_barracks_injected',field_gate_risk='Controlled no-bot orders only. Dozer issued a transform at 148 and reached HQ at 178. Fixture Barracks created at 178. One new Bazooka, 2 to 3, cash 12345 to 11905, confirmed at tick 651. Free Barracks and non-bot orders cannot verify AI production.',blocker='Autonomous HQ, paid Barracks and ordinary field exposure still required.',retest='Require actual own-seat queue, ready, cash flow, post-start reinforcement and combat in the corrected autonomous opening.',field_scope='One native purchase from an injected producer. No normal-game or full-match credit.'),paths+[log])
def bfg():
 d=D/'power-evidence';ap=f/'intake/bfg-gate-01/applied.json';g=f/'bfg-gate-four-controls.json';native=f/'bfg01-native.json';rs=f/'bfg01-integrated/steelconsortium_bfg10000.yaml'
 proof=jload(ap);results=jload(g);artifact=jload(native);assert all(lp.hashfile(D.parent/p)==h for p,h in proof['proof'].items())
 assert artifact['candidate']==lp.hashfile(rs)and 'FireArmamentPower:\n' in rs.read_text()
 text=rs.read_text().split('FireArmamentPower:\n',1)[1].split('\n\n',1)[0]
 assert '\tPrerequisites:\n\t\t1: ~techlevel.superweapons'in text and '\tChargeInterval: 7500'in text
 evidence=[];files=[ap,g,native,rs]
 for k,v in results['results'].items():
  place=D.parent/v['path'];assert place.name.endswith('-corrected')
  s=place/'setup.json';p=place/'receipt.json';driver=place/'bfg-gate-driver-receipt.json';log=Path(jload(p)['support'])/'Logs/lua.log'
  assert log.resolve().is_relative_to(place.resolve())
  for field,fn in [('inputs',s),('receipt',p),('driver',driver),('log',log)]:assert lp.hashfile(fn)==v[field],field
  files.extend([s,p,driver,log])
  assert jload(s)['seed']==v['seed']and jload(p)['status']=='ok'and jload(driver)['status']=='verified'
  active=k!='candidate-no-superweapons'
  expect='4,795,727229,200000,0'if active else'0,-1,0,200000,200000'
  assert 'BFG_TEST_RESULT '+k+','+expect in log.read_text().splitlines()
  assert v['destroyed']==active
  evidence.append(dict(treatment=k,seed=v['seed'],active=active,observed=v['activation_events'],hits=v['hit_events'],left=0 if active else 200000))
 assert len(evidence)==4
 meta=d/'bfg-01.json'
 strict(meta,jsonb(dict(power_id='steelconsortium_bfg10000#FireArmamentPower',applied=proof['integrated_at'],files={p.relative_to(D.parent).as_posix():lp.hashfile(p)for p in files},source='Only the power level gate is closed. The original production gate already required the tech. Preplaced actor, artificial AI target, disabled conventional channels, forced full charge/1 tick, normal power. No charging, damage, availability, UI or balance approval.',results=evidence)))
 dest=D/'powers.csv';snap=d/'powers.pre-bfg01.csv'
 if not snap.is_file():
  assert lp.hashfile(dest)=='cea8aa32faa6f77ddb2e5e823abdf417ace26d346085be6fbbd41f9b3fb4cfdb'
  strict(snap,dest.read_bytes())
 values=readcsv(snap);q,=[v for v in values if v['power_id']=='steelconsortium_bfg10000#FireArmamentPower']
 assert q['decision']=='unresolved'and len(values)==95
 q.update(decision='change_gate_only',proof='power-evidence/bfg-01.json',blocker='Normal charge and AI launch, human warning and escape, cost and technology access remain open.',risk='Preplaced vehicle-target fixture with injected charge and orders. Stock construction unchanged.',integration='isolated_gate_applied',level_reviews='original_level_gate_absent|integrated_gate_verified_on_and_off',acquisition_note='Stock prerequisites column retained as historical. Active integrated FireArmamentPower level 1 requires ~techlevel.superweapons. Conventional build gate unchanged.')
 blob=encode(values);assert dest.read_bytes()in (snap.read_bytes(),blob)
 save(dest,blob)
 print('BFG gate',lp.hashfile(meta),lp.hashfile(dest))
if __name__=='__main__':asian();army();bfg()
