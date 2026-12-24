from pathlib import Path as p
import hashlib, json, re, csv, datetime as dt, collections as co
ev=p(__file__).resolve().parent.parent
def sha(data):return hashlib.sha256(data).hexdigest()
wts=p.home()/'repo/Cameo-mod-worktrees'
f=ev/'foreman';cd=ev/'combat-coverage'
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 assert z.is_file()
 prev=read(z)
 for k in ('at','utc','asof'):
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

w=f/'field-build-04';m=f/'field1312';pw=w/'runtime-proof.json';r=read(pw);full=ev/r['runtime'];a=read(w/'expected-yaml.json');d=read(w/'manifest.json');wf=wts/'balance-20261224-economy';tools=wf/'tools/ai';eq=ev/'economy';off=read(m/'match-index.json')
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

wrap,=eq.glob('field04-*/launch-manifest.json');launch=read(wrap);assert p(launch['runtime'])==full and p(launch['runtime_proof'])==pw
assert launch['manifest_sha256']==r['manifest'] and launch['runtime_proof_sha256']==dig(pw) and launch['candidate_yaml_sha256']==d['candidate_yaml']
assert launch['runtime_aggregate_dll_sha256']==r['dll']and launch['common_dll_sha256']==dig(full/'OpenRA.Mods.Common.dll')
driver=tools/'run_economy_starts.py';gen=tools/'gen_fransbot_lists.py';groups=[]
parts=rows(m/'sides.csv');actors=rows(m/'actors.csv');subjects=('cabal_rocketcyborg','cabal_dissolver')
for i,u in enumerate(launch['planned']):
 idx=u['index'];seat='Multi'+str(i%2); assert idx==37+i and u['faction']=='cabal' and u['reverse']==bool(i%2)
 t,=[o for o in off['proof']if p(o['source_path']).name.startswith('economy_'+str(idx)+'_')]
 src=ev/t['source_path'];assert src.parent==wrap.parent
 path=src/'proof.json';q=read(path)
 assert q['valid']and q['exit_code']==0 and q['side']==seat and q['status']=='ok' and not(q['exceptions'] or q['synthetic_end'])
 assert dt.datetime.fromisoformat(q['started_utc'])>dt.datetime.fromisoformat(r['time'])
 for k,z in dict(runtime=full/'OpenRA.Mods.Common.dll',dev=full/'OpenRA.Mods.Cameo.Dev.dll',manifest=full/'mods/cameo/mod.yaml',frans_lists=full/'mods/cameo/ai/fransbot_lists.yaml',generator=gen,map=wf/'mods/cameo/maps'/u['map']).items():assert dig(z)==q[k+'_sha256'],(k,z)
 seats=[x for x in parts if x['uid']==t['uid']];assert len(seats)==2 and all(float(x['insurance'])>0 and str(x['seed'])==str(t['seed']) for x in seats)
 ix,=[x for x in seats if x['faction']=='cabal']; assert ix['seat']=='seat_'+str(3+i%2) and ix['home']==['11,45','90,24','11,31','87,32'][i]and ix['outcome']=='won' and ix['opponent']==u['opponent']
 opp,=[x for x in seats if x['faction']==u['opponent']];assert opp['seat']=='seat_'+str(4-i%2) and opp['home']==['90,24','11,45','87,32','11,31'][i] and opp['outcome']=='lost'
 owned=[x for x in actors if x['uid']==t['uid'] and x['faction']=='cabal']
 ups={x['actor']:int(x['first_ready']) for x in owned if x['actor'].startswith('cabal_upgrade_')and x['first_ready']};assert ups
 live=[{k:x[k] for k in ('actor','first_ready','first_queued','earliest_above_start_count','created','lost','combat_kill_credit','kill_credit','first_opposing_contact','first_contact_after_ready','seat_matches_roster','producer_matches_roster')} for x in owned if x['actor']in subjects]
 assert len(live)==2 and all(0<int(x['first_queued'])<int(x['first_ready'])<=int(x['earliest_above_start_count'])<min(ups.values()) and x['seat_matches_roster']==x['producer_matches_roster']=='True' for x in live)
 groups.append(dict(uid=t['uid'],run=src.name,launch=wrap.name,driver=dig(driver),source=dig(path),seed=t['seed'],started=q['started_utc'],seats=seats,actors=live,ready_upgrades=ups,stat_hashes=t['sources']))
assert len(set(g['seed']for g in groups))==len(groups)==4
dst=f/'field04-image-use-37-40.json'
print(write_one(dst,dict(asof=dt.datetime.now(dt.timezone.utc).isoformat(),image=dig(pw),build=d['candidate_yaml'],wrapper=dig(wrap),match_index=dig(m/'match-index.json'),groups=groups,limits='Reconciled runtime files, launch references and game hashes. Different seeds and income subsidies on both sides. Production and live counts before first observed CABAL upgrade in each match. No control of rank, direct shot-to-upgrade attribution or proof that targeting repairs caused the four wins.')))
for who in subjects:
 z=[x for g in groups for x in g['actors']if x['actor']==who];print(who,[sum(int(u[k])for u in z)for k in ['created','lost','combat_kill_credit','kill_credit']])
