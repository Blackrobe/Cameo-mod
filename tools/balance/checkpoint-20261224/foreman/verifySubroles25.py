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

hark='harkonnen_sardaukar';heavy='ra1_soviets_heavytank';who=[hark,heavy];data={i:{} for i in who};src={};stocks={}
intk=read(f/'intake/harkonnen-death-01/applied.json')
for label in ('w3-07','w3-08','w3-12'):
 z=f/label;p0=read(z/'proof.json');p1=snapshot(label);rounds=rows(z/'rounds.csv')
 assert p0['file_delta']==({}if label=='w3-08'else intk['paths'])
 src[label]=dig(z/'proof.json')
 for x in p1:
  k=x['subject'];rid=x['target']
  if k not in who:continue
  assert rid not in data[k]
  q=[t for t in rounds if t['actor_id']==k and t['opponent']==rid]
  assert len(q)==4 and {(int(t['gap']),int(t['orientation']))for t in q}=={(4,-1),(4,1),(12,1),(12,-1)}
  assert all(t['subject_stance']==t['opponent_stance']=='AttackAnything' and t['log_sha256']==p0['log'] for t in q)
  vals=[float(t['margin_pct'])for t in q]
  c1,c2=int(x['spend']),int(x['enemy_spend']);assert min(c1,c2)>0 and abs(c1-c2)*100<=min(c1,c2)*5
  data[k][rid]=dict(pack=label,role=x['role'],budget=[c1,c2],outcomes=dict(co.Counter(t['outcome']for t in q)),bounds=[min(vals),max(vals)],adverse=[t['outcome']for t in q if t['gap']=='12'])
for k in who:
 z=cd/('decisions/'+k+'-002.json');v=read(z)
 assert v['decision']=='retain' and v['stage']=='ground_role_only'and v['price_status']=='provisional' and len(data[k])==12
 stocks[k]=dict(source=dig(z),price=v['price'],reason=v['reason'],limits=v['risks'])
def check(name,keys,expect,floor):
 for t in keys:
  r=data[name][t];assert r['outcomes']=={expect:4}and (r['bounds'][0]if expect=='won'else-r['bounds'][1])>=floor,(name,t,r)
check(hark,['td_gdi_battletank','td_nod_lighttank','ts_gdi_wolverine','ts_nod_attackbuggy','td_gdi_humvee','td_nod_buggy'],'won',56.54)
check(hark,['td_gdi_minigunner','td_nod_minigunner'],'lost',41.36)
assert data[hark]['tkm_rifleman']['outcomes']==dict(timeout=4)and data[hark]['ts_gdi_lightinfantry']['outcomes']==dict(won=4)
check(heavy,['ts_gdi_wolverine','td_nod_lighttank','td_gdi_humvee','td_nod_buggy'],'won',33.14)
check(heavy,['scrin_disintegrator','tkm_rocketeer','army_bazooka','ts_nod_rocketinfantry'],'lost',34.71)
assert data[heavy]['td_gdi_battletank']['outcomes']==dict(won=1,lost=2,timeout=1)
assert data[heavy]['corrino_sardaukar_javelin']['outcomes']==dict(won=1,timeout=3)
details=dict(n_tests=96,groups=data,worker=stocks,proof=src,scope='Ground role evidence. 4/12 cells and reversed approaches, current typed Harkonnen death. Mixed Battle Tank outcomes remain exposed. Tank identity uses the active vehicle tooltip over the stale anti-infantry inference. No approved price or faction.')
issue_record(25,'ground-roles','ground-hark-soviet.json',details,[('primary_combat',hark,'role','Retain anti-vehicle role vs six classes of opponent. TS rifles reversed, TKM timed out. Anti-air, peer dominance, price, ordinary production, promotion and manual play open.'),('primary_combat',heavy,'role','Retain anti-vehicle function against lighter mobile targets. No general tank supremacy. Battle Tank, Javelin, Hammer, aircraft, screens, value, promotion and human controls open.')])
