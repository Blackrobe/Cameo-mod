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

lab=f/'field-build-05';pr=lab/'runtime-proof.json';rpm=read(pr);tree=ev/rpm['runtime'];manifest=lab/'manifest.json';gv=read(manifest);yp=lab/'expected-yaml.json';yl=read(yp)
assert dig(pr)=='9ebd1d599e7079f83365c17acd6993b387c7f5064f9fe14b11d00b34d9a61919'
assert dig(manifest)==rpm['manifest']=='048cf7ab5ff6ee6cc7b3f4ba705c01eac0931694e787622898d65788661676a0'
expected=root.parent/'Cameo-mod-worktrees/balance-20261224-economy'
expected=(wts/'balance-20261224-economy').resolve()
assert {z.relative_to(tree).as_posix():dig(z)for z in (tree/'mods/cameo').rglob('*.yaml') if z.relative_to(tree/'mods/cameo').parts[0]!='maps'}==yl and len(yl)==779
assemblies=sorted(tree.glob('OpenRA*.dll'));assert len(assemblies)==15 and rpm['assemblies']=={v.name:dig(v)for v in assemblies} and sha(b''.join(v.name.encode()+b'\0'+v.read_bytes() for v in assemblies))==rpm['dll']
agg=hashlib.sha256()
for z in sorted((tree/'mods/cameo').rglob('*.yaml')):
 if z.relative_to(tree).as_posix()in yl:agg.update(z.relative_to(tree/'mods/cameo').as_posix().encode()+b'\0'+z.read_bytes())
assert agg.hexdigest()==gv['candidate_yaml'] and agg.hexdigest().startswith('7826d0e21b961307')
def read_run(sample,u,folder):
 cohort=sample['run'];lg=p(cohort['logs']);assert lg.resolve().is_relative_to(folder)
 proof,=[s for s in lg.parents if (s/'proof.json').is_file() and s.is_relative_to(folder)];rp=proof/'proof.json';data=read(rp)
 assert all(data.get(j)==v for j,v in cohort.items())
 assert data['status']=='ok'and data['valid'] and data['exit_code']==0 and not data['exceptions'] and not data['synthetic_end']
 assert not list(lg.glob('exception*.log'))and not re.search('Uncaught CLR exception|Fatal Lua Error',(lg/'lua.log').read_text('utf-8-sig'))
 pin=u['seed'];assert pin==sample['seed_requested']==sample['seed_server']==sample['seed_replay']['seed']and sample['seed_verified']
 played=p(sample['seed_replay']['path']);assert played.resolve().is_relative_to(proof) and dig(played)==sample['seed_replay']['sha256']
 raw=played.read_bytes();rol=[int(z)for z in re.findall(rb'\bRandomSeed:\s*(-?\d+)\s',raw)]
 assert len(rol)>=2 and set(rol)=={pin}and re.findall(r'CAMEO DEV SEED pinned - RandomSeed=(-?\d+)',(lg/'server.log').read_text('utf-8-sig'))==[str(pin)]
 assert data['side']==('Multi1'if u['reverse'] else'Multi0') and data['faction']==u['faction'] and data['opponent']==u['opponent']
 for item,key in [('OpenRA.Mods.Common.dll','runtime'),('OpenRA.Mods.Cameo.Dev.dll','dev'),('mods/cameo/mod.yaml','manifest'),('mods/cameo/ai/fransbot_lists.yaml','frans_lists')]:assert data[key+'_sha256']==dig(tree/item)
 assert data['map_sha256']==dig(expected/'mods/cameo/maps'/u['map'])==dig(tree/'mods/cameo/maps'/u['map'])
 assert data['generator_sha256']==dig(expected/'tools/ai/gen_fransbot_lists.py')
 match=lg/'cameo-ai-matches.jsonl';obs=[json.loads(s)for s in match.open(encoding='utf-8-sig')if s.strip()];assert len(obs)==2
 obs.sort(key=lambda x:x['player']['seat']);uid=obs[0]['game_uid'];assert uid.encode()in raw and obs[0]['map_uid'].encode()in raw and len({x['game_uid']for x in obs})==1
 assert [x['player']['seat']for x in obs]==['seat_3','seat_4']and[x['player']['faction']for x in obs]==[u['side_a'],u['side_b']]
 assert all(x['player']['bot_type']=='hard' and x['player']['handicap']==0 for x in obs)
 place=lg/'cameo-ai-placements.jsonl';placed=[json.loads(line)for line in place.open(encoding='utf-8-sig')];assert {q['game_uid']for q in placed}=={uid}and {q['seed']for q in placed}=={pin}
 hl=lg/'cameo-ai-economy-health.jsonl';done=[json.loads(s)for s in hl.open(encoding='utf-8-sig') if '"complete":true'in s]
 assert {v['player']for v in done if v['game_uid']==uid and v['complete'] and v['dropped']==0}=={'Multi0','Multi1'}
 scores=[dict(seat=x['player']['seat'],owner=x['player']['faction'],home=x['player']['home'],outcome=x['player']['outcome'],income=x['stats']['resources_earned'],spend=x['stats']['resources_spent'])for x in obs]
 print(u['index'],pin,[x['owner']+' '+x['outcome']+' '+x['home']for x in scores],len(rol),'seeds',data['startup_seconds'],data['elapsed_seconds'])
 return dict(uid=uid,sequence=u['index'],map=u['map'],map_hash=data['map_sha256'],ticks=obs[0]['duration_ticks'],seed=pin,reverse=u['reverse'],home=scores,startup=data['startup_seconds'],wall=data['elapsed_seconds'],hashes={z.relative_to(proof).as_posix():dig(z)for z in [rp,played,match,lg/'server.log',hl,place]},source=proof.relative_to(ev).as_posix(),seed_mentions=len(rol))
name=sys.argv[1];criteria=[int(n)for n in sys.argv[2:]];assert re.fullmatch('[a-z0-9-]+',name)
groups=[];wrappers={}
for q in sorted(eco.glob('field05-*/launch-manifest.json')):
 launcher=read(q);idx={i['index']:i for i in launcher['planned']}
 if not set(criteria).intersection(idx):continue
 sf=p(launcher['source']);assert sf.resolve()==expected and p(launcher['runtime_proof'])==pr and p(launcher['runtime'])==tree and dig(pr)==launcher['runtime_proof_sha256']and launcher['driver_script_sha256']==dig(p(launcher['driver_script']))
 assert launcher['expected_yaml_sha256']==dig(yp) and launcher['verified_yaml_files']==len(yl) and launcher['runtime_aggregate_dll_sha256']==rpm['dll']
 for sample in launcher['completed']:
  track=re.search(r'economy_0*(\d+)_',sample['run']['logs']);assert track
  no=int(track[1])
  if no not in criteria:continue
  record=read_run(sample,idx[no],q.parent);groups.append(record);wrappers[q.relative_to(ev).as_posix()]=dig(q)
assert sorted(criteria)==sorted(r['sequence']for r in groups)and len(set(x['uid'] for x in groups))==len(groups)
reverse_pairs={}
for seed in {s['seed'] for s in groups}:
 pair=sorted([s for s in groups if s['seed']==seed],key=lambda x:x['reverse'])
 if len(pair)==1:continue
 a,b=pair;assert a['reverse']==False and b['reverse']==True and a['map_hash']==b['map_hash']and [x['owner']for x in a['home']]==[x['owner']for x in reversed(b['home'])] and [x['home']for x in a['home']]==[x['home']for x in b['home']]
 assert len(set(y['home']for y in a['home']))==2
 reverse_pairs[str(seed)]=[x['uid']for x in pair]
print(write_one(f/(name+'.json'),dict(image=dig(pr),yaml=agg.hexdigest(),drivers=wrappers,rows=groups,pairs=reverse_pairs,scope='Identity, seed, side swap and full run health. Same seed is not same microstate. Subsidized AI outcomes require separately audited economic, acquisition and counter evidence. No causal pricing or human-play claim.')))
