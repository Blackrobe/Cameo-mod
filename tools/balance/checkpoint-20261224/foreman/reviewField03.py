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

w=f/'field-build-03';m=f/'field1223';pw=w/'runtime-proof.json';r=read(pw);full=ev/r['runtime'];a=read(w/'expected-yaml.json');d=read(w/'manifest.json');wf=wts/'balance-20261224-economy';tools=wf/'tools/ai';eq=ev/'economy';off=read(m/'match-index.json')
assert dig(pw).startswith('1087f52c89d3')and dig(w/'manifest.json')==r['manifest']
for k,v in off['files'].items():assert dig(m/k)==v
actual=sorted(y for y in (full/'mods/cameo').rglob('*.yaml') if y.relative_to(full/'mods/cameo').parts[0]!='maps')
assert {y.relative_to(full).as_posix():dig(y) for y in actual}==a and len(actual)==779
y=hashlib.sha256()
for t in actual:y.update(t.relative_to(full/'mods/cameo').as_posix().encode()+b'\0'+t.read_bytes())
assert y.hexdigest()==d['candidate_yaml']
assemblies=sorted(full.glob('OpenRA*.dll'))
assert {z.name:dig(z) for z in assemblies}==r['assemblies']and len(assemblies)==15
assert sha(b''.join(z.name.encode()+b'\0'+z.read_bytes() for z in assemblies))==d['dll']==r['dll']
wrap=eq/'run_full_ixian_asian_borderduel_field03_20261224T0515Z.py';code=wrap.read_text(encoding='utf-8-sig')
assert "runtime=root/'foreman/runtime-field-build-03'" in code and 'economy.run(source,runtime,output,faction,opponent,reverse,None,index,full=True)' in code
driver=tools/'run_economy_starts.py';gen=tools/'gen_fransbot_lists.py';groups=[]
parts=rows(m/'sides.csv');actors=rows(m/'actors.csv')
for idx,seat,ihome in [(35,'Multi0','11,31'),(36,'Multi1','87,32')]:
 t,=[o for o in off['proof']if p(o['source_path']).name.startswith('economy_'+str(idx)+'_')]
 src=ev/t['source_path'];assert src.parent.name in code and src.parent.parent==eq
 path=src/'proof.json';q=read(path);assert q['valid']and q['exit_code']==0 and q['side']==seat and q['status']=='ok' and not(q['exceptions'] or q['synthetic_end'])
 assert dt.datetime.fromisoformat(q['started_utc'])>dt.datetime.fromisoformat(r['time'])
 for k,z in dict(runtime=full/'OpenRA.Mods.Common.dll',dev=full/'OpenRA.Mods.Cameo.Dev.dll',manifest=full/'mods/cameo/mod.yaml',frans_lists=full/'mods/cameo/ai/fransbot_lists.yaml',generator=gen,map=wf/'mods/cameo/maps/Border Duel.oramap').items():assert dig(z)==q[k+'_sha256']
 seats=[x for x in parts if x['uid']==t['uid']];assert len(seats)==2 and all(float(x['insurance'])>0 and x['map']=='Border Duel' for x in seats)
 ix,=[x for x in seats if x['faction']=='ixian'];assert ix['home']==ihome and ix['outcome']=='won'
 live=[{k:x[k] for k in ('actor','first_ready','first_queued','earliest_above_start_count','created','lost','combat_kill_credit','first_opposing_contact')} for x in actors if x['uid']==t['uid'] and x['actor']in ('ixian_rockettrooper','ixian_twinrockettrooper') and x['faction']=='ixian']
 assert len(live)==2 and all(x['first_ready']and x['first_queued']and int(x['first_ready'])<int(x['first_queued']) for x in live)
 groups.append(dict(uid=t['uid'],run=src.name,launch=wrap.name,driver=dig(driver),source=dig(path),seed=t['seed'],started=q['started_utc'],seats=seats,actors=live,stat_hashes=t['sources']))
assert groups[0]['seed']!=groups[1]['seed']
dst=f/'field03-image-use-35-36.json'
print(write_one(dst,dict(asof=read(dst)['asof']if dst.exists()else dt.datetime.now(dt.timezone.utc).isoformat(),image=dig(pw),build=d['candidate_yaml'],wrapper=dig(wrap),match_index=dig(m/'match-index.json'),groups=groups,limits='Runtime and launch sources plus recorded hashes and seat outcomes. No live memory inspection. Both seats subsidized, independent seeds, both launchers ready before first queue event. No causal win, acquisition, price or unassisted claims.')))
