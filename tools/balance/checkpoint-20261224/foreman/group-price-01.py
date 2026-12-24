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

ann='scrin_annihilator_tripod';reap='scrin_reaper_tripod';roc='cabal_rocketcyborg';dis='cabal_dissolver'
who={ann:2500,reap:3000,roc:650,dis:725}
inputs=[cd/'verdicts-1415.csv',f/'scrin-ground-audit.json',f/'cabal-after-04.json',f/'field04-image-use-37-40.json',f/'field1400/actors.csv']
lead={r['id']:r for r in rows(inputs[0])if r['lead']=='recommend base price'}
assert set(lead)==set(who)
history={}
for p0 in sorted((f/'verified').glob('*.json')):
 for r in read(p0)['items']:
  if r['id'] in who:history[r['id']]=r
for k,money in who.items():
 assert int(lead[k]['cost'])==int(scope_rows[k]['cost'])==money and history[k]['state']=='role'
 assert history[k]['sha256']==dig(ev/history[k]['proof'])
props=['hp','speed','range','armor','cost','prerequisites'];stats={k:{a:scope_rows[k][a]for a in props}for k in who}
assert (int(stats[ann]['hp'])*6-int(stats[reap]['hp'])*5)==60000 and(stats[ann]['range'],stats[reap]['range'])==('7','8')and stats[ann]['speed']==stats[reap]['speed']=='45'
z={}
def collect(pack,subject,against,sa,sb,minpct,won=4,order='AttackAnything'):
 if pack not in z:
  z[pack]=snapshot(pack);inputs.append(f/pack/'proof.json')
 x,=[x for x in z[pack] if x['subject']==subject and x['target']==against]
 assert (int(x['spend']),int(x['enemy_spend']),int(x['won']),int(x['lost']))==(sa,sb,won,4-won)
 v=[q for q in rows(f/pack/'rounds.csv') if q['actor_id']==subject and q['opponent']==against]
 assert len(v)==4 and all(q['subject_stance']==q['opponent_stance']==order for q in v)
 assert {(int(q['gap']),int(q['orientation']))for q in v}=={(a,b)for a in (4,12)for b in (1,-1)}
 assert min(float(q['margin_pct']) for q in v)>=minpct
 return dict(x,pack=pack,order=order)
comparisons={}
for k,lo,w in [(ann,60.378,0),(reap,56.075,1)]:
 g=read(inputs[1])['groups'][k]; assert sum(d['outcomes'].get('won',0) for d in g.values())==16 and sum(d['outcomes'].get('lost',0) for d in g.values())==8
 comparisons[k]=[collect('tripod-price',k,j,15000,b,lo)for j,b in [('td_gdi_predatortank',15000),('cabal_spidercnc4',15000),('ra1_allies_tankdestroyer',14400)]]+[collect('tripod-price',k,'ts_gdi_zonetrooper',15000,15000,-100,w)]
cab=read(inputs[2])['groups']
for k in [roc,dis]:
 assert cab[k]['tanks']['trial']['wins']==8 and cab[k]['rifles']['trial']['wins']==0 and cab[k]['rifles']['trial']['timeouts']==0
assert cab[roc]['air']['trial']['wins']==4 and cab[dis]['air']['trial']['timeouts']==2
comparisons[roc]=[collect('army-cabal-trial',roc,'td_gdi_battletank',2600,2600,50),collect('army-cabal-trial',roc,'td_gdi_orca',3250,3400,84.624),collect('dune-candidate','ixian_rockettrooper','td_gdi_battletank',2700,2600,66.667)]
comparisons[roc]+=[collect('default01-stance',k,'td_gdi_battletank',v,2600,t,order='Defend')for k,v,t in [('army_bazooka',2640,57.744),('cabal_ascended',2700,64.517)]]
comparisons[dis]=[collect('army-cabal-trial',dis,'td_nod_lighttank',2900,2790,36.619),collect('w3-01','scrin_shock_trooper','td_nod_lighttank',2800,2790,45.134)]
facts=rows(inputs[4]);imgs={s['uid'] for s in read(inputs[3])['groups']};assert len(imgs)==4
field={}
for k in who:
 trip=k in (ann,reap);ch=[x for x in facts if x['actor']==k and (trip or x['uid'] in imgs)];assert len(ch)==len({a['uid'] for a in ch})==(2 if trip else 4)
 field[k]=[]
 for r in ch:
  assert r['seat_matches_roster']==r['producer_matches_roster']=='True'
  gate=0
  if trip:
   gate,=[int(v['first_placed'])for v in facts if v['uid']==r['uid']and v['seat']==r['seat']and v['actor']=='scrin_technology_assembler']
  q=[int(r[q]) for q in ['first_queued','first_ready','earliest_above_start_count']]
  assert gate<q[0]<q[1]<=q[2]
  field[k].append(dict(uid=r['uid'],home=r['home'],map=r['map'],other=r['opponent'],gate=gate,times=q))
proof={k.relative_to(ev).as_posix():dig(k)for k in inputs}
notes={k:'Keep current ground price. The premium buys reach at a slight aggregate health cost. Both answer armor and have credible launcher counters. Heavy $15000 forces are a comparative stress test. One enemy and map in ordinary production. Check mixed formations, AA vulnerability and abilities, including the Reaper edge against Zone Troopers.'for k in (ann,reap)}
notes[roc]='Retain 650 after repair. No broad dominance relative to launchers. Anti-armor and AA hold, rifles punish it. Ixian 18k is a same-order reference on the tested candidate build. Army and Ascended used Defend so contextual only. Test mixed field use, Dark Armament and practical anti-air coverage.'
notes[dis]='Retain 725 after repair. Similar tank result to Shock, good rifle response against it. Sustained healing is included in combat. Do not infer AA or price healing in isolation. Mixed deployment, rank and human counterplay open.'
issue_record(27,'ground-price-group','group-price-01.json',dict(sources=proof,lead=lead,comparison=comparisons,costs=who,stats=stats,initial=history,field=field,judgment=notes,limits='Base-price retains only. Assisted economy. No clearance from availability alone. No new starts or owner approval.'),[('primary_combat',k,'technical',notes[k])for k in who])
