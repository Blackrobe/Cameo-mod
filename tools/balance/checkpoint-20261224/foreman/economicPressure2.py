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

fld=sys.argv[1];assert re.fullmatch(r'field[0-9a-z-]+',fld);idx=f/fld/'match-index.json';data=read(idx)
for k,v in data['files'].items():assert dig(idx.parent/k)==v
sides=rows(idx.parent/'sides.csv');bodies=rows(idx.parent/'actors.csv')
out=[];held=[];metadata={}
for src in data['proof']:
 uid=src['uid'];g=ev/src['source_path'];z=read(g/'proof.json');assert g.resolve().is_relative_to(ev) and z.get('valid',z['status']=='ok') and z['exit_code']==0 and not z['exceptions']
 ss=[x for x in sides if x['uid']==uid];assert len(ss)==2 and len(set(x['ticks']for x in ss))==1
 length=int(ss[0]['ticks']);logs=next(g.glob('games/*/*/Logs'));raw=logs/'cameo-ai-economy-raw.jsonl';pulse=logs/'cameo-ai-economy-health.jsonl'
 if not(raw.is_file() and pulse.is_file()):
  held.append([uid,'missing economy channel']);continue
 raw_items=[json.loads(s)for s in raw.open(encoding='utf-8-sig')if 'resource-accepted-tick'in s]
 items=[v for v in raw_items if v['game_uid']==uid and v['kind']=='resource-accepted-tick' and v['evidence'].get('accepted_credit') and v['evidence']['credited_value']>0]
 finish=[json.loads(s)for s in pulse.open(encoding='utf-8-sig')if '"complete":true'in s]
 health=[v for v in finish if v['game_uid']==uid and v['complete'] and v['dropped']==0];ps={'Multi0','Multi1'}
 if {v['player']for v in health}!=ps or {v['player']for v in items}!=ps:
  held.append([uid,'health or yield incomplete']);continue
 metadata[uid]=dict(raw=dig(raw),health=dig(pulse),match=src['sources']['match'],file=src['source_path'])
 for t in ss:
  seat=t['seat'];member={'seat_3':'Multi0','seat_4':'Multi1'}.get(seat,seat)
  assert member in ps and [v['faction']for v in health if v['player']==member]==[t['faction']],(seat,t['faction'])
  queue=sorted((v['tick'],v['evidence']['credited_value'])for v in items if v['player']==member)
  assert all(tick>=0 and tick<=length+5 for tick,value in queue)
  collectors=[i for i in bodies if i['uid']==uid and i['seat']==seat and i['scope']=='economy' and int(i['created'])>0 and i['actor']in scope_rows]
  assert all(x['faction']==t['faction'] for x in collectors)
  hits=co.Counter()
  for ii in collectors:hits.update(json.loads(ii['credited_attackers']))
  built=sum(int(v['created']) for v in collectors);lost=sum(int(v['lost'])for v in collectors)
  t_last=queue[-1][0];net=sum(n for _,n in queue)
  marks={str(k):sum(n for tick,n in queue if tick<=k)for k in (2500,5000,7500,10000,12500,15000)if k<=length}
  firsthalf=sum(n for tick,n in queue if tick<=length/2);lastquarter=sum(n for tick,n in queue if tick>length*.75)
  out.append(dict(uid=uid,map=t['map'],seat=member,faction=t['faction'],opponent=t['opponent'],outcome=t['outcome'],length=length,collector_types=[i['actor']for i in collectors],created=built,lost=lost,top_credit=[list(x) for x in hits.most_common(4)],credits=net,first=queue[0][0],last=t_last,gap_after_last=length-t_last,at=marks,first_half=firsthalf,final_quarter=lastquarter,insurance=int(t['insurance']),income=int(t['income']),spent=int(t['spent'])))
print('covered',len(out)//2,'held',len(held))
for x in out:
 if 'field04' in metadata[x['uid']]['file']:
  print(x['uid'][:5],x['faction'],x['outcome'],x['created'],x['lost'],x['first_half'],x['credits'],x['final_quarter'],x['gap_after_last'],x['top_credit'][:1])
print(write_one(idx.parent/'economic-pressure.json',dict(input=dig(idx),source=metadata,review=out,held=held,limits='Hard assisted game signals only. Actual accepted credits can include non-harvester resource sources. Collector IDs are roster economy class, including faction workers, not guaranteed healthy or active. Created counts include starting and bundled units. Terminal losses may follow an already decided fight. Final quarter is scaled to game length. Do not conflate score with paid costs, causality or price.')))
