"""Bound the engine's recorded units, owners, trials and initial/final stats to the preselected questions.
Read-only with respect to gameplay, worker records and the roster. A matching result is a lead only.
"""
from review_receipts10 import partial_info,partial_data
import argparse,collections as co,csv,hashlib,json,re
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
EV=HERE.parent
SRC=EV/'combat-coverage'
HAR=EV/'harness'
def require(q,s):
 if not q:raise ValueError(str(s))
def h(b):return hashlib.sha256(b).hexdigest()
def fh(f):return h(f.read_bytes())
def text(f):return f.read_text(encoding='utf-8-sig')
def rows(f):
 with f.open(encoding='utf-8-sig',newline='') as fd:return list(csv.DictReader(fd))
def load(f):return json.loads(f.read_bytes())
def canonical(x):return h(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def dump(f,x):
 with f.open('x',encoding='utf-8') as fd:json.dump(x,fd,indent=2)
def csvdump(f,t):
 with f.open('x',encoding='utf-8',newline='') as fd:
  if t:
   w=csv.DictWriter(fd,fieldnames=list(t[0]))
   w.writeheader();w.writerows(t)
SOURCES={'primary':'cefb6e0d2e32ba837506e544ba8a0b9eec38e698eaec17d31e09343e73c2224f','confirmation':'b556718999cc0806453b9abc7f142629ef65af4d7cf18aa401aed69a929e1842'}
VERSIONS={r['name']:r for r in load(HERE/'wave2-grouping-verification.json')}
FROZEN=EV/'roster-start-d3b167a46a47.csv'
require(fh(FROZEN).startswith('d3b167a46a47'),'roster')
actors={a['actor_id']:a for a in rows(FROZEN)}
def meters(path,trial,plan,ref,stage,rules,expect_trace=False):
 setup=load(path/'setup.json'); idx=setup['batch']
 rcp=load(path/'receipt.json')
 require(setup['plan_sha256']==canonical(plan),'wrong plan')
 require(setup['rooms']==1 and setup['rules_hash']==rules and setup['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9','runtime change')
 req=plan['batches'][idx]
 prefix=partial_info(path)
 require(req['index']==idx and req['mixed'] and len(req['records'])==trial['rounds']+trial.get('held_rounds',0),'batch mismatch')
 mdir=path/'variants/cameo_unit_arena'
 luacode=text(mdir/'test.lua').splitlines()
 inputs=load(path/'fixtures.json')
 caseindex=2 if expect_trace else 1
 require(luacode[caseindex].startswith('local cases = '),'missing scripted cases')
 fixtures=json.loads(luacode[caseindex].split(' = ',1)[1].translate(str.maketrans('{}','[]')))
 tick_limit=2000 if stage=='corrino-extended-01' and '2000-seed-' in path.name else 1250
 if expect_trace:
  template=text(mdir/'test.lua').replace(luacode[caseindex],'local cases = FIXTURES')
  if tick_limit!=1250:
   require(template.count('t>=2000')==2 and 't>=1250' not in template,'unverified extended cap')
   template=template.replace('local phase=(t>=2000 and a>0 and b>0)', 'local phase=t>=1250').replace('t>=2000','t>=1250')
   template=template.replace('print("TRACE_CAP "..ix..",2000"); ','').replace('print("TRACE_FINAL_STATUS "..ix..","..phase..",2000,"..t..","..a..","..b); ','')
  require(h(template.encode())=='db604117435a3729529c034d67ab131216f90e9f392440be38e36ece1e190e1f','unexpected pursuit template')
  require([f[:12]for f in fixtures]==inputs,'non-stance rows differ')
  if stage=='corrino-01':require(fixtures==[v+['AttackAnything','Defend']for v in inputs],'Corrino treatment changed')
 else:
  require(h('\n'.join(luacode[2:]).encode())=='c211cf4ccdf4704eda3e47468e91d0c750e9f2c6ceac32147e907f22bfd37e9d','changed pilot')
  require(fixtures==inputs,'different script cases')
 log=Path(rcp['support'])/'Logs/lua.log'
 require(log.resolve().is_relative_to(path.resolve()) and fh(log)==rcp['lua_sha256'],'log')
 s=text(log)
 owners=re.findall(r'(?m)^OWNER_OK (\d+),(\w+),(\w+)$',s)
 events=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_END ([0-9,-]+)$',s)]
 starts=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_INIT ([0-9,-]+)$',s)]
 clean=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_CLEAN ([0-9,-]+)$',s)]
 require(len(clean)==len(fixtures)+1,'incomplete clearing')
 if tick_limit==2000:
  require([int(a) for a in re.findall(r'(?m)^TRACE_CAP (\d+),2000$',s)]==list(range(1,49)),'missing cap confirmation')
  tr=re.findall(r'(?m)^TRACE_FINAL_STATUS (\d+),(END|TIMEOUT),2000,(\d+),(\d+),(\d+)$',s)
  require(len(tr)==len(events)==48,'terminal state')
  for t,ft in zip(tr,events,strict=True):
   i,phase,ticks,a,b=t
   require(list(map(int,[i,ticks,a,b]))==[ft[0],ft[1],ft[2],ft[4]] and (phase=='TIMEOUT')==bool(ft[2] and ft[4]),'inconsistent terminal state')
 for j,(n,a,b,c,d) in enumerate(clean,1):
  require(n==j and b-a>=5 and c==d==0,'uncleared room')
  if j>1:require(a-clean[j-2][2]-events[j-2][1]>=245,'truncated cleanup guard')
 agents={}
 for block in re.split(r'(?m)^\tPlayerReference@',text(mdir/'map.yaml'))[1:]:
  key=block.split(':',1)[0]
  agents[key]=dict(re.findall(r'(?m)^\t\t(\w+): (.+)$',block))
 record_file=path/'actor_receipts.json'
 if prefix:
  limit,hazard,pack=prefix
  require(trial['rounds']==limit and trial['held_rounds']==144-limit and trial['phase']=='role trial (prefix only)' and req['records'][limit]['actor_id']==hazard,'prefix')
  require(len(starts)==len(events)==len(owners)==len(fixtures)==144,'original game shape')
  fixtures,owners,starts,events=(v[:limit] for v in (fixtures,owners,starts,events))
  req=dict(req,records=req['records'][:limit])
  records,trace=partial_data(path)
 else:
  records=load(record_file);trace=fh(record_file)
 checks=[]
 for i,(raw,x,fix,owner,initial,final) in enumerate(zip(req['records'],records,fixtures,owners,starts,events,strict=True),1):
  require(all(x[k]==v for k,v in raw.items()),'planned row differs')
  a,b=x['actor_id'],x['opponent'];l,r=x['owner_factions']
  require(owner==(str(i),l,r) and fix[8:12]==['ArenaA_'+l,'ArenaB_'+r,l,r],'owner')
  for team,enemy,side in ((fix[8],fix[9],l),(fix[9],fix[8],r)):
   z=agents[team];require(z['Name']==team and z['Faction']==side and z['LockFaction']=='True' and enemy in re.split(r',\s*',z['Enemies']),'unverified owner or opponent relation')
  n,t,u,hp,v,ohp,fh1,fh2,fl1,fl2=final
  require(i==initial[0]==n and (x['kind']=='air')==(initial[5]>0) and (x['enemy_kind']=='air')==(initial[6]>0),'start elevation')
  require(0<t<=tick_limit and all(tk==-1 or 0<tk<=t for tk in (fh1,fh2,fl1,fl2)),('event timing',final))
  win=('timeout' if u and v else 'won' if u else 'lost' if v else 'mutual')
  require(not (win=='timeout' and t!=tick_limit),'truncated encounter')
  expected=dict(round=i,ticks=t,survived=u,hp=hp,enemy_survived=v,enemy_hp=ohp,first_hurt=fh1,enemy_first_hurt=fh2,first_loss=fl1,enemy_first_loss=fl2,hp_pct=round(100*hp/initial[2],3),enemy_hp_pct=round(100*ohp/initial[4],3),outcome=win)
  if tick_limit==2000:expected.update(cap_ticks=2000,final_status='timeout' if win=='timeout'else 'elimination')
  require(x['result']==expected,('raw mismatch',i,expected,x['result']))
  if x['role']=='control' and (a,b,x['role']) not in ref:continue
  key=(a,b,x['role']);q=ref[key]
  for id,qty,cost,life,who in [(a,x['count'],x['cost'],x['hp'],l),(b,x['enemy_count'],x['enemy_cost'],x['enemy_hp'],r)]:
   z=actors[id];cap=z['build_limit']
   require(who in z['factions'].split('|') and int(z['cost'])==cost and int(z['hp'])==life and (not cap.isdigit() or not int(cap) or int(cap)>=qty),'unit identity '+id)
  spend=x['count']*x['cost']; opp=x['enemy_count']*x['enemy_cost']
  require([x['count'],x['enemy_count'],spend,opp]==[int(q[k]) for k in ('subject_count','opponent_count','subject_spend','opponent_spend')],'budget change')
  require(min(spend,opp)>0 and 100*abs(spend-opp)<=5*min(spend,opp),'budget')
  checks.append(dict(stage=stage,batch=idx,seed=setup['seed'],round=i,actor_id=a,opponent=b,role=x['role'],group=q['category'],gap=x['gap'],orientation=x['orientation'],outcome=win,margin_pct=round(expected['hp_pct']-expected['enemy_hp_pct'],3),spend=spend,opponent_spend=opp,ticks=t,first_hit_received=fh1,first_hit_inflicted=fh2,source_sha256=trace,log_sha256=rcp['lua_sha256']))
 return checks,dict(path=trial['path'],sha256=trace,stage=stage,idx=idx,n=len(records),grid=len(checks),withheld_tail=trial.get('held_rounds',0),seconds=trial['seconds'],fight_ticks=sum(e[1] for e in events),game_ticks=clean[-1][2],last=trial['end_utc'])

from review_receipts11 import arena
import os
assert __debug__
ROOT=Path.home()/'repo/Cameo-mod'
def inspect(tree):
 require(tree.resolve().is_relative_to(HAR),'harness runtime')
 dll=hashlib.sha256();yaml=hashlib.sha256();files={}
 for src in sorted((ROOT/'mods/cameo').rglob('*.yaml')):
  rel=src.relative_to(ROOT/'mods/cameo')
  if rel.parts[0]=='maps':continue
  f=tree/'mods/cameo'/rel; data=f.read_bytes()
  yaml.update(rel.as_posix().encode()+b'\0'+data)
  files[f.relative_to(tree).as_posix()]=h(data)
 for f in sorted(tree.glob('OpenRA*.dll')):
  dll.update(f.name.encode()+b'\0'+f.read_bytes())
 for z in ['OpenRA.exe','mods/cameo-dev/mod.yaml']:files[z]=fh(tree/z)
 return yaml.hexdigest()[:16],dll.hexdigest(),files

from pathlib import Path
from datetime import datetime,timezone
import sys
source='army-cabal-01'
def main(arm):
 require(arm in ('baseline','candidate'),'arm')
 base=HERE/('army-cabal-stock' if arm=='baseline'else 'army-cabal-trial')
 path=HAR/(source+'-'+arm+'-v2-seed-880513')
 proof=load(path.with_name(path.name+'.provenance.json'))
 setup=load(path/'setup.json');rec=load(path/'receipt.json')
 pre=HAR/'army-cabal-01-plan-preflight-v2.json';native=HERE/'army-cabal-native-01.json'
 require(fh(pre)=='a16ed1d802303162f2147b09d6187a0ebdcb89a8c40c375b328d1b56730c1e11' and fh(native)=='8650c85e5a760c2849f583b9c7f1118889a2b95442a685310622387165e2d073','preflight')
 questions=HAR/'army-cabal-01-pairs.csv';a=fh(questions)
 require(a=='d7894f1fba1627856f6e1ebec0eed6cd8a934ee12b67dae673a84dbea0233e9a','questions')
 q=rows(questions);ref={(x['actor_id'],x['opponent'],x['role']):x for x in q};require(len(q)==len(ref)==18,'18 questions')
 for t in q:
  for side,who in [('subject','actor_id'),('opponent','opponent')]:
   require(t[who]!='td_nod_apacheattackhelicopter','unisolated pilot')
   t[side+'_spend']=int(t[side+'_count'])*int(actors[t[who]]['cost'])
 plans={}
 for mode in ('baseline','candidate'):
  pf=HAR/(source+'-'+mode+'-plan-v2')/'plan.json';data=load(pf)
  require(data.pop('sha256')==canonical(data)==load(pre)[mode+'_plan_sha256'] and len(data['batches'])==1 and not data['skipped'],'plan digest')
  plans[mode]=data
  if mode==arm:require(Path(proof['plan_dir'])==pf.parent,'plan directory')
 diffs=co.Counter()
 for x,y in zip(*(v['batches'][0]['records']for v in plans.values()),strict=True):
  diff={k for k in set(x)|set(y)if x.get(k)!=y.get(k)}
  diffs[x['actor_id']]+=1
  if x['actor_id']=='army_machinegunner':require(diff=={'hp'}and (x['hp'],y['hp'])==(19000,36000),'MG divergence')
  elif x['actor_id']=='cabal_dissolver':require(diff in ({'subject_stance'},{'subject_stance','stance_case'})and (x['subject_stance'],y['subject_stance'])==('unavailable','AttackAnything'),'Dissolver divergence')
  else:require(not diff,'other divergence')
 require(sorted(diffs.values())==[20,20,32],'groups')
 plan=plans[arm];b=canonical(plan);stable=HAR/'lean-baseline';dev=Path(proof['runtime'])
 require(setup['batch']==0 and proof['rounds']==72 and proof['native_stance']and not proof['rng_orders_added']and proof['plan_sha256']==b and all(proof[k]==setup[k]for k in ['plan_sha256','seed','rules_hash','dll_hash'])and setup['seed']==880513,'provenance')
 require(dev==(stable if arm=='baseline'else HAR/'army-cabal-01-candidate-dev'),'image')
 yr,dr,starter=inspect(stable);rules,dll,files=inspect(dev)if arm=='candidate'else (yr,dr,starter)
 require(yr=='d9bca9e2fa09800d' and setup['rules_hash']==rules and setup['dll_hash']==dr==dll,'loader')
 delta={k:dict(before=starter[k],after=v)for k,v in files.items()if v!=starter[k]};refhash=fh(native)
 require(starter.keys()==files.keys() and delta==(load(native)['delta']if arm=='candidate'else {}),'physical delta')
 if arm=='candidate':
  require(load(native)['rules'].startswith(rules),'candidate hash')
  actors['army_machinegunner']['hp']='36000'
 emitted,n,clash,special,exc,reps=arena(path,'harness',actors,set())
 require(n==72 and not any((clash,special,exc,reps)),(n,clash,special,exc,reps))
 trial=dict(path=str(path.relative_to(EV)),rounds=n,seconds=rec['active_seconds'],end_utc=rec['ended_utc'])
 checks,pkg=meters(path,trial,plan,ref,source,rules,True)
 require(len(checks)==72,'count')
 raw=text(Path(rec['support'])/'Logs/lua.log')
 rendered=json.loads(text(path/'variants/cameo_unit_arena/test.lua').splitlines()[2].split(' = ',1)[1].translate(str.maketrans('{}','[]')))
 native_=[];active=[];unavailable=[]
 for i,(r,z,t)in enumerate(zip(plan['batches'][0]['records'],rendered,checks,strict=True),1):
  aim=['unavailable'if arm=='baseline'and r['actor_id']=='cabal_dissolver'else 'AttackAnything','AttackAnything']
  require(z[12:]==aim==[r['subject_stance'],r['opponent_stance']],'fixture stances')
  t.update(subject_stance=aim[0],opponent_stance=aim[1])
  for label,num,want in [('A',z[1],aim[0]),('B',z[3],aim[1])]:
   for j in range(1,num+1):
    key=f'{i},{label},{j},'
    if want=='unavailable':unavailable.append(key+'cabal_dissolver,getter-nil')
    else:native_.append(key+want);active.append(key+want+','+want)
 for prefix,expected in [('TRACE_NATIVE_STANCE',native_),('TRACE_STANCE',active),('TRACE_NATIVE_STANCE_UNAVAILABLE',unavailable)]:
  actual=[x[len(prefix)+1:]for x in raw.splitlines()if x.startswith(prefix+' ')]
  require(actual==expected,(prefix,len(expected),len(actual)))
 require(len(active)+len(unavailable)==896 and len(unavailable)==(92 if arm=='baseline'else 0),'getter count')
 pkg.update(checked_stances=len(active),nil_getters=len(unavailable),preflight=fh(pre),stance_source='AttackAnything both, stock Dissolver absent no setter. No simulated stance.')
 pairs=[]
 for key,question in ref.items():
  each=[x for x in checks if (x['actor_id'],x['opponent'],x['role'])==key]
  require(len(each)==4 and {(x['gap'],x['orientation'])for x in each}=={(4,1),(4,-1),(12,1),(12,-1)},'mirrors')
  m=[x['margin_pct'] for x in each];oc=co.Counter(x['outcome'] for x in each)
  pairs.append(dict(subject=key[0],target=key[1],role=key[2],kind=question['category'],spend=each[0]['spend'],enemy_spend=each[0]['opponent_spend'],won=oc['won'],lost=oc['lost'],timeout=oc['timeout'],mutual=oc['mutual'],minimum_hp_margin=min(m),max_hp_margin=max(m),max_ticks=max(x['ticks'] for x in each),rounds='|'.join(str(x['round']) for x in each)))
 if base.exists():
  for z,v in [('rounds',checks),('pairs',pairs)]:
   require(rows(base/(z+'.csv'))==[{k:str(val)for k,val in row.items()}for row in v],z)
  r=load(base/'proof.json')
  require(all(r[z]==fh(base/(z+'.csv'))for z in ('rounds','pairs'))and r['pack']==pkg and r['file_delta']==delta and r['log']==rec['lua_sha256'] and r['rules']==rules and r['plan']==b and r['questions']==a and r['intake']==refhash,'saved proof')
  print('Rechecked',base.name,fh(base/'proof.json'));return
 base.mkdir()
 csvdump(base/'rounds.csv',checks);csvdump(base/'pairs.csv',pairs)
 dump(base/'proof.json',dict(asof=datetime.now(timezone.utc).isoformat(),arm=arm,plan=b,questions=a,engine=dll,rules=rules,files=len(files),file_delta=delta,intake=refhash,seed=setup['seed'],fixtures=setup['fixtures_sha256'],map=setup['map_hashes'],pack=pkg,source=source,log=rec['lua_sha256'],rounds=fh(base/'rounds.csv'),pairs=fh(base/'pairs.csv'),limits='Verified comparisons only. Disabled opponents may be controls, not price evidence. No full-game, visual or owner sign-off.'))
 print(base.name,source,arm,fh(base/'proof.json'),len(pairs),'pairs',n,'rounds',len(delta),'changed files',pkg['seconds'],'s')

if __name__=='__main__':main(sys.argv[1])
