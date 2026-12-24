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

def canon(obj):return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
def equal(d,**expect):
 for k,v in expect.items():assert d[k]==str(v), (k,d[k],v)
def intval(d,k):return int(d[k])
def audit(name,plan,script_hash,seed,actors):
 b=defe/name;plan_path=defe/plan/'plan.json'
 a=read(b/'setup.json');r=read(b/'receipt.json');e1,=b.glob('*evidence.json');e=read(e1);pl0=read(plan_path)
 ptr=pl0.pop('sha256')
 assert ptr==canon(pl0)==a['plan_sha256']==e['plan_sha256']
 assert canon(read(b/'fixtures.json'))==a['fixtures_sha256']
 assert r['exit_code']==0 and r['status']=='ok' and not list(b.rglob('exception*.log')) and e['status']=='mechanics-verified'
 assert a['seed']==e['seed']==seed and e['active_seconds']==r['active_seconds']
 assert a['dll_hash']==e['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9' and a['rules_hash']==e['rules_hash']=='d9bca9e2fa09800d'
 assert e['source_plan_sha256']==dig(origin)=='cab3de1905902e27316b42f32b9f9328c22512495600a1505f6a4874208b0a00'
 assert a['map_hashes']['test.lua']==script_hash==e['checked_script_sha256']
 assert all(q['actor_id']==ar[team]['eng']and q['opponent']==ar[team]['yard'] and q['role']=='capture' for q,team in zip(pl0['batches'][0]['records'],actors,strict=True))
 for sub in ['games','variants']:
  mapfile,=(b/sub).rglob('map.yaml');mp=mapfile.parent
  for k,hashv in a['map_hashes'].items(): assert dig(mp/k)==hashv
  rules=(mp/'rules.yaml').read_text();mptext=mapfile.read_text()
  for clause in ['DefaultCash: 12345','Default: multipleproductionqueues','-SpawnStartingUnits:','LobbyPrerequisiteCheckbox@REUSABLEENGINEERS:\n\t\tEnabled: False','FogCheckboxEnabled: False','-CrateSpawner:']: assert clause in rules, clause
  assert len(re.findall('PlayerReference@Multi',mptext))==len(actors)*2
 logfile,=b.rglob('lua.log');assert logfile==p(r['support'])/'Logs/lua.log'and dig(logfile)==r['lua_sha256']
 lines=logfile.read_text(encoding='utf-8-sig').splitlines()
 if len(actors)>1:
  assert lines.count('[CAPTURE01BATCH] success=true completed='+str(len(actors)))==1
 byid={};boxes=[]
 for i,team in enumerate(actors):
  t=ar[team];who=t['eng'];a1='Multi'+str(2*i);b1='Multi'+str(2*i+1); hp=t['hp'];price=t['price'];guards=t['guards'];reuse=t['reuse'];mon=t['bill']
  source=e['source_script_sha256'];assert (source[team]if isinstance(source,dict)else source)==t['sha256']==dig(origin.parent/t['script'])
  for plid,side in ((a1,team),(b1,t['b'])):
   text=mptext.split('PlayerReference@'+plid+':',1)[-1].split('PlayerReference@',1)[0].split('\nActors:',1)[0]
   assert 'Faction: '+side+'\n' in text and 'LockFaction: True'in text, (plid,side)
  assert scope_rows[who]['class']=='support' and int(scope_rows[who]['cost'])==price and int(scope_rows[who]['hp'])==hp
  own=[u for u in lines if u.startswith('[CAPTURE01] ') and (' actor='+who+' ')in u]
  assert own==(e['case_markers'][team]if len(actors)>1 else e['capture_markers'])
  events=co.defaultdict(list);last=-1
  for s in own:
   q=dict(re.findall(r'([\w-]+)=([^ ]+)',s)); assert q.get('case',team)==team and int(q['tick'])>=last;last=int(q['tick']);events[q['event']].append(q)
  def one(k):r0,=events[k];return r0
  seat={}
  for x in events['seat']:seat.update(x)
  equal(seat,idA=a1,idB=b1,a=team,b=t['b'],botA='false',botB='false',price=price,defenderPrice=120,yard=t['yard'],yardValue=t['value'])
  equal(one('empty'),sideA=0,sideB=0)
  assert len(events['fixture'])==6
  for plid,buildings,total in ((a1,[t['home'],t['power'],t['producer']],t['p_fixture']),(b1,[t['yard'],t['plant'],t['barracks']],t['q_fixture'])):
   group=[u for u in events['fixture']if u['owner']==plid];assert sorted(u['id'] for u in group)==sorted(buildings)
   assert all(u['paid']=='false'for u in group)and sum(int(u['cost'])for u in group)==total
  yard,=[u for u in events['fixture'] if u['id']==t['yard']]
  equal(one('screen'),id=t['rifle'],count=guards,paid=t['screen_price'])
  assert len(events['guard'])==guards and guards*120==t['screen_price']
  assert sorted(int(x['y'])-int(yard['y'])-1 for x in events['guard'])==sorted(t['offsets'])
  for x in events['guard']:equal(x,x=int(yard['x'])-5,hp=scope_rows[t['rifle']]['hp'],stance='Defend')
  for k in ['queue','paid','approach']:assert len(events[k])==2
  for j in range(2):
   equal(events['queue'][j],sent='true',busy='true',attempt=j+1,queue=t['producer'],cash=12345-j*price)
   equal(events['paid'][j],debit=price,hp=hp,attempt=j+1)
   equal(events['approach'][j],guards=guards if j==0 else 0,legal='true',attempt=j+1,hp=hp,x=18,y=int(yard['y'])+1)
   assert int(events['paid'][j]['elapsed'])>0
  equal(one('killed'),attempt=1,**{'from':t['rifle']})
  for q in events['hit']:equal(q,attempt=1,owner=b1,**{'from':t['rifle']})
  assert events['hit'] and all(int(q['damage'])>0 for q in events['hit'])
  base=int(one('before')['supplyA'])
  for k,flip,guard,bill in [('before',False,0,0),('denied',False,guards,price),('withdrawn',False,0,price),('opened',True,0,2*price),('after',True,0,2*price+mon)]:
   equal(one(k),yardOwner=a1 if flip else b1,yardHp=scope_rows[t['yard']]['hp'],debit=bill,sourceHas=str(flip).lower(),defenderHas=str(not flip).lower(),engineers=reuse if flip else 0,guards=guard,supplyA=base+100*flip,supplyB=(300 if t['b']=='tkm' else 250)-100*flip)
  equal(one('captured'),attempt=2,who=who,to=a1,**{'from':b1})
  equal(one('follow'),id=t['plant'],returnValue='true',busy='true',cash=12345-2*price)
  equal(one('foreign-debit'),id=t['plant'],debit=mon,placement='unproven')
  equal(one('end'),success='true',reason='complete',paidA=price*2+mon)
  ys=[int(q['y']) for k in ['fixture','guard','approach','near']for q in events[k]]
  boxes.append([min(ys),max(ys)])
  byid[who]=dict(actor=who,lane_y=boxes[-1],cost=price,hp=hp,screen_cost=t['screen_price'],source=a1,defender=b1,delay=[int(q['elapsed'])for q in events['paid']],loss=int(one('killed')['elapsed']),capture=int(one('captured')['elapsed']),retained=reuse,foreign_debit=mon,power_shift=100,tick_end=last,markers=len(own))
 assert all(u[1]<v[0]for u,v in zip(boxes,boxes[1:])) and sum(x['markers']for x in byid.values())==sum(u.startswith('[CAPTURE01] ')for u in lines)
 return dict(receipt=dig(b/'receipt.json'),log=dig(logfile),setup=dig(b/'setup.json'),cases=len(actors),measurements=byid,active_s=r['active_seconds'],evidence=dig(e1),script=script_hash,plan_file=dig(plan_path),plan_digest=ptr)
origin=cd/'capture-01/plan.json';ar={t['a']:t for t in read(origin)['arms']};scenarios={}

args=('capture01-remaining-run-93132-r1','capture01-remaining-plan-93132-r1','9804d946300a5a6bd9f30dbe19f58e31aeb1ddfa718083d7573ead3b3c2915f3',93132,['ts_nod','asianalliance','tkm'])
scenarios[args[0]]=audit(*args)
k=f/'capture-verified-01.json';assert dig(k)=='a3b2a97a73131cec20381ea122681e18ac2a08057eef081ca1e37f07d627fea9'
a,b=read(k)['scenarios'].values();g=next(iter(scenarios.values()))
ratio=round(6*a['active_s']/(b['active_s']+g['active_s']),4)
print(write_one(f/'capture-verified-02.json',dict(asof=dt.datetime.now(dt.timezone.utc).isoformat(),source=dig(origin),prior=dig(k),scenarios=scenarios,case_rate_ratio=ratio,scope='Two 3-lane runs versus a single-lane pilot use different engineers. Matched guard and approach positions and owner, explicit kill source, no continuous lane position proof. Observed live yard hit points in raw logs. Foreign building paid only.')),ratio)