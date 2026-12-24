from pathlib import Path as p
import hashlib, json, re, csv, datetime as dt, collections as co
ev=p(__file__).resolve().parent.parent
def sha(data):return hashlib.sha256(data).hexdigest()
f=ev/'foreman';cd=ev/'combat-coverage'
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 assert z.is_file()
 prev=read(z)
 for k in ('at','utc'):
  if k in prev and k in x:x[k]=prev[k]
 assert prev==x
 return dig(z)
def snapshot(name):
 root=f/name;d=read(root/'proof.json')
 for u in ('rounds','pairs'):assert d[u]==dig(root/(u+'.csv'))
 return rows(root/'pairs.csv')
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

def canonical(t):return sha(json.dumps(t,sort_keys=True,separators=(',',':')).encode())
links={};tests=co.defaultdict(dict)
for purpose,qty,lua in (('delivery',56,'1d74bb467361ae0fce914db55f3a15728fe0b3dc8986dfe8eb5f9d1305ed68ce'),('passive',28,'1d7a4fdf5fd93051e59ffa06a3f2f58d6c37878da8640dae3da176c1e9f57211')):
 d=ev/'defenses'/('escort-'+purpose+'-run-880901');pf=d.parent/('escort-'+purpose+'-native-plan/plan.json')
 plan=read(pf);z=plan.pop('sha256')
 a=read(d/'setup.json');b=read(d/'receipt.json')
 assert a['plan_sha256']==z==canonical(plan)
 assert a['seed']==880901 and a['rules_hash']=='d9bca9e2fa09800d'and a['dll_hash']==read(f/'w3-03/proof.json')['engine'] and b['status']=='ok'and b['exit_code']==0
 g=p(b['support']);assert g.resolve().is_relative_to(d.resolve())and not list(g.glob('Logs/exception*.log'))
 ll=g/'Logs/lua.log';s=ll.read_text(encoding='utf-8-sig')
 assert dig(ll)==b['lua_sha256']and 'BATCH_FAIL'not in s and 'Fatal'not in s
 for filename,stamp in a['map_hashes'].items():
  item,=g.glob('maps/**/cameo_unit_arena/'+filename)
  assert dig(item)==dig(d/'variants/cameo_unit_arena'/filename)==stamp
 assert a['map_hashes']['test.lua']==lua
 code=(d/'variants/cameo_unit_arena/test.lua').read_text()
 script=json.loads(code.splitlines()[1].split(' = ',1)[1].translate(str.maketrans('{}','[]')))
 fix=read(d/'fixtures.json')
 assert canonical(fix)==a['fixtures_sha256']and script==fix and len(fix)==qty
 table=co.defaultdict(dict)
 for r in s.splitlines():
  if not r.strip():continue
  tag,rest=r.split(' ',1);j,val=rest.split(',',1);j=int(j)
  if tag=='DELIVERY_HP':seat,val=val.split(',',1);tag+=seat
  assert j not in table[tag];table[tag][j]=val
 assert all(set(v)==set(range(1,qty+(2 if t=='BATCH_CLEAN'else 1)))for t,v in table.items())
 for v in table['BATCH_CLEAN'].values():
  s1,s2,x,y=map(int,v.split(','));assert s2>=s1+5 and x==y==0
 for j,(r,fx)in enumerate(zip(plan['batches'][0]['records'],fix,strict=True),1):
  role='passive'if purpose=='passive'else ('invalid'if fx[13]=='HoldFire'else'active')
  intent='none'if role=='passive'else'AttackMove'
  v={k:z[j]for k,z in table.items()if k!='BATCH_CLEAN'}
  k,x=fx[0],fx[2];n,m=fx[1],fx[3];faction,enemy=fx[10:12]
  assert k==r['actor_id']and x==r['opponent']and r['gap']==fx[4]==4 and r['orientation']==fx[5] and abs(fx[5])==1
  assert r['owner_factions']==[faction,enemy]and faction in scope_rows[k]['factions'].split('|')and enemy in scope_rows[x]['factions'].split('|')
  assert fx[8:10]==['ArenaA_'+faction,'ArenaB_'+enemy]and v['OWNER_OK']==faction+','+enemy
  assert fx[12]=='AttackAnything'and v['DELIVERY_STANCE_OK']==f'{fx[12]},{fx[13]},{n},{m}'
  assert v['DELIVERY_ORDERS']==f'AttackMove,{intent},{48+fx[5]*2},48,{48-fx[5]*2},48'
  h1,h2=int(scope_rows[k]['hp']),int(scope_rows[x]['hp'])
  assert v['BATCH_INIT']==f'{n},{n*h1},{m},{m*h2},0,0'and v['DELIVERY_PRE']==','.join([str(h1)]*n)+'|'+','.join([str(h2)]*m)
  t,fa,ha,fb,hb,at,bt,la,lb=map(int,v['BATCH_END'].split(','))
  for side,l,h,c,tot in [('A',n,h1,fa,ha),('B',m,h2,fb,hb)]:
   vals=list(map(int,v['DELIVERY_HP'+side].split(',')))
   assert len(vals)==l and all(0<=a<=h for a in vals)and sum(vals)==tot and sum(a>0 for a in vals)==c
  key=k,x,fx[5];assert role not in tests[key]
  tests[key][role]=dict(j=j,positions=v['DELIVERY_POS_PRE'],t=t,opposing_hp=hb,subject_hp=ha,first_out=bt,first_in=at,loss=lb,ended=fb==0,started=n*h1,enemy_start=m*h2,motion=v.get('DELIVERY_PASSIVE_MOTION'))
 links[purpose]=dict(receipt=dig(d/'receipt.json'),path=d.relative_to(ev).as_posix(),plan=z,setup=dig(d/'setup.json'),log=dig(ll),cases=qty,cleanup=qty+1)
print(len(tests),co.Counter(b['passive']['motion']for b in tests.values()))
bound=[]
for (who,vs,side),arms in tests.items():
 assert set(arms)=={'passive','active','invalid'}and len({b['positions']for b in arms.values()})==1
 z=arms['passive'];fail=arms['invalid'];ok=arms['active']
 assert fail['first_in']>=0
 assert z['first_in']==-1 and z['subject_hp']==z['started']and z['first_out']>=0 and z['motion']=='0'
 bound.append(dict(who=who,opponent=vs,side=side,passive_clear=z['ended'],passive_ticks=z['t'],first_contact=z['first_out'],active_cleared=ok['ended'],live_ticks=ok['t'],live_remaining_pct=round(100*ok['opposing_hp']/ok['enemy_start'],2),returned_on_old_order=fail['first_in'],index=[ok['j'],fail['j'],z['j']]))
assert len(bound)==28
for k in sorted({x['who']for x in bound}):
 v=[t for t in bound if t['who']==k];print(k,[(i['passive_ticks'],i['passive_clear'],i['live_remaining_pct'])for i in v])
result=dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),sources=links,rows=bound,limit='Diagnostic delivery only. Same positions and facing for every compared arm. The 28 former HoldFire opponents on AttackMove all damaged the escort, do not use them as passive controls. A stationary opponent is a separate treatment. Same seed with differing combat sequence can diverge. No price or role verdict.')
print(write_one(f/'escort-delivery-verified-01.json',result))
