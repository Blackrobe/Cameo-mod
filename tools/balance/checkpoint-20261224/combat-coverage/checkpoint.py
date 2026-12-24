"""A manual, point-in-time report. Never schedule future writes."""
from materialize import *
from datetime import timedelta
started=datetime.fromisoformat('2026-12-24T00:26:23+00:00')
def snapshot(tag):
 assert re.fullmatch(r'[a-zA-Z0-9_-]+',tag)
 materialize()
 outdir=D/'checkpoints';outdir.mkdir(exist_ok=True)
 now=datetime.now(timezone.utc)
 elapsed=(now-started).total_seconds()/3600
 data=readcsv(D/'actors.csv')
 pool=[x for x in data if x['class']=='combat']
 chosen=[x for x in pool if x['decision']in ('change','retain')]
 checked=[x for x in chosen if x['scope_verification']=='native_verified']
 context=set(j for x in data for j in x['match_uids'].split('|') if j)
 assert all(len([x for x in data if x['actor_id']==k])==1 for k in e)
 reports={f:hashfile(D/f)for f in ['actors.csv','decisions.csv','powers.csv','factions.csv','preorder-report.json','preorder-excluded.csv','owner-audit.csv','wave2-primary.csv','wave2-confirmation.csv']}
 status={'start':started.isoformat(),'through':now.isoformat(),'wib':(now+timedelta(hours=7)).strftime('%Y-%m-%d %H:%M:%S'),'wall_hours':round(elapsed,5),'scope':{'ledger_rows':len(data),'classes':dict(collections.Counter(x['class']for x in data)),'combat_tracking':len(pool),'purchased_combat':sum(int(x['purchasable_mobile'])for x in pool),'power_records':len(powers),'power_hosts':len(set(k['host_id']for k in powers)),'strategies':len(acq['options'])},'technical_by_id':{x['actor_id']:x['decision']for x in chosen},'diagnostic_counts':dict(collections.Counter(x['decision']for x in chosen if x['scope_verification']!='native_verified')),'decision_rate_diagnostic_per_wall_hour':round((len(chosen)-len(checked))/elapsed,2),'native_verified_counts':{t:sum(x['decision']==t for x in checked)for t in ('change','retain')},'native_verified_per_wall_hour':round(len(checked)/elapsed,2),'unresolved_with_review':sorted(x['actor_id']for x in pool if x['decision_record']and x['decision']=='unresolved'),'verified_remaining':len(pool)-len(checked),'owner_accepted':sum(x['owner_acceptance']=='accepted'for x in pool),'full_match_uids':sorted(context),'match_log':rel(match_current()[0]),'observed_in_decisive_games':sum(bool(x['match_uids'])for x in pool),'blocks':{'actor_ownership':dict(collections.Counter(x['status']for x in readcsv(D/'owner-audit.csv'))),'preorder':json.loads((D/'preorder-report.json').read_bytes()),'pilot': 'Results with incorrect owner, old pre-order damage or no proof are diagnostic only. Native spot checks pending.','economy':'Zero-spend starts and probes excluded.'},'replacement_cases':len(readcsv(D/'preorder-replacements.csv')),'unrun_predictions':{'primary_pairs':len(readcsv(D/'wave2-primary.csv')),'alternative_pairs':len(readcsv(D/'wave2-confirmation.csv'))},'evidence':reports}
 status['planned_pair_counts']=status.pop('unrun_predictions')
 status['blocks']['legacy_owner_audit_only']=status['blocks'].pop('actor_ownership')
 status['blocks']['current_issues']=dict(collections.Counter(x['technical_stage']for x in pool if x['scope_verification']!='native_verified'))
 prices=[x['actor_id']for x in checked if x['price_status']=='verified']
 regular={x['actor_id']for x in pool}
 approved=set();pricing_proofs={};all_roles=set()
 for f in (D.parent/'foreman/verified').glob('*.json'):
  parts=json.loads(f.read_bytes()).get('items',[])
  for z in parts:
   if z.get('state')in ('technical','role','integrated')and z.get('kind')=='primary_combat'and z.get('id')in regular:
    assert hashfile(D.parent/z['proof'])==z['sha256']
    all_roles.add(z['id'])
   if z.get('state')not in ('technical','integrated') or z.get('kind')!='primary_combat' or z.get('id')not in regular:continue
   if z['id'] in prices:
    assert hashfile(D.parent/z['proof'])==z['sha256']
    approved.add(z['id']);pricing_proofs[z['id']]=rel(f)
 status['field_decisions']={x['actor_id']:dict(scope=x['technical_stage'],cost=x['cost'],price=x['price_status'],cases=x['verified_cases'],bot_default=x['stock_default_cases'],default_scope=x['stock_default_scope'],matches=x['qualified_match_count'],approval=x['owner_acceptance'])for x in checked}
 status['price_technical_ids']=sorted(prices);status['independently_confirmed_ids']=sorted(approved)
 status['price_proofs']=pricing_proofs
 status['independent_role_ids']=sorted(all_roles)
 status['limited_scope_only']=sorted(set(status['field_decisions'])-all_roles)
 status['independent_role_rate']=round(len(all_roles)/elapsed,3)
 status['qualified_production_signals']=len(eligible_games);status['qualified_multiple_opponents']=sum(int(x['multiple_opponents'])for x in pool)
 status['autonomous_orders_cases']=sum(int(x['stock_default_cases'])for x in checked if x['stock_default_scope']=='verified_orders_only')
 status['full_context_source']=rel(natural_path);status['full_context_sha']=hashfile(natural_path)
 status['price_per_wall_hour']=round(len(prices)/elapsed,3)
 status['foreman_price_per_wall_hour']=round(len(approved)/elapsed,3)
 status['verified_remaining_after_price']=len(pool)-len(prices)
 prev=sorted((json.loads(f.read_bytes())for f in outdir.glob('*.json')if f.stem!=tag),key=lambda v:v['through'])
 if prev:
  last=prev[-1];dt=(now-datetime.fromisoformat(last['through'])).total_seconds()/3600
  status['since_previous']={'previous_time':last['through'],'wall_hours':dt,'change_retain_per_hour':round((len(checked)-sum(last['native_verified_counts'].values()))/dt,3),'price_per_hour':round((len(prices)-len(last.get('price_technical_ids',[])))/dt,3),'foreman_price_per_hour':round((len(approved)-len(last.get('independently_confirmed_ids',[])))/dt,3)}
 from decisionio import read_bundle
 unique=set();included={};physical=set()
 for f in sorted((D/'native').glob('*/index.json')):
  name=f.parent.name
  if not(name.startswith(('w2-p-', 'calibration-', 'wave3-'))or name in ['army-lean-00','army-lean-01','army-lean-03','army-lean-04','corrino-01-pair','default-01-defend','default-01-orders']):continue
  inc=0
  for x in read_bundle(name):
   if x['role']=='control'or x['revision']not in ('base','harkonnen-death-01'):continue
   key=(x['raw_sha256'],x['rounds']);assert key not in physical
   physical.add(key)
   unique.add(x['actor_id']);inc+=int(x['cases'])
  included[name]=inc
 status['contact']={'actor_ids':len(unique),'awaiting_by_route':dict(collections.Counter(x['test_route']for x in pool if x['actor_id']not in unique)),'groups':included,'credited_direct_cases':sum(included.values()),'scope':'Unique actors as active subjects on retained clean stock or Harkonnen corrected rules. No mirrors, rejected pilots or failed tails. Each physical start counted once. Contact here means recorded trial, not a guaranteed shot or acceptance.'}
 status['operational_risk']='Ordinary AI matches include insurance. Staged Defend, verified bot stances, purchase context and owner acceptance remain separate.'
 status['match_context_summary']=json.loads(natural_path.read_bytes())['summary']
 pairs=readcsv(D/'native/wave2-evidence.csv')
 status['forecast_by_role']={k:dict(collections.Counter(x['review']for x in pairs if x['role']==k))for k in ['intended','counter']}
 status['active_seconds_by_replay_scope']={tag:round(sum(float(json.loads(f.read_bytes()).get('active_seconds',0))for f in (D.parent/'harness').glob(pat)),2)for tag,pat in {'primary_including_held':'wave2-primary-mixed*/batch-*/receipt.json','calibration':'calibration-*-baseline-seed-*/receipt.json','default01':'default-01-*-seed-*/receipt.json','hark80':'harkonnen-death-01-candidate-80-seed-*/receipt.json'}.items()}
 print('contact',len(unique),'checked',len(checked),'priced',len(prices),'confirmed',len(approved),'previous',status.get('since_previous'))
 if tag=='probe':return
 for p in ['actors.csv','decisions.csv']:
  q=outdir/(tag+'-'+p);assert not q.exists();q.write_bytes((D/p).read_bytes())
 with (outdir/(tag+'.json')).open('x',encoding='utf-8')as f:json.dump(status,f,indent=1,sort_keys=True)
 print(status['wib'],status['diagnostic_counts'],status['native_verified_counts'],status['decision_rate_diagnostic_per_wall_hour'],status['observed_in_decisive_games'])
if __name__=='__main__':snapshot(sys.argv[1])
