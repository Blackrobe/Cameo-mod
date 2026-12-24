"""Check actual Lua cap, raw log cadence, receipt attribution and end HP. Old 1250 data is excluded."""
from stance_proof import *
from grouped import verify_rows
from order_outcomes import supersede
import re
key='corrino-extended-01'
tag=key+'-orders-2000'
f=R/(key+'-candidate-2000-seed-880201')
p=R/(key+'-2000-plan')
old=R/(key+'-candidate-seed-880201')
def run():
 pre=jload(f/'launch-preflight.json');rc=jload(f/'receipt.json');setup=jload(f/'setup.json')
 h,sha=lp.ab.read_plan(p)
 assert sha==pre['plan_sha256']==setup['plan_sha256']=='4bd546e8d8173d63f00ed796742141b482fa2d395438f2aaea38bc53a7bfaa92'
 a=h['batches'][0]['records'];assert len(a)==48 and not h['skipped']
 assert setup['seed']==pre['seed']==880201 and setup['cap_ticks']==pre['cap_ticks']==2000 and setup['rules_hash']=='37089fc4e67837f9'
 assert setup['dll_hash']==DLL and rc['status']=='ok'and rc['exit_code']==0 and setup['batch']==0 and setup['rooms']==1
 orig=jload(old/'setup.json');assert all(orig[k]==setup[k]for k in ['seed','rules_hash','dll_hash','fixtures_sha256','factions'])
 assert all(v==orig['map_hashes'][k]for k,v in setup['map_hashes'].items()if k!='test.lua')
 raw=jload(f/'actor_receipts.json');m=f/'variants'/lp.ab.arena.VARIANT
 g=Path(rc['support']);logs=g/'Logs';assert g.resolve().is_relative_to(f.resolve())and not list(logs.glob('exception-*.log'))
 assert set(re.findall(r'DEV SEED pinned - RandomSeed=(\d+)\b',(logs/'server.log').read_text(encoding='utf-8-sig')))=={'880201'}
 assert lp.hashfile(logs/'lua.log')==rc['lua_sha256']
 assert all(lp.hashfile(m/k)==lp.hashfile(g/lp.ab.arena.runner.USER_MAP_DIR/lp.ab.arena.VARIANT/k)==v for k,v in setup['map_hashes'].items())
 owners=[r['owner_factions']for r in a];s=(logs/'lua.log').read_text(encoding='utf-8-sig')
 mix.audit_map((m/'map.yaml').read_text(),owners);mix.audit_log(s,owners)
 cases=[mix.make_fixture(r)for r in a];assert cases==jload(f/'fixtures.json') and lp.ab.digest(cases)==setup['fixtures_sha256']
 actual=(m/'test.lua').read_text(encoding='utf-8-sig')
 assert rawsha(actual.encode())==pre['test_lua_sha256']and 't>=1250'not in actual and actual.count('t>=2000')==2
 assert 'if a==0 or b==0 or t>=2000 then'in actual and 'local phase=(t>=2000 and a>0 and b>0) and "TIMEOUT" or "END"'in actual
 assert 'local cases = '+json.dumps([c+['AttackAnything']*2 for c in cases]).replace('[','{').replace(']','}')in actual
 origtext=(old/'variants'/lp.ab.arena.VARIANT/'test.lua').read_text()
 restored=actual.replace('t>=2000','t>=1250').replace('(t>=1250 and a>0 and b>0)','t>=1250').replace('print("TRACE_CAP "..ix..",2000"); ','').replace('print("TRACE_FINAL_STATUS "..ix..","..phase..",2000,"..t..","..a..","..b); ','')
 assert restored==origtext
 steps=[l for l in s.splitlines()if l.startswith(('BATCH_','TRACE_CAP ','TRACE_FINAL_STATUS '))]
 assert len(steps)==48*5+1 and len(raw)==48
 count=audit_stances(s,a,[('AttackAnything','AttackAnything')]*48);assert count==624
 out=[];end=-1
 def check(i):
  nonlocal end
  val,ts,now,x,y=map(int,steps[(i-1)*5].split()[1].split(','))
  assert steps[(i-1)*5].startswith('BATCH_CLEAN ')and val==i and ts>end and now-ts==5 and x==y==0
  end=now
 for i,(u,v) in enumerate(zip(a,raw,strict=True),1):
  check(i)
  assert {k:v[k]for k in u}==u and u['cap_ticks']==2000 and u['subject_stance']==u['opponent_stance']=='AttackAnything'
  assert all(v[k]==setup[k]for k in ('batch','seed','dll_hash','rules_hash'))
  ini,cap,status,result=steps[(i-1)*5+1:(i-1)*5+5]
  n=u['count'];b=u['enemy_count'];mx=n*u['hp'];my=b*u['enemy_hp']
  assert ini==f'BATCH_INIT {i},{n},{mx},{b},{my},0,0' and cap==f'TRACE_CAP {i},2000'
  ix,t,an,x,bn,y,hit,opp,loss,death=map(int,result.split()[1].split(','))
  assert ix==i and result.startswith('BATCH_END ') and 0<t<=2000 and (an*bn==0 or t==2000)
  phase='TIMEOUT'if an*bn>0 else'END';assert status==f'TRACE_FINAL_STATUS {i},{phase},2000,{t},{an},{bn}'
  outcome='timeout'if an*bn>0 else'won'if an else'lost'if bn else'mutual'
  pred=dict(round=i,ticks=t,survived=an,enemy_survived=bn,hp=x,enemy_hp=y,first_hurt=hit,enemy_first_hurt=opp,first_loss=loss,enemy_first_loss=death,hp_pct=round(100*x/mx,3),enemy_hp_pct=round(100*y/my,3),outcome=outcome,cap_ticks=2000,final_status='timeout'if phase=='TIMEOUT'else'elimination')
  assert pred==v['result'],(i,pred,v['result'])
  x={('unit_'+k if k in ('hp','enemy_hp')else k):val for k,val in v.items()if k not in ('result','owner_factions')}
  x.update(pred);x.update(map=f.relative_to(D.parent).as_posix(),owner=u['owner_factions'][0],opponent_owner=u['owner_factions'][1],plan=p.name,raw_sha256=lp.hashfile(f/'actor_receipts.json'),lua_log=rc['lua_sha256'],ownership_basis='locked_map_reciprocal_enemies_and_per_round_lua',stance_proof='per_unit_native_and_effective_getters')
  out.append(x)
 check(49)
 REVISIONS['37089fc4e67837f9']='corrino-01';out=verify_rows(out,setup,f,'corrino-01')
 positions=physical(s,out)
 control=jload(old/'actor_receipts.json')
 diffs=[i for i,(a,b)in enumerate(zip(raw,control,strict=True),1)if any(v!=a['result'].get(k)for k,v in b['result'].items())]
 assert diffs[0]==34 and sum(x['result']['outcome']=='timeout'for x in control)==4 and all(x['outcome']!='timeout'for x in out)
 if not (G/tag/'index.json').exists():seal(tag,out)
 assert lp.hashfile(G/tag/'rounds.csv')==rawsha(encode_all(out))
 strict(G/tag/'contact.csv',encode_all(positions))
 strict(G/tag/'controls.json',jsonb(dict(actual_caps=48,actors=count,final_statuses=48,eligibility='Only 2000-tick cap. Old control results excluded. Matched seed and map. First result drift round 34, no incident-level counterfactual afterwards.',earlier_diagnostic=lp.hashfile(old/'actor_receipts.json'),new_proof=lp.hashfile(f/'actor_receipts.json'),positions=lp.hashfile(G/tag/'contact.csv'),actual_lua=lp.hashfile(m/'test.lua'),clean=49,seed=880201)))
 for n in ['corrino_sardaukar_berserker','corrino_sardaukar_sword']:
  rows=select([tag],n);assert len(rows)==6
  prior=jload(D/'decisions'/f'{n}-002.json')
  for y in rows:assert int(y['wins'])==(0 if y['opponent']in ('td_gdi_battletank','ra1_soviets_dragunovantimaterialsniper')else 4)
  changes=dict(stage='delivery_verified_wolverine_open',scope_verification='native_delivery_only',case_count=24,primary_cases=sum(4 for x in rows if x['role']=='intended'),counter_cases=sum(4 for x in rows if x['role']=='counter'),peer_cases=sum(4 for x in rows if x['role']=='peer'),comparison_cases=24,measured_control=prior['measured'],measured=summarize(rows),native_ai_result=summarize(rows),native_ai_default='both_native_2000',native_ai_cases=24,order_scope='Extended 2000-tick test only. Previous capped 1250 first extension excluded. Earlier one-sided pursuit different opponents stored as separate context.',reason='Both native stances. Clear rifle, same-price Grunt and Wolverine victories. Lost to Battle Tanks and Dragunov in both directions and setups. Beat the Tankbuster even though named a counter in the hypothesis. Tank fights reached elimination before 2000. No paired attribution after round 33.',blocker='Tank counter established. Equal-price Grunt and anti-infantry Wolverine suffer heavy losses. Check the Wolverine and the Heavy matchup before changing the melee pair.',risks='Delivery fix integrated as test only. Four truncated rounds excluded. The 1250 game diverges from round 34, including nominally identical later coordinates.',retest='Compare both infantry types and the identical Wolverine versus an independent Heavy infantry target. Review charge, timing, Grunt and vehicle counter. No further damage increase or price approval.')
  for k,role in [('tested_intended','intended'),('tested_counters','counter'),('tested_peers','peer')]:changes[k]=many(x['opponent']for x in rows if x['role']==role)
  supersede(n,2,changes,['native/'+tag+'/'+k for k in ('controls.json','rounds.csv','contact.csv','pairs.csv','index.json')]+['../harness/'+f.name+'/cap-validation.json'])
if __name__=='__main__':run()
