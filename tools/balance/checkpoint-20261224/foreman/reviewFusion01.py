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

import difflib
q=cd/'fusion-01';plan=read(q/'plan.json');runtime=f/'field-build-03/runtime-proof.json';rp=read(runtime)
assert dig(q/'plan.json')=='8b9b018779804e1665725e7d44505ec208e6f8894c3635fb91e4e175eac00eef'and dig(runtime).startswith('1087f52c89d3')
assert dig(f/'field03-image-use-35-36.json').startswith('0e240ca95ef9133c')
evidence=[];shots={}
for n,time in [(3,'0536'),(4,'0540')]:
 z=eco/('fusion01-nonbot-queue-probe-20261224T'+time+'Z');script=f'fusion-{n}.lua'
 proof=z/f'fusion-{n}-proof.json';doc=read(proof)
 assert doc['status']=='ok'and doc['exit_code']==0 and doc['exceptions']==[]and doc['reactor_count']==n
 assert p(doc['runtime'])==ev/rp['runtime']and doc['runtime_proof_sha256']==dig(runtime)
 src=next((z/'variants').iterdir());launch,=[m.parent for m in (z/'games').rglob(script)];log,=(z/'games').rglob('lua.log');replay,=(z/'games').rglob('*.orarep')
 seeds={int(k)for k in re.findall(rb'RandomSeed:[ \t]*(-?\d+)',replay.read_bytes())};assert len(seeds)==1
 for name,stem in [('map.yaml','map'),('rules.yaml','rules'),('map.bin','map_bin'),(script,'guarded_script')]:assert dig(src/name)==dig(launch/name)==doc[stem+'_sha256']
 assert dig(q/script)==doc['source_script_sha256']==plan['scripts'][script]
 before=(q/script).read_text().splitlines();guarded=(launch/script).read_text().splitlines()
 assert guarded[:70]+guarded[100:104]+guarded[105:]==before and guarded[104].startswith('  log("seats", "p="') and dig(launch/script).startswith({3:'7ea3e644dfe02525',4:'a2ef1ce1af8a1f66'}[n])
 rule=(launch/'rules.yaml').read_text();assert all(k in rule for k in ['-SpawnStartingUnits:', '-CrateSpawner:', 'Default: multipleproductionqueues', 'DefaultCash: 12345', 'Scripts: '+script, 'Locked: True'])
 assert dig(launch/'map.yaml').startswith('99e986506d3844cb') and dig(launch/'map.bin').startswith('8470dc410bf09658')
 lines=[s for s in log.read_text(encoding='utf-8-sig').splitlines()if '[FUSION01]' in s];assert lines==doc['markers'] and len(lines)==45+3*n
 trace=[dict(re.findall(r'([\w-]+)=([^ ]+)',s))for s in lines]
 assert all(u['n']==str(n)for u in trace) and all(int(u['tick'])<=int(v['tick'])for u,v in zip(trace,trace[1:]))
 assert lines[0].endswith('p=Multi0/scrin/bot=false q=Multi1/ts_nod/bot=false reactor-count='+str(n)+' initial-owned=0 terrain-clear=1485/1485')
 def get(name):return [t for t in trace if t['event']==name]
 def one(name):
  r,=get(name);return r
 assert one('end')['success']=='true'and trace[-1]['reason']=='complete' and trace[-1]['phase']=='restored'
 assert {u['label']:u['busy']for u in get('order')}=={k:('true'if k in ('buy-upgrade','escort-after-transform','buy-replacement','buy-advanced')else 'false')for k in ('locked-fusion','locked-advanced','buy-upgrade','old-plant-denied','repeat-denied','escort-after-transform','no-reactor-denied','buy-replacement','buy-advanced')}
 assert all(r['busy']==r['expected'] for r in get('order')) and len(get('order'))==9
 assert (one('tech')['elapsed'],one('tech')['debit'],one('escort')['elapsed'],one('escort')['debit'])==('1201','2000','251','500')
 assert {r['id']:(r['amount'],r['elapsed'])for r in get('debit')}=={'ts_nod_advancedpowerplant':('1200','300'),'scrin_fusion_reactor':('800','360')}
 assert [(r['hp'],r['max'],r['output'])for r in get('transfer')]==[('180000','240000','450')]+[('240000','240000','450')]*(n-1)
 assert [(int(r['x']),int(r['y']))for r in get('transfer')]==[(7,i*5+7)for i in range(n)]
 assert tuple(map(int,[one('damage')[k]for k in ['hpS','hpT','powerS','powerT']]))==(135499,90333,225,135)
 stats={}
 for label,count,basic,cashS,cashT,extra in [('full',0,n,12345,12345,0),('injured',0,n,12345,12345,-45),('before',0,n,12345,12345,-45),('converted',n,0,10345,12345,-45),('escorted',n,0,9845,12345,-45),('lost-center',n,0,9845,12345,-45),('lost-one',n-1,0,9845,12345,-45),('lost-all',0,0,9845,12345,-45),('paid-queues',0,0,9045,11145,-45),('fixture-output',1,0,9045,11145,315)]:
  r=one(label);stats[label]=r
  vals=[int(r[u])for u in ('fusion','basic','cashS','cashT','supplyS','supplyT','resS','resT','nodPlants')]
  assert vals==[count,basic,cashS,cashT,100+225*basic+450*count,100+180*n+extra,0,0,n],(label,vals)
  assert r['prerequisite']==('true'if basic+count else 'false')and r['tech']==('false'if basic else 'true') and r['stateS']==r['stateT']=='Normal'
 assert one('lost-center')['nerve']=='false'and one('converted')['nerve']=='true'
 evidence.append(dict(reactors=n,source=dig(proof),log=dig(log),arm=dig(launch/script),seed=next(iter(seeds)),replay=dig(replay),map=dig(launch/'map.yaml'),rules=dig(launch/'rules.yaml'),stats=stats,orders=get('order'),extra_power=n*225,credit_advantage_if_nerve_sunk=n*600-2000))
field=f/'field1223';meta=read(field/'match-index.json')
for name in ('events.csv','sides.csv'):assert dig(field/name)==meta['files'][name]
events={(z['uid'],z['seat'],z['actor']):z for z in rows(field/'events.csv') if z['faction']=='scrin'}
sides={(z['uid'],z['seat']):z for z in rows(field/'sides.csv')if z['faction']=='scrin'}
ordinary=rows(q/'ordinary.csv');assert len(ordinary)==len(sides)==9 and {(v['uid'],v['seat'])for v in ordinary}==set(sides)
for z in ordinary:
 k=z['uid'],z['seat'];s=sides[k]
 assert all(z[x]==s[x]for x in ['opponent','map','insurance_pct']) and float(s['insurance_pct'])>0
 for id,col,key in [('scrin_reactor','first_placed','first_basic'),('scrin_nerve_center','first_placed','nerve'),('scrin_upgrade_fusion_reactor','first_queued','queued'),('scrin_upgrade_fusion_reactor','first_ready','ready'),('scrin_fusion_reactor','first_placed','first_fusion_placement')]:
  assert events.get((*k,id),{}).get(col,'')==z[key],(k,id,col,z[key],events.get((*k,id)))
 assert int(z['first_basic'])<int(z['nerve'])<int(z['queued'])<int(z['ready']) and int(z['ready'])-int(z['queued'])==int(z['ready_minus_queue'])
assert sorted(int(t['ready_minus_queue']) for t in ordinary)[-1]==13516 and sum(1204<=int(z['ready_minus_queue'])<=1205 for z in ordinary)==8
assert sum(bool(z['first_fusion_placement']) for z in ordinary)==6
doc=dict(inputs=dig(q/'plan.json'),field=dig(field/'match-index.json'),runtime=dig(runtime),author=dig(q/'analysis.json'),scenarios=evidence,ordinary=ordinary,limits='Preplaced infrastructure and paid queue debits are separate. No authenticated placement after the scripted debit. All ordinary seats subsidized. Nominal research requires Nerve Center, pays off in power costs at 4 surviving basic plants if gate already built and power needed. Nine ordinary seats include a mirror. One 13516-tick delay must remain visible.')
dest=f/'fusion-verified-01.json'
if dest.exists():assert read(dest)==doc
else:write_one(dest,doc)
print(dig(dest),[(w['seed'],w['credit_advantage_if_nerve_sunk']) for w in evidence])
