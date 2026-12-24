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

z=ev/'defenses/direct-siege-screen-93121-r3'
planfile=z.parent/'siege-screen-plan-r3/plan.json'
plan=read(planfile)
a=read(z/'setup.json');b=read(z/'receipt.json')
claim=plan.pop('sha256');assert claim==a['plan_sha256']==sha(json.dumps(plan,sort_keys=True,separators=(',',':')).encode())
assert a['seed']==93121 and a['factions']==['scrin','ts_nod']and b['exit_code']==0 and b['status']=='ok'
support=p(b['support']);assert support.resolve().is_relative_to(z.resolve())and not list(support.glob('Logs/exception*.log'))
log=support/'Logs/lua.log';assert b['lua_sha256']==dig(log)=='5e1a2926212ca29525bffb22847822ec4e0820fa0afc6c606b08a2649805937e'
s=log.read_text(encoding='utf-8-sig');assert 'BATCH_FAIL' not in s and 'Fatal' not in s
prev=read(f/'siege-93120-explicit.json')['runtime']['paired']
assert a['dll_hash']==prev['dll']and a['rules_hash']==prev['regular'][:16]
assert a['map_hashes']['test.lua']=='0dd0d32e195a280c2cb040a26211c021e5942da642e6453a989fa9a07d084367'
for q,hsh in a['map_hashes'].items():
 src,=support.glob('maps/**/cameo_unit_arena/'+q);assert dig(src)==dig(z/'variants/cameo_unit_arena'/q)==hsh
tt=(z/'variants/cameo_unit_arena/test.lua').read_text();assert tt.count('.Attack(target,true,true)')==1 and 'screen=team("ts_nod_lightinfantry"'in tt
mp=(z/'variants/cameo_unit_arena/map.yaml').read_text()
for k,v,foe in (('ArenaA_scrin','scrin','ArenaB_ts_nod'),('ArenaB_ts_nod','ts_nod','ArenaA_scrin')):
 block=mp.split('PlayerReference@'+k+':',1)[1].split('PlayerReference@')[0]
 assert all(t in block for t in ('Name: '+k,'Faction: '+v,'LockFaction: True','Enemies: '+foe))
def binds(key,n=8):
 q=[i.split(' ',1)[1]for i in s.splitlines()if i.startswith(key+' ')]
 assert len(q)==n, (key,len(q))
 assert [int(x.split(',')[0])for x in q]==list(range(1,n+1))
 return {i+1:v.split(',',1)[1]for i,v in enumerate(q)}
c=binds('BATCH_CLEAN',9)
for item in c.values():
 v=list(map(int,item.split(',')));assert v[1]-v[0]>=5 and v[2:]==[0,0]
hsets={k:binds(k) for k in 'OWNER_OK BATCH_INIT SIEGE_PRE SIEGE_POS_PRE SIEGE_STANCE_OK SIEGE_ORDER SIEGE_FIRST_TARGET SIEGE_ATTACKER_HP SIEGE_SCREEN_HP SIEGE_RESULT BATCH_END'.split()}
fx=read(z/'fixtures.json');rr=read(z/'actor_receipts.json');assert sha(json.dumps(fx,sort_keys=True,separators=(',',':')).encode())==a['fixtures_sha256']
results=[]
for j,(pln,q,ar)in enumerate(zip(plan['batches'][0]['records'],fx,rr,strict=True),1):
 n=0 if j<5 else 5;gap=4 if (j-1)%4<2 else 12;sign=1 if j%2 else -1
 label='screen'if n else'open';x2=48+gap*sign//2;x1=48-gap*sign//2
 assert q==['scrin_disintegrator',8,'ts_nod_powerplant',1,gap,sign,'inf','fixed','ArenaA_scrin','ArenaB_ts_nod','scrin','ts_nod',label,n,120000,16000,18750]
 assert all(ar[k]==v for k,v in pln.items())and not ar['repair']and not ar['replacement']
 assert (ar['cost'],ar['count'],ar['screen_count'],ar['total_target_spend'])==(150,8,n,600+120*n)
 g={k:v[j]for k,v in hsets.items()}
 assert g['OWNER_OK']=='scrin,ts_nod'and g['BATCH_INIT']=='8,150000,1,120000,0,0'
 assert g['SIEGE_PRE']=='120000,'+','.join(['18750']*8)+'|'+','.join(['16000']*n)
 pos,place=g['SIEGE_POS_PRE'].rsplit(',',1);assert place==str(x2)+':48'
 def pp(s):return [tuple(map(int,i.split(':'))) for i in s.split(';') if i]
 left,right=map(pp,pos.split('|'));assert len(left)==8 and len(right)==n
 assert [v[1]//1024 for v in left]==[x1]*7+[x1-sign] and all(i[1]//1024==x2-sign*2 for i in right)
 assert g['SIEGE_STANCE_OK']==f'Defend,8,{n},HoldFire->Defend'
 assert g['SIEGE_ORDER']==f'scrin_disintegrator,ts_nod_powerplant,8,ts_nod_powerplant,120000,{x2},48,{n}'
 first,h0,h1=map(int,g['SIEGE_FIRST_TARGET'].split(','));assert h0==120000 and 0<h1<h0 and (h0-h1)%2695==0
 hp=list(map(int,g['SIEGE_ATTACKER_HP'].split(',')));assert len(hp)==8 and all(0<=x<=18750 for x in hp)
 assert g['SIEGE_SCREEN_HP']==','.join(['16000']*n)
 t=num=ar['result']; names=('ticks','survived','hp','enemy_survived','enemy_hp','first_hurt','enemy_first_hurt','first_loss','enemy_first_loss')
 assert [int(x)for x in g['BATCH_END'].split(',')]==[num[k]for k in names]
 assert num['hp']==sum(hp) and num['survived']==sum(v>0 for v in hp) and num['enemy_first_hurt']==first
 assert g['SIEGE_RESULT']==','.join(map(str,[label,120000,num['enemy_hp'],first,num['enemy_first_loss'],8,num['survived'],sum(hp),n,n*16000,num['ticks']]))
 assert (num['enemy_hp']==0)==(num['outcome']=='won')
 if not n:assert num['hp']==150000 and num['outcome']=='won'
 results.append(dict(i=j,case=label,opposing_spend=600+n*120,gap=gap,side=sign,attacker_positions=left,damage_at_first=120000-h1,rifles=right,rifle_hp=n*16000,outcome=num))
assert len(results)==8
for i in range(4):
 x,y=results[i],results[i+4]
 assert x['attacker_positions']==y['attacker_positions'] and x['outcome']['enemy_first_hurt']==y['outcome']['enemy_first_hurt']
assert [q['outcome']['enemy_hp']for q in results[4:]]==[1420,0,49930,12200]
proof=dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),seed=93121,setup=dig(z/'setup.json'),engine=a['dll_hash'],inputs=dig(z/'receipt.json'),raw=dig(log),plan=claim,actors=dig(z/'actor_receipts.json'),path=z.relative_to(ev).as_posix(),prior=dig(f/'siege-93120-explicit.json'),results=results,scope='Eight 150 attackers with an explicit order against one 600 plant. Guarded with 600 infantry makes 1200 vs 1200. Unprotected controls are deliberately unequal. Same disintegrator starts within each guard/control pair. Target is 2x2 placed by top-left. Cross-side differences are not solely facing. No repair, reinforcements or manual micro. Two failed setups excluded.')
print(write_one(f/'siege-screen-93121-verified.json',json.loads(json.dumps(proof))))
