"""Bound the engine's recorded units, owners, trials and initial/final stats to the preselected questions.
Read-only with respect to gameplay, worker records and the roster. A matching result is a lead only.
"""
from review_receipts11 import partial_info,partial_data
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
def meters(path,trial,plan,ref,stage):
 setup=load(path/'setup.json'); idx=setup['batch']
 rcp=load(path/'receipt.json')
 require(setup['plan_sha256']==VERSIONS['wave2-'+stage]['packed_sha'],'wrong plan')
 require(setup['rooms']==1 and setup['rules_hash']=='d9bca9e2fa09800d' and setup['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9','runtime change')
 req=plan['batches'][idx]
 prefix=partial_info(path)
 require(req['index']==idx and req['mixed'] and len(req['records'])==trial['rounds']+trial.get('held_rounds',0),'batch mismatch')
 mdir=path/'variants/cameo_unit_arena'
 luacode=text(mdir/'test.lua').splitlines()
 require(h('\n'.join(luacode[2:]).encode())=='c211cf4ccdf4704eda3e47468e91d0c750e9f2c6ceac32147e907f22bfd37e9d','script body differs from pilot')
 fixtures=load(path/'fixtures.json')
 require(luacode[1].startswith('local cases = ') and json.loads(luacode[1].split(' = ',1)[1].translate(str.maketrans('{}','[]')))==fixtures,'different script cases')
 log=Path(rcp['support'])/'Logs/lua.log'
 require(log.resolve().is_relative_to(path.resolve()) and fh(log)==rcp['lua_sha256'],'log')
 s=text(log)
 owners=re.findall(r'(?m)^OWNER_OK (\d+),(\w+),(\w+)$',s)
 events=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_END ([0-9,-]+)$',s)]
 starts=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_INIT ([0-9,-]+)$',s)]
 clean=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_CLEAN ([0-9,-]+)$',s)]
 require(len(clean)==len(fixtures)+1,'incomplete clearing')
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
  require(owner==(str(i),l,r) and fix[8:]==['ArenaA_'+l,'ArenaB_'+r,l,r],'owner')
  for team,enemy,side in ((fix[8],fix[9],l),(fix[9],fix[8],r)):
   z=agents[team];require(z['Name']==team and z['Faction']==side and z['LockFaction']=='True' and enemy in re.split(r',\s*',z['Enemies']),'unverified owner or opponent relation')
  n,t,u,hp,v,ohp,fh1,fh2,fl1,fl2=final
  require(i==initial[0]==n and (x['kind']=='air')==(initial[5]>0) and (x['enemy_kind']=='air')==(initial[6]>0),'start elevation')
  require(0<t<=1250 and all(tk==-1 or 0<tk<=t for tk in (fh1,fh2,fl1,fl2)),('event timing',final))
  win=('timeout' if u and v else 'won' if u else 'lost' if v else 'mutual')
  require(not (win=='timeout' and t!=1250),'truncated encounter')
  expected=dict(round=i,ticks=t,survived=u,hp=hp,enemy_survived=v,enemy_hp=ohp,first_hurt=fh1,enemy_first_hurt=fh2,first_loss=fl1,enemy_first_loss=fl2,hp_pct=round(100*hp/initial[2],3),enemy_hp_pct=round(100*ohp/initial[4],3),outcome=win)
  require(x['result']==expected,('raw mismatch',i,expected,x['result']))
  if x['role']=='control':continue
  key=(a,b,x['role']);q=ref[key]
  for id,qty,cost,life,who in [(a,x['count'],x['cost'],x['hp'],l),(b,x['enemy_count'],x['enemy_cost'],x['enemy_hp'],r)]:
   z=actors[id];cap=z['build_limit']
   require(who in z['factions'].split('|') and int(z['cost'])==cost and int(z['hp'])==life and (not cap.isdigit() or not int(cap) or int(cap)>=qty),'unit identity '+id)
  spend=x['count']*x['cost']; opp=x['enemy_count']*x['enemy_cost']
  require([x['count'],x['enemy_count'],spend,opp]==[int(q[k]) for k in ('subject_count','opponent_count','subject_spend','opponent_spend')],'budget change')
  require(min(spend,opp)>0 and 100*abs(spend-opp)<=5*min(spend,opp),'budget')
  checks.append(dict(stage=stage,batch=idx,seed=setup['seed'],round=i,actor_id=a,opponent=b,role=x['role'],group=q['category'],gap=x['gap'],orientation=x['orientation'],outcome=win,margin_pct=round(expected['hp_pct']-expected['enemy_hp_pct'],3),spend=spend,opponent_spend=opp,ticks=t,first_hit_received=fh1,first_hit_inflicted=fh2,source_sha256=trace,log_sha256=rcp['lua_sha256']))
 return checks,dict(path=trial['path'],sha256=trace,stage=stage,idx=idx,n=len(records),grid=len(checks),withheld_tail=trial.get('held_rounds',0),seconds=trial['seconds'],fight_ticks=sum(e[1] for e in events),game_ticks=clean[-1][2],last=trial['end_utc'])
def check(tag):
 require(re.fullmatch(r'[\w-]+',tag),'tag')
 base=HERE/tag
 trials=load(base/'trials.json')
 results=[]; packs=[]; waiting=[];declined=[]
 for stage,source in SOURCES.items():
  label='wave2-'+stage
  wanted=SRC/(label+'.csv')
  require(fh(wanted)==source,'source changed')
  questions={(q['actor_id'],q['opponent'],q['role']):q for q in rows(wanted)}
  require(len(questions)==366,'question drift')
  plan=load(HAR/(label+'-mixed-plan')/'plan.json')
  require(plan.pop('sha256')==canonical(plan)==VERSIONS[label]['packed_sha'],'packed manifest drift')
  for trial in trials:
   path=EV/trial['path']
   if not path.parent.name.startswith(label+'-mixed'):continue
   try:
    require(not trial['flags'] and not trial['excluded'] and not trial['overrides'] and trial['phase'] in ('role trial','role trial (prefix only)'),'invalid trial')
    rr,pp=meters(path,trial,plan,questions,stage)
    require(all((pp['stage'],pp['idx'])!=(z['stage'],z['idx']) for z in packs),'duplicate pack')
    results.extend(rr);packs.append(pp)
   except Exception as e:declined.append([trial['path'],str(e)[:240]])
 if True:
  fix=HERE/'harkonnen-replay-80';fr=fix/'receipt.json'
  require(fh(fr)=='4a36d53882b00635f5bcc47ab4559845a86b1940d8ad43dc20174c06b3cec214','repair proof')
  rpt=load(fr);m=rpt['metadata'];v=EV/m['path'];cf=fix/'verified-rounds.csv'
  require(not any(x['stage']=='primary'and x['idx']==9 for x in packs),'already counted original pack 9')
  require(rpt['sha']==fh(cf) and fh(v/'actor_receipts.json')==m['sha256'] and rpt['logs'][1]==fh(next(v.rglob('lua.log'))),'repair drift')
  vv=next(t for t in trials if t['path']==m['path'])
  require(vv['rounds']==80 and not vv['flags'] and not vv['excluded'] and vv['phase']=='role trial','repair receipt')
  rr=rows(cf);require(len(rr)==80,'repair length')
  for z in rr:
   for k in ('batch','seed','round','gap','orientation','spend','opponent_spend','ticks','first_hit_received','first_hit_inflicted'):z[k]=int(z[k])
   z['margin_pct']=float(z['margin_pct'])
  results.extend(rr);packs.append(m)
 groups=co.defaultdict(list)
 for x in results:groups[x['actor_id']].append(x)
 leads=[]
 for ident,items in sorted(groups.items()):
  pair=co.defaultdict(list)
  for x in items:pair[(x['stage'],x['opponent'],x['role'])].append(x)
  require(all(len(rows)==4 and {(x['gap'],x['orientation']) for x in rows}=={(4,1),(4,-1),(12,1),(12,-1)} for rows in pair.values()),'missing or duplicate starts')
  fullset=[stage for stage in SOURCES if {k[2] for k in pair if k[0]==stage}=={'intended','counter'}]
  aim=[x for x in items if x['role']=='intended']; ctr=[x for x in items if x['role']=='counter']
  matches=sum(x['outcome']=='won' for x in aim); counters=sum(x['outcome']=='lost' for x in ctr)
  disabled=ident in ('futuretech_cannondroid','futuretech_scoutdroid','futuretech_shotgundroid','futuretech_missiledroid')
  leads.append(dict(id=ident,eligible=not disabled,complete_sets='|'.join(fullset),intended_wins=matches,intended_n=len(aim),counter_losses=counters,counter_n=len(ctr),weakest_target_margin=min((x['margin_pct'] for x in aim),default=None),weakest_counter_margin=min((-x['margin_pct'] for x in ctr),default=None),timeouts=sum(x['outcome']=='timeout' for x in items),all_predicted=bool(fullset) and matches==len(aim) and counters==len(ctr),opponents='|'.join(sorted(set(x['opponent']for x in items)))))
 grid=dict(subjects_seen=len(leads),unpowered_droids=sum(not z['eligible'] for z in leads),primary_eligible=sum(z['eligible'] and 'primary' in z['complete_sets'] for z in leads),primary_complete=sum('primary' in z['complete_sets'] for z in leads),both_complete=sum(z['complete_sets']=='primary|confirmation' for z in leads),all_expected=sum(z['all_predicted'] for z in leads),all_expected_both=sum(z['all_predicted'] and z['complete_sets']=='primary|confirmation' for z in leads),n=len(results),rounds=sum(x['n'] for x in packs),seconds=round(sum(x['seconds']for x in packs),1),declined=declined)
 print(grid)
 dump(base/'proof-groups.json',dict(asof=datetime.now(timezone.utc).isoformat(),status='Independent tested observations only. Roles, prices, integrations and gameplay approval require separate evaluation.',results=grid,packs=packs))
 csvdump(base/'verified-rounds.csv',results);csvdump(base/'role-observations.csv',leads)
 if declined:raise SystemExit(2)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('tag');check(p.parse_args().tag)
