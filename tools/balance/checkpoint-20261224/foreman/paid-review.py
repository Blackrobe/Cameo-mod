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

r=defe/'progression-paid-run-93138-r2';src=cd/'progression-01';plan0=defe/'progression-paid-plan-93138-r2/plan.json';pre0=defe/'progression-paid-preflight-93138-r2.json'
pre,plan,setup,rc,val=[read(x)for x in [pre0,plan0,r/'setup.json',r/'receipt.json',r/'progression-paid-evidence.json']]
planh=plan.pop('sha256');assert sha(json.dumps(plan,sort_keys=True,separators=(',',':')).encode())==planh==pre['plan_sha256']==setup['plan_sha256']==val['plan_sha256']
assert pre['rules_hash']==setup['rules_hash']==val['rules_hash']=='809ef3a6016d2bce' and setup['dll_hash']==pre['dll_hash']==val['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'
assert rc['status']=='ok' and rc['exit_code']==0 and pre['seed']==setup['seed']==93138 and sha(json.dumps(read(r/'fixtures.json'),separators=(',',':')).encode())==setup['fixtures_sha256']
assert dig(src/'paid.lua')==pre['source_lua_sha256']==pre['checked_lua_sha256']==val['source_lua_sha256']
m,=(r/'variants').glob('*/test.lua');mm=m.parent/'map.yaml';a=mm.read_text(encoding='utf8');assert (src/'paid.lua').read_text(encoding='utf8').strip() in m.read_text(encoding='utf8')
assert all(dig(m.parent/x)==v for x,v in setup['map_hashes'].items())
run=p(rc['support']);assert run.is_relative_to(r) and not list(run.rglob('exception*.log'))
log=run/'Logs/lua.log';assert dig(log)==rc['lua_sha256']==val['lua_sha256'];lines=log.read_text(encoding='utf-8-sig').splitlines()
assert lines[-1]=='[PROGRESS01BATCH] success=true reason=three-mirrors'
results={};total=0
for i,t in enumerate(rows(src/'players.csv')):
 owner=t['owner'];treated=i%2==0;tf=str(treated).lower();u=t['unit'];tech=t['tech'];price=int(scope_rows[u]['cost']);bill=int(scope_rows[tech]['cost']);start=int(t['start_cash'])
 assert owner==f'Multi{i}' and (t['role']=='paid')==treated and setup['factions'][i]==t['faction']
 block=a.split('PlayerReference@'+owner+':',1)[1].split('\n\tPlayerReference',1)[0]
 for s in ['Playable: '+str(i==0),'AllowBots: False','Faction: '+t['faction'],'LockFaction: True']:assert s in block
 raw=[s for s in lines if s.startswith('[PROGRESS01] owner='+owner+' ')];assert raw==val['case_markers'][owner]
 events=[dict(y.split('=',1)for y in x.split()[1:]if '='in y) for x in raw];total+=len(events)
 assert [e['event']for e in events]==['start','fixture','fixture','fixture','missing-radar','order','first','fixture','gate']+(['purchase','paid','repeat']if treated else[])+['order','second','end']
 assert all(x['faction']==t['faction'] and x['treatment']==tf for x in events)
 t0,first,gate,second,end=events[0],events[6],events[8],events[-2],events[-1]
 assert int(t0['bill'])==bill and int(t0['cash'])==start==12345 and t0['ai']=='false' and t0['tech']==tech
 assert t['local_queue']==events[3]['type'] and t['classic_upgrade_producer']==events[7]['type']
 assert all(b['type']==u and int(b['price'])==price for b in [events[5],events[-3]])
 assert events[4]['busy']=='false' and int(first['cash'])==int(gate['cash'])==start-price and gate['radar']=='true'
 assert int(first['debit'])==int(second['debit'])==price and int(second['total'])==price*2+bill*treated
 if treated:
  buy,done,repeat=events[9:12]
  assert buy['busy']=='true' and done['id']==tech and int(done['debit'])==bill and int(done['cash'])==start-price-bill
  assert repeat['busy']=='false' and int(done['tick'])-int(buy['tick'])==int(done['elapsed'])==int(t0['nominal'])+1
 assert second['tech']==end['tech']==tf and end['radar']=='false' and second['count']==end['count']=='2' and int(end['cash'])==start-price*2-bill*treated==val['final_cash'][owner]==int(t['expected_cash'])
 results[owner]=dict(faction=t['faction'],paid=treated,unit=u,upgrade=tech,price=price,bill=bill,final=int(end['cash']),unit_ticks=int(first['elapsed']),upgrade_ticks=int(t0['nominal'])+1 if treated else 0)
 if not treated:assert results[owner]['final']-results[f'Multi{i-1}']['final']==bill
assert total==81 and len(results)==6
obj=dict(path=r.relative_to(ev).as_posix(),preflight=dig(pre0),typed=dig(r/'progression-paid-evidence.json'),receipt=dig(r/'receipt.json'),setup=dig(r/'setup.json'),plan=planh,script=dig(m),log=dig(log),cases=3,measurements=results,scope='Six non-bot seats and three paid-control pairs. Only Multi0 playable, supplied buildings, two paid purchases each. Actual spending, queue gate and retained tech after radar loss verified. Does not measure upgrade value, combat effect or stock human play. First run excluded.')
print(write_one(f/'paid-93138-verified.json',obj))
