import pathlib as pl, json, os, zipfile, hashlib, subprocess as sp, re, collections as co,csv,datetime as dt,shutil,sys
p=pl.Path;home=p.home();repos=home/'repo';root=repos/'Cameo-mod';wts=repos/'Cameo-mod-worktrees';eng=repos/'OpenRA';h=home/'BALANCE_LAB';ev=h/'main-integration-20261224-0710';f=ev/'foreman';cd=ev/'combat-coverage';hh=ev/'harness';eco=ev/'economy';defe=ev/'defenses'
def git(d,*args,bin=False):
 r=sp.check_output(['git','-c','core.safecrlf=false','-C',str(d),*args]); return r if bin else r.decode('utf-8').strip('\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def state(d):return {s[3:]:s[:2] for s in git(d,'status','--porcelain=v1','--untracked-files=all','-z').split('\0') if s}
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 with z.open('x',encoding='utf-8')as oo:json.dump(x,oo,indent=2)
 assert read(z)==x
 return dig(z)
def snapshot(name):
 folder=f/name;d=read(folder/'proof.json')
 for u in ('rounds','pairs'):assert d[u]==dig(folder/(u+'.csv'))
 return rows(folder/'pairs.csv')
def issue_record(seq,what,proofname,payload,items):
 out=f/proofname
 at=dt.datetime.now(dt.timezone.utc).isoformat()
 body=dict(at=at,**payload)
 encoded=json.loads(json.dumps(body))
 sign=write_one(out,encoded);records=[]
 for roster_kind,actor,status,conditions in items:
  assert status in ('role','technical','integrated','open') and actor==actor.lower()and conditions.strip()and actor in scope_rows
  records.append(dict(id=actor,kind=roster_kind,state=status,asof=at,proof=out.relative_to(ev).as_posix(),sha256=sign,open=conditions))
 new=f/'verified'/('%04d-%s.json'%(seq,what))
 print(out.name,sign,new.name,write_one(new,{'items':records}))
scope_rows={r['actor_id']:r for r in rows(ev/'roster-start-d3b167a46a47.csv')}

"""Independent review of explicit balance proposals. One normalized set of trials, including contradictory results.
No acceptance is inferred from counts. A reviewer must specify every proposed scope, exact controls and limits.
"""
import time,functools
assert __debug__
def run(spec,write=False):
 start=time.monotonic();tag=spec['asof'];table=f/('crosswalk'+tag);field=f/('field'+tag);signal=f/('routes'+tag)/'review-signals.csv';worker=cd/spec['source']
 assert worker.parent==cd and dig(worker)==spec['sha']
 index=read(table/'proof.json');assert dig(table/'questions.csv')==index['files']['questions.csv']==spec['evidence']
 lead={a['id']:a for a in rows(worker)};risk={a['id']:a for a in rows(signal)}
 data=rows(table/'questions.csv');fields=rows(field/'actors.csv')
 assert len(lead)==len(rows(worker)) and len(risk)==len(scope_rows)
 current={};binds=[worker,table/'proof.json',table/'questions.csv',signal,field/'actors.csv',ev/'roster-start-d3b167a46a47.csv',cd/'stance-01/roster.csv']
 for q in sorted((f/'verified').glob('*.json')):
  for a in read(q)['items']:
   if a['kind']=='primary_combat':current[a['id']]=a
 native={a['actor_id']:a for a in rows(cd/'stance-01/roster.csv')}
 allowed={'role':1,'technical':2};decisions=[];table_rows=[];proof={};challenged=[]
 @functools.lru_cache(None)
 def arm(batch):
  z=f/batch;ans=read(z/'proof.json')
  assert dig(z/'proof.json')==index['arms'][batch];binds.append(z/'proof.json')
  snapshot(batch);assert ans['pack']['n']==len(rows(z/'rounds.csv'))
  return ans,{int(a['round']):a for a in rows(z/'rounds.csv')}
 @functools.lru_cache(None)
 def tests(k):
  each=[]
  for q in data:
   if q['who']!=k:continue
   b,c=arm(q['pack']);cost=int(q['spend']);enemy=int(q['opposing']);target=q['against']
   clips=[c[r]for r in range(int(q['first']),int(q['last'])+1)]
   assert (b['rules'],b['seed'])==(q['build'],int(q['seed']))
   assert {(d['gap'],d['orientation'])for d in clips}=={('4','1'),('4','-1'),('12','1'),('12','-1')} and len(clips)==4
   assert all(d['log_sha256']==b['log'] and (d['actor_id'],d['opponent'],d['role'])==(k,target,q['role']) and (int(d['spend']),int(d['opponent_spend']))==(cost,enemy) for d in clips)
   assert cost%int(scope_rows[k]['cost'])==enemy%int(scope_rows[target]['cost'])==0 and min(cost,enemy)>0
   for name,spend in [(k,cost),(target,enemy)]:
    limit=int(scope_rows[name]['build_limit'] or 0)
    assert not limit or spend<=limit*int(scope_rows[name]['cost'])
   oc=co.Counter(d['outcome'] for d in clips)
   assert [oc[t] for t in ('won','lost','timeout','mutual')]==[int(q[t])for t in ('won','lost','timed','both')]
   vals=[float(d['margin_pct']) for d in clips];assert max(vals)==float(q['best']) and min(vals)==float(q['least'])
   orders=q['orders'].split('/');assert len(orders)==2
   for d in clips:
    if 'subject_stance'in d:assert [d['subject_stance'],d['opponent_stance']]==orders
   actual=(native.get(k,{}).get('human'),native.get(target,{}).get('human'))
   if any('Defend'==s for s in orders)and 'subject_stance' not in clips[0]:assert q['pack'].startswith('calibration')
   each.append(dict(**q,human_stance_only=list(actual)==orders,close_budget=abs(cost-enemy)*100<=5*min(cost,enemy),poor_start=[d['margin_pct']for d in clips if d['gap']=='12']))
  return each
 def covers(k,targets,typ,floor):
  hits=[]
  for t in targets:
   candidates=[x for x in tests(k) if x['against']==t and x['close_budget']]
   assert candidates,('evidence missing',k,t)
   assert all(int(x[typ])==4 for x in candidates),('mixed opposing signal',k,t)
   lo=min((float(q['least'])if typ=='won'else -float(q['best'])) for q in candidates)
   assert lo>=floor,('margin',k,t,lo,floor)
   hits.append(dict(enemy=t,starts=4*len(candidates),worst=lo))
  return hits
 for g in spec['groups']:
  for k in g['ids']:
   assert k not in proof and risk[k]['kind']=='primary_combat'
   rec=lead[k];job=g['job'];status=g['stage'];prev=current.get(k)
   assert rec['recommendation'] in (['retain base price'] if status=='technical'else ['retain role','retain base price'])
   assert allowed[status]>{'open':0,'role':1,'technical':2,'integrated':3}[(prev or {}).get('state','open')]
   if prev:assert dig(ev/prev['proof'])==prev['sha256']
   price=int(scope_rows[k]['cost']);assert int(rec['price'])==price
   wins=covers(k,g['plus'],'won',g.get('floor',20));losses=covers(k,g['minus'],'lost',g.get('reply',10))
   peers=[];same=set(x['against']for x in tests(k)if x['close_budget'])
   for peer in g.get('peers',[]):
    if k==peer:continue
    together=same & set(x['against']for x in tests(peer) if x['close_budget'])
    assert together,('no common objective',k,peer)
    peers.append(dict(id=peer,stats={i:scope_rows[peer][i]for i in ('hp','armor','speed','cost','range')},overlap=[x for x in tests(peer)if x['against']in together]))
   assert status!='technical' or peers
   allq=tests(k)
   extra=[q for q in allq if q['against']not in g['plus']+g['minus']]
   flip=[q for q in extra if q['role']=='intended' and q['won']!='4' or q['role']=='counter' and q['lost']!='4']
   glimpse=[{a:r[a] for a in ('uid','seat','opponent','map','first_queued','first_ready','earliest_above_start_count','created','lost','combat_kill_credit')}for r in fields if r['actor']==k and r['producer_matches_roster']==r['seat_matches_roster']=='True' and r['first_queued']and r['first_ready']and r['earliest_above_start_count']and int(r['first_queued'])<int(r['first_ready'])<=int(r['earliest_above_start_count'])]
   same_human=sum(z['human_stance_only'] for z in allq);conditions=g['risk']+' '+rec['reason']
   proof[k]=dict(status=status,prior=prev,price=price,scope=job,declared=rec['declared'],gate=rec['gate'],reason=rec['reason'],risk=g['risk'],stats={n:scope_rows[k][n]for n in ('hp','armor','speed','cost','range','factions')},objectives=wins,counters=losses,peers=peers,evidence=allq,off_scope_conflict=flip,field_access_only=glimpse)
   table_rows.append(dict(unit=k,job=job,stage=status,price=price,worst_win=min(u['worst']for u in wins),worst_counter=min(u['worst']for u in losses),exposure=len(glimpse),same_stance_questions=same_human,other_misses=len(flip),risk=g['risk']))
   if flip:challenged.append((k,[q['against']for q in flip]))
   decisions.append(('primary_combat',k,status,job+'. '+conditions))
 summary=dict(n=len(proof),stages=dict(co.Counter(q['stage'] for q in table_rows)),existing_roles=sum(bool(x['prior'])for x in proof.values()),cases=sum(len(x['evidence'])*4 for x in proof.values()),human_stance_questions=sum(x['same_stance_questions']for x in table_rows),field_ids=sum(x['exposure']>0 for x in table_rows),other_conflict_ids=len(challenged))
 print(summary,'duration',round(time.monotonic()-start,3))
 if not write:
  print('check outside scope',challenged);return
 assert set(spec['held'])=={k for k,_ in challenged}
 assert len(proof)==len(decisions)>0
 body=dict(source={z.relative_to(ev).as_posix():dig(z) for z in binds},summary=summary,limits='A scoped job or technical retain is a reviewed decision, not a completed unit. Stance matches describe scripted orders. Full matches determine availability signals only here. Further work required for cited contradictions, upgrades, mixed-unit pressure and all material field risks.',decisions=proof,review=spec)
 issue_record(spec['number'],spec['name'],spec['name']+'.json',body,decisions)
 with (f/(spec['name']+'.csv')).open('x',encoding='utf8',newline='') as o:
  writer=csv.DictWriter(o,fieldnames=list(table_rows[0]));writer.writeheader();writer.writerows(table_rows)
if __name__=='__main__':run(read(p(sys.argv[1])),len(sys.argv)>2 and sys.argv[2]=='--reviewed')
