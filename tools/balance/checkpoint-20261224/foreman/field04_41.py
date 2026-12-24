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

w=f/'field-build-04';m=f/'field1345';pw=w/'runtime-proof.json';r=read(pw);full=ev/r['runtime'];a=read(w/'expected-yaml.json');d=read(w/'manifest.json');wf=wts/'balance-20261224-economy';tools=wf/'tools/ai';eq=ev/'economy';off=read(m/'match-index.json')
assert dig(pw).startswith('7807d3293bf7')and dig(w/'manifest.json')==r['manifest']
for k,v in off['files'].items():assert dig(m/k)==v
actual=sorted(y for y in (full/'mods/cameo').rglob('*.yaml') if y.relative_to(full/'mods/cameo').parts[0]!='maps')
assert {y.relative_to(full).as_posix():dig(y) for y in actual}==a and len(actual)==779
y=hashlib.sha256()
for t in actual:y.update(t.relative_to(full/'mods/cameo').as_posix().encode()+b'\0'+t.read_bytes())
assert y.hexdigest()==d['candidate_yaml']
assemblies=sorted(full.glob('OpenRA*.dll'))
assert {z.name:dig(z) for z in assemblies}==r['assemblies']and len(assemblies)==15
assert sha(b''.join(z.name.encode()+b'\0'+z.read_bytes() for z in assemblies))==d['dll']==r['dll']
wrap,=eq.glob('field04-tdnod-zerg-*/launch-manifest.json');launch=read(wrap);assert p(launch['runtime'])==full and p(launch['runtime_proof'])==pw
assert launch['candidate_manifest_sha256']==r['manifest'] and launch['runtime_proof_sha256']==dig(pw) and launch['runtime_aggregate_dll_sha256']==r['dll']and launch['common_dll_sha256']==dig(full/'OpenRA.Mods.Common.dll')
assert p(launch['source'])==wf and dig(p(launch['driver_script']))==launch['driver_script_sha256'] and dig(p(launch['map']))==launch['map_sha256']
driver=tools/'run_economy_starts.py';gen=tools/'gen_fransbot_lists.py';groups=[]
parts=rows(m/'sides.csv');actors=rows(m/'actors.csv')
for i,(u,stamp) in enumerate(zip(launch['planned'],launch['completed'],strict=True)):
 idx=u['index'];seat='Multi'+str(i%2); assert idx==41+i and (u['faction'],u['opponent'])==[('td_nod','zerg'),('wc2_orcs','terran')][i//2] and u['reverse']==bool(i%2)
 t,=[o for o in off['proof']if p(o['source_path']).name.startswith('economy_'+str(idx)+'_')]
 src=ev/t['source_path'];assert src.parent==wrap.parent
 path=src/'proof.json';q=read(path)
 assert q['valid']and q['exit_code']==0 and q['side']==seat and q['status']=='ok' and not(q['exceptions'] or q['synthetic_end'])
 assert all(q.get(k)==v for k,v in stamp.items())and q['blocked_seconds']==0
 assert dt.datetime.fromisoformat(q['started_utc'])>dt.datetime.fromisoformat(r['time'])
 for k,z in dict(runtime=full/'OpenRA.Mods.Common.dll',dev=full/'OpenRA.Mods.Cameo.Dev.dll',manifest=full/'mods/cameo/mod.yaml',frans_lists=full/'mods/cameo/ai/fransbot_lists.yaml',generator=gen,map=wf/'mods/cameo/maps'/u['map']).items():assert dig(z)==q[k+'_sha256'],(k,z)
 seats=[x for x in parts if x['uid']==t['uid']];assert len(seats)==2 and all(float(x['insurance'])>0 and str(x['seed'])==str(t['seed']) and int(x['spent'])>0 for x in seats)
 first,=[x for x in seats if x['faction']==u['faction']];opp,=[x for x in seats if x['faction']==u['opponent']]
 assert first['seat']=='seat_'+str(3+i%2)and first['home']==['11,31','87,32'][i%2]and first['opponent']==opp['faction'] and opp['home']==['87,32','11,31'][i%2]
 assert {first['outcome'],opp['outcome']}=={'lost','won'}
 live={};pressure={}
 for z in seats:
  own=[x for x in actors if x['uid']==t['uid']and x['faction']==z['faction']and x['seat_matches_roster']=='True' and x['producer_matches_roster']=='True'and x['actor']in scope_rows and scope_rows[x['actor']]['class']=='combat']
  observed=[x for x in own if 0<int(x['first_queued']or 0)<=int(x['first_ready']or 0)<=int(x['earliest_above_start_count']or 0)]
  live[z['faction']]=sorted(x['actor']for x in observed)
  pressure[z['faction']]=sorted([(x['actor'],int(x['combat_kill_credit']))for x in observed],key=lambda s:-s[1])[:4]
  print(z['faction'],z['outcome'],z['insurance_pct'],len(observed),pressure[z['faction']][:2])
 groups.append(dict(uid=t['uid'],run=src.name,driver=dig(driver),source=dig(path),seed=t['seed'],started=q['started_utc'],startup=q['startup_seconds'],seconds=q['elapsed_seconds'],seats=seats,observed=live,pressure=json.loads(json.dumps(pressure)),stat_hashes=t['sources']))
assert len(set(g['seed']for g in groups))==len(groups)==4
dst=f/'field04-image-use-41-44.json'
print(write_one(dst,dict(asof=dt.datetime.now(dt.timezone.utc).isoformat(),image=dig(pw),build=d['candidate_yaml'],wrapper=dig(wrap),match_index=dig(m/'match-index.json'),groups=groups,limits='Verified builds, seats, homes, spend and ordered production signals. Assisted income, independent seeds. No causal inference from wins or attributed damage to a particular upgrade.')))
