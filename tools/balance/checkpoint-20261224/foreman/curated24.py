"""Bound the engine's recorded units, owners, trials and initial/final stats to the preselected questions.
Read-only with respect to gameplay, worker records and the roster. A matching result is a lead only.
"""
from review_receipts10 import partial_info,partial_data
import argparse,collections as co,csv,hashlib,json,re
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
EV=HERE.parent
SRC=EV/'combat-coverage'
HAR=EV/'harness'
def require(q,s):
 if not q:raise ValueError(str(s))
def h(b):return hashlib.sha256(b).hexdigest()
def fh(f):return h(f.read_bytes())
def text(f):return f.read_text(encoding='utf-8-sig')
def rows(f):
 with f.open(encoding='utf-8-sig',newline='') as fd:return list(csv.DictReader(fd))
def load(f):return json.loads(f.read_bytes())
def canonical(x):return h(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def dump(f,x):
 with f.open('x',encoding='utf-8') as fd:json.dump(x,fd,indent=2)
def csvdump(f,t):
 with f.open('x',encoding='utf-8',newline='') as fd:
  if t:
   w=csv.DictWriter(fd,fieldnames=list(t[0]))
   w.writeheader();w.writerows(t)
SOURCES={'primary':'cefb6e0d2e32ba837506e544ba8a0b9eec38e698eaec17d31e09343e73c2224f','confirmation':'b556718999cc0806453b9abc7f142629ef65af4d7cf18aa401aed69a929e1842'}
VERSIONS={r['name']:r for r in load(HERE/'wave2-grouping-verification.json')}
FROZEN=EV/'roster-start-d3b167a46a47.csv'
require(fh(FROZEN).startswith('d3b167a46a47'),'roster')
actors={a['actor_id']:a for a in rows(FROZEN)}
def meters(path,trial,plan,ref,stage,rules,expect_trace=False):
 setup=load(path/'setup.json'); idx=setup['batch']
 rcp=load(path/'receipt.json')
 require(setup['plan_sha256']==canonical(plan),'wrong plan')
 require(setup['rooms']==1 and setup['rules_hash']==rules and setup['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9','runtime change')
 req=plan['batches'][idx]
 prefix=partial_info(path)
 require(req['index']==idx and req['mixed'] and len(req['records'])==trial['rounds']+trial.get('held_rounds',0),'batch mismatch')
 mdir=path/'variants/cameo_unit_arena'
 luacode=text(mdir/'test.lua').splitlines()
 inputs=load(path/'fixtures.json')
 caseindex=2 if expect_trace else 1
 require(luacode[caseindex].startswith('local cases = '),'missing scripted cases')
 fixtures=json.loads(luacode[caseindex].split(' = ',1)[1].translate(str.maketrans('{}','[]')))
 tick_limit=2000 if stage=='corrino-extended-01' and '2000-seed-' in path.name else 1250
 if expect_trace:
  template=text(mdir/'test.lua').replace(luacode[caseindex],'local cases = FIXTURES')
  if tick_limit!=1250:
   require(template.count('t>=2000')==2 and 't>=1250' not in template,'unverified extended cap')
   template=template.replace('local phase=(t>=2000 and a>0 and b>0)', 'local phase=t>=1250').replace('t>=2000','t>=1250')
   template=template.replace('print("TRACE_CAP "..ix..",2000"); ','').replace('print("TRACE_FINAL_STATUS "..ix..","..phase..",2000,"..t..","..a..","..b); ','')
  require(h(template.encode())=='d26796c3b2e89e680626c5b7b1b293d5e300acb1c0155b80c0cc62338476d81a','unexpected pursuit template')
  require([f[:12]for f in fixtures]==inputs,'non-stance rows differ')
  if stage=='corrino-01':require(fixtures==[v+['AttackAnything','Defend']for v in inputs],'Corrino treatment changed')
 else:
  require(h('\n'.join(luacode[2:]).encode())=='c211cf4ccdf4704eda3e47468e91d0c750e9f2c6ceac32147e907f22bfd37e9d','changed pilot')
  require(fixtures==inputs,'different script cases')
 log=Path(rcp['support'])/'Logs/lua.log'
 require(log.resolve().is_relative_to(path.resolve()) and fh(log)==rcp['lua_sha256'],'log')
 s=text(log)
 owners=re.findall(r'(?m)^OWNER_OK (\d+),(\w+),(\w+)$',s)
 events=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_END ([0-9,-]+)$',s)]
 starts=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_INIT ([0-9,-]+)$',s)]
 clean=[list(map(int,t.split(','))) for t in re.findall(r'(?m)^BATCH_CLEAN ([0-9,-]+)$',s)]
 require(len(clean)==len(fixtures)+1,'incomplete clearing')
 if tick_limit==2000:
  require([int(a) for a in re.findall(r'(?m)^TRACE_CAP (\d+),2000$',s)]==list(range(1,49)),'missing cap confirmation')
  tr=re.findall(r'(?m)^TRACE_FINAL_STATUS (\d+),(END|TIMEOUT),2000,(\d+),(\d+),(\d+)$',s)
  require(len(tr)==len(events)==48,'terminal state')
  for t,ft in zip(tr,events,strict=True):
   i,phase,ticks,a,b=t
   require(list(map(int,[i,ticks,a,b]))==[ft[0],ft[1],ft[2],ft[4]] and (phase=='TIMEOUT')==bool(ft[2] and ft[4]),'inconsistent terminal state')
 for j,(n,a,b,c,d) in enumerate(clean,1):
  require(n==j and b-a>=5 and c==d==0,'uncleared room')
  if j>1:require(a-clean[j-2][2]-events[j-2][1]>=245,'truncated cleanup guard')
 agents={}
 for block in re.split(r'(?m)^\tPlayerReference@',text(mdir/'map.yaml'))[1:]:
  key=block.split(':',1)[0]
  agents[key]=dict(re.findall(r'(?m)^\t\t(\w+): (.+)$',block))
 record_file=path/'actor_receipts.json'
 if prefix:
  limit,hazard,pack=prefix
  require(trial['rounds']==limit and trial['held_rounds']==144-limit and trial['phase']=='role trial (prefix only)' and req['records'][limit]['actor_id']==hazard,'prefix')
  require(len(starts)==len(events)==len(owners)==len(fixtures)==144,'original game shape')
  fixtures,owners,starts,events=(v[:limit] for v in (fixtures,owners,starts,events))
  req=dict(req,records=req['records'][:limit])
  records,trace=partial_data(path)
 else:
  records=load(record_file);trace=fh(record_file)
 checks=[]
 for i,(raw,x,fix,owner,initial,final) in enumerate(zip(req['records'],records,fixtures,owners,starts,events,strict=True),1):
  require(all(x[k]==v for k,v in raw.items()),'planned row differs')
  a,b=x['actor_id'],x['opponent'];l,r=x['owner_factions']
  require(owner==(str(i),l,r) and fix[8:12]==['ArenaA_'+l,'ArenaB_'+r,l,r],'owner')
  for team,enemy,side in ((fix[8],fix[9],l),(fix[9],fix[8],r)):
   z=agents[team];require(z['Name']==team and z['Faction']==side and z['LockFaction']=='True' and enemy in re.split(r',\s*',z['Enemies']),'unverified owner or opponent relation')
  n,t,u,hp,v,ohp,fh1,fh2,fl1,fl2=final
  require(i==initial[0]==n and (x['kind']=='air')==(initial[5]>0) and (x['enemy_kind']=='air')==(initial[6]>0),'start elevation')
  require(0<t<=tick_limit and all(tk==-1 or 0<tk<=t for tk in (fh1,fh2,fl1,fl2)),('event timing',final))
  win=('timeout' if u and v else 'won' if u else 'lost' if v else 'mutual')
  require(not (win=='timeout' and t!=tick_limit),'truncated encounter')
  expected=dict(round=i,ticks=t,survived=u,hp=hp,enemy_survived=v,enemy_hp=ohp,first_hurt=fh1,enemy_first_hurt=fh2,first_loss=fl1,enemy_first_loss=fl2,hp_pct=round(100*hp/initial[2],3),enemy_hp_pct=round(100*ohp/initial[4],3),outcome=win)
  if tick_limit==2000:expected.update(cap_ticks=2000,final_status='timeout' if win=='timeout'else 'elimination')
  require(x['result']==expected,('raw mismatch',i,expected,x['result']))
  if x['role']=='control' and (a,b,x['role']) not in ref:continue
  key=(a,b,x['role']);q=ref[key]
  for id,qty,cost,life,who in [(a,x['count'],x['cost'],x['hp'],l),(b,x['enemy_count'],x['enemy_cost'],x['enemy_hp'],r)]:
   z=actors[id];cap=z['build_limit']
   require(who in z['factions'].split('|') and int(z['cost'])==cost and int(z['hp'])==life and (not cap.isdigit() or not int(cap) or int(cap)>=qty),'unit identity '+id)
  spend=x['count']*x['cost']; opp=x['enemy_count']*x['enemy_cost']
  require([x['count'],x['enemy_count'],spend,opp]==[int(q[k]) for k in ('subject_count','opponent_count','subject_spend','opponent_spend')],'budget change')
  require(min(spend,opp)>0 and 100*abs(spend-opp)<=5*min(spend,opp),'budget')
  checks.append(dict(stage=stage,batch=idx,seed=setup['seed'],round=i,actor_id=a,opponent=b,role=x['role'],group=q['category'],gap=x['gap'],orientation=x['orientation'],outcome=win,margin_pct=round(expected['hp_pct']-expected['enemy_hp_pct'],3),spend=spend,opponent_spend=opp,ticks=t,first_hit_received=fh1,first_hit_inflicted=fh2,source_sha256=trace,log_sha256=rcp['lua_sha256']))
 return checks,dict(path=trial['path'],sha256=trace,stage=stage,idx=idx,n=len(records),grid=len(checks),withheld_tail=trial.get('held_rounds',0),seconds=trial['seconds'],fight_ticks=sum(e[1] for e in events),game_ticks=clean[-1][2],last=trial['end_utc'])

from review_receipts11 import arena
import os
assert __debug__
CONFIG={
'default-01':('7d82803826526c36b0ed216aa5939c4092817865eb641f08276c7655eb23bae7','be353067ecbc39957030f3addf109508c2d74715befbcbd13a74294712171d74',None),
'calibration-01':('a834dc3a7ad8e1130e96e076a5fb3e7c184657bed88bcc1c0804841468ca4300','c7e1ea6fc895315aa82a9859efff1503c5fb1e74e476f50f4f4b9b5970a6c812',None),
'calibration-02':('9b3cb695d8e20423fc45cebff4f2047ba89b06ac9ba68e8297745cb64d171d8e','08da5897ed5f1ee1aede1f58ba3ec661bd9d172bd503614b119a2b8d68a2a823',None),
'corrino-01':('fbff7241b77ec8b506e3872fb8ffa31b80927ff054b946cc37020cd4c803118a','dbfe6aa732918a6a3aa6a8408a53b385905c2aac2b11c2d3aa035e2561137681','corrino-01-local'),
'td-scout-01':('2fca1ed889bf7c217c9c43448591d3ecd4819e2b47ea6d9d0737f332b866b38a','78c2a1c64c000ddbdec23a023eff3c8fcd5f06f3a075d5005a1452fee1c7b0a8','td-scout-01')}
PREFLIGHT5={
 'wave3-01':('143029cf440c37f4c756','9152f0cb4495112b9b8b','3cdee0f405b1ed701e5b7adf616387e9',None),
 'wave3-02':('f02ad17775f851ce205a','0109e4ba0f579aa3c2d9','d69386071b86c9eb18aa5f65',None),
 'wave3-03':('b52d29a1ad497d959194','9e9bc25d89ae8119b595','a4e824628e8cf10d26561ff',None),
 'corrino-extended-01':('47deee64c9b27a67e21e','98bda81725fb2bb93703','fb532831804a926fec3288f032a6','corrino-01-local'),
}
for name,(p_sha,m_sha,t_sha,intake_key) in PREFLIGHT5.items():
 f=SRC/name;mp=HAR/(name+'-mixed-plan')/'plan.json'
 if name!=__import__('sys').argv[1]:continue
 require(fh(f/'pairs.csv').startswith(p_sha) and fh(f/'stances.csv').startswith(t_sha),'preflight drift '+name)
 mp_plan=load(mp);mp_claim=mp_plan.pop('sha256');require(mp_claim==canonical(mp_plan) and mp_claim.startswith(m_sha),'preflight plan changed '+name)
 CONFIG[name]=(fh(f/'pairs.csv'),mp_claim,intake_key)
PREFLIGHT7={
 'wave3-10':('026df4329a240b33','a27ff3088e37b3f7','13af8e0731d10105',None),
 'wave3-11':('ee1447bed304f0a1','f70e819dd85a90a9','1570537a45929e7a',None),
 'wave3-09':('98bce4cfdeb4ce06','ebbdfa478cf2bf3b','742a7e8b1e448b7f',None),
 'wave3-07':('bde58b7909a79359','9063cd8fdb5f57f2','0c07cd5024f3eab9','harkonnen-death-01'),
 'wave3-08':('b691c9ae53be76b3','eaffe6a52b3506d5','1cfb53bc880206ca',None),
 'wave3-04':('5be6c1f3f672d7a8','8c89e9eabcaad53e','3ef87a49f51865aa',None),
 'wave3-05':('1dd958470293342a','19ef70d5cc283c7e','2b505e2c5a2e635c',None),
 'wave3-06':('bfd969dd2158eaa8','b07df58710f4ce11','cfda172cd7635db5',None),
}
for name,(p_sha,m_sha,t_sha,intake_key) in PREFLIGHT7.items():
 f=SRC/name;mp=HAR/(name+'-mixed-plan')/'plan.json'
 if name!=__import__('sys').argv[1]:continue
 require(fh(f/'pairs.csv').startswith(p_sha) and fh(f/'stances.csv').startswith(t_sha),'preflight drift '+name)
 mp_plan=load(mp);mp_claim=mp_plan.pop('sha256');require(mp_claim==canonical(mp_plan) and mp_claim.startswith(m_sha),'preflight plan changed '+name)
 CONFIG[name]=(fh(f/'pairs.csv'),mp_claim,intake_key)
PREFLIGHT8={
 'dune-01-stock':('7e395985be2c4663','9cece012a2214eb1','e2e69285710428c8',None),
}
for name,(p_sha,m_sha,t_sha,intake_key) in PREFLIGHT8.items():
 f=SRC/name;mp=HAR/(name+'-mixed-plan')/'plan.json'
 if name!=__import__('sys').argv[1]:continue
 require(fh(f/'pairs.csv').startswith(p_sha) and fh(f/'stances.csv').startswith(t_sha),'preflight drift '+name)
 mp_plan=load(mp);mp_claim=mp_plan.pop('sha256');require(mp_claim==canonical(mp_plan) and mp_claim.startswith(m_sha),'preflight plan changed '+name)
 CONFIG[name]=(fh(f/'pairs.csv'),mp_claim,intake_key)
ARM11={
 'tripod-price-01':('tripod-price-01-mixed-plan-v2', '9e37bbbba9931da243e380b27fb64a97a6aac50f5521131f079c953ad15fea45', '5186b05c5cd93e521bc105614dc9c5f87f4cd2897eed8013fe7a9b57db3e06fb', '07557215180fa5a29e5e7927430e870b0f8fb67b0e6d7aac12363f799a83a1ee', 880619),
 'wave3-19':('wave3-19-mixed-plan-v2', 'bccf8f4c59c183169b535e3008fe3a629c10609b8b629a30cb033f811dbbef84', '8ce1579ce5c493ad1afe4ead495b71fb2fd71583a1a7bba02d3df2e7d87acf6b', '63fa668a65877e694c09291dae3489f37052729936e8a8edc181d07385a3caf8', 880522),
 'wave3-20':('wave3-20-mixed-plan-v2', 'f9056d8e5cca309c76923328f905ac7b91d571bf16b3d3a7000ed0f50d8b8da4', '5cf117ae0baaeba5e23a8755aee47a8d3f99268b6df1142b47c5c8a36c46f3bd', 'ff66c40804ae2d268f150ec53a71467f47c27cefe5ea380439551bbc97555bca', 880523),
 'wave3-21':('wave3-21-mixed-plan-v2', 'fcce43b89726ae1e7aafe0f1fde767c5913c80154eeabc3b8e826b444b56da53', '04ca59effb0e287950ac7cd1b22e6caff580244f91b2296e858052e2702e2bcf', 'a3f9dbf85f7dd37739583d7c70cc858937dc9173b085e83dd5076b88ff08901c', 880524),
 'wave3-22':('wave3-22-mixed-plan-v2', 'fd093d47f4821891a99de7b73f2b3f73cdec520e7426dad2b6bc28bbe7c69944', 'ffe3fc71ae009340bd8ff3d9de6d1eddd8381f94f6cabab63a48cd67c08e53aa', '4dd1865eecc2fbff591df77ea7935ae5f121313fb144fb728a74f5caada15fbd', 880525),
 'rifle-compact-04-06':('rifle-compact-mixed-plan-v2','1c27646733f6ad05b536f79041aec777e89cfcb9149d1a31acb1ecd74a08c81c','8bda8d84982c163ad69a6cc44287efc69828ff3da903aa640ec8f3e3ade39de4','b6eeea9fd4aff9301a81af775b843d1aa6f4c766af7e5ebb4a390b2b43e1502e',880918),
 'army-05':('army-04-baseline-mixed-plan-v2','3f3a7afbebd715a4d890e40a7ac6f16e2c865805fd4f5591805d51612d462ac3','949bc5171edb7bfeda69df3de00783718ed1e1d8b35c5d6bc499086907cf3274','750503565a866f6278fc973194452658d1df3ad3b046cb5b279731976e8108b7',880516),
 'wave3-14':('wave3-14-mixed-plan', '0f6b9fb44188dea5e4c41cd8b32fafbe42eccdb5ea609e0000f87e85f950bd46', '69a072b79f1a17c48624cdb23002f6217d1075dc6ac17797b127b4f98cd900c0', '8e5c5ab7a43ede35f2d6ca02ae1f3090670b88841b14c7842677c612b8eca11d', 880517),
 'wave3-15':('wave3-15-mixed-plan', '99571ea5eac682e7f5639721eeef76baa6d1b29b034855346c6cc5f8a6c27fcf', '0cfb06acdfa90127d873c8bdf6e9c263bce8959511634325cce59eecf2bffef4', 'e542d804161716a13c236e6ae988474bef0bb2a60fe76610e92bb20e952ca849', 880518),
 'wave3-16':('wave3-16-mixed-plan', 'a752a692213ccba4c9c90c7d32dbb9495e75f154e25e55baefe5f26a70e64b53', '5090189312647515737db6e3c68ca6d93c1b1eac1a72669c4fec1ccb2b3fb6fb', '29c7fa615acc12e90698c82a5556c897aecf3068852a4ea0f3420c4e9cacc8f4', 880519),
 'wave3-17':('wave3-17-mixed-plan', 'aefb3bbf57b9c59d16abff59b0bdd621af2376701d28d1d5db67e76090007041', 'e30212720ac536e2f0fd01981ce7fb904c0d1e0c97fd68f5eea0e3cca063ad08', 'af01bd30c7dd7aadcddd3a45cd61076d5aabe0b183e45342ce9b625e4d01a34c', 880520),
 'wave3-18':('wave3-18-mixed-plan', '83e1cc8a2d64523614af3868b92cd106c6f2b9bf6e2672aea7aed51f6b61a127', 'b1b8854a993f78e4c36ac43b21fbdd1dcae4c5190d1352477d06416f0181afa0', '16de7785671c8b67bdbe4c611716011850ea8d94576890ce2e12b59fcc81f5a6', 880521),

 'army-04':('army-04-baseline-mixed-plan-v2','3f3a7afbebd715a4d890e40a7ac6f16e2c865805fd4f5591805d51612d462ac3','949bc5171edb7bfeda69df3de00783718ed1e1d8b35c5d6bc499086907cf3274','750503565a866f6278fc973194452658d1df3ad3b046cb5b279731976e8108b7',880516),
 'rifle-escort-04':('rifle-escort-04-mixed-plan','3fa39b2b6adf8f0337af797b43873fc98dba154c8f7b4eb0a9200c2918081e59','0ac616d9d80413ca6a9dabbc7535bfa51de3048afbf47b7c42525ae196bc968f','a83059e67c87800e038e39f4f522159c9018beb5cf6526186980a422eed278a9',880916),
 'wave3-12':('wave3-12-mixed-plan', 'bc7734a405441913fa90ddd42dbf0d72576e20494b6040f919a3531badb7a119', '7c232167b7d1babe74cf55bcf92653e340071dea64105231fd424e4e5ac306fc', 'd0a4c3e19a22b85c33b1b683bcc0cfb21e9ba3de2bb57f5a5280f35bb4f63dba', 880514),
 'wave3-13':('wave3-13-mixed-plan', '3de00ceeddc4cc323f46b7fe83ee534ac802b854c889a574da928887cc6f732f', '0b36a6704a2d523e866c8b741b9fdf257789c5c6fc0ba6e92c66713a1e7e8bdf', '90826c6d2bb58652405d502512a5b4d4ebe038b1194ba7ecc1db4b7f67b54a4e', 880515),

 'joint-02':('joint-02-mixed-plan','7b9e3c01371665a0019a18da95a21aa474abee268bd2ea88c97a56db8dd86ccf','5400166bf5c721ee51a0067d4e915b445d36a46d2a06528c6a4057a24fd87c84','7c3ea4058f84be9d3956cbbc43c57d36ee93653478be61ca8d09c443027c9b74',880912),
 'joint-01':('joint-01-mixed-plan-v2','fb23cee5fd22fd59cad1177dd32ced4c9cc4a67ee46caf0b54799d977fffe758','0e4b5f58dbb55345f6e07b556ebbc72a5c5d1ed0af15b312452ec46d4ea9cc89','1a5422bc51d40e97eeeb163ea8d5b459bafa32995aca884f04cc7cc8e3706ac3',880912),
 'escort-probe-01':('escort-probe-01-stock-mixed-plan','e3d3190bff77b521639d6ab9b066a14cefae8ce7bd4f014032e346116f41c98c','991f294c7b3334bf50c564877256d8540f825e0a01388320b6474bcb8b889e84','786e68eeef7c84964be3fc7888fe9de2353d6fcb4e4d94b13c22d0c6db0d59c7',880901),
 'td-rifle-02':('td-rifle-02-stock-mixed-plan','7cdcfeaae3d85397232bf109ed49e5cac7011dd1b459c8f5f4338879b9cd2904','9f59d2aa5eabe9db98bb8d2d26a12c5590b2f1cc3e38dd62bd268b05d3f46dca','5759820bc6b604e00f4b761885ebde4f04f02c2df5390e672e5c4711383243c0',880802)
}
for name,(packed,p_sha,t_sha,m_sha,seed) in ARM11.items():
 if name!=__import__('sys').argv[1]:continue
 require(fh(SRC/name/'pairs.csv')==p_sha and fh(SRC/name/'stances.csv')==t_sha,'input drift')
 CONFIG[name]=(p_sha,m_sha,{'wave3-12':'harkonnen-death-01','wave3-13':'corrino-01-local'}.get(name))
ROOT=Path.home()/'repo/Cameo-mod'
def inspect(tree):
 require(tree.resolve().is_relative_to(HAR),'harness runtime')
 dll=hashlib.sha256();yaml=hashlib.sha256();files={}
 for src in sorted((ROOT/'mods/cameo').rglob('*.yaml')):
  rel=src.relative_to(ROOT/'mods/cameo')
  if rel.parts[0]=='maps':continue
  f=tree/'mods/cameo'/rel; data=f.read_bytes()
  yaml.update(rel.as_posix().encode()+b'\0'+data)
  files[f.relative_to(tree).as_posix()]=h(data)
 for f in sorted(tree.glob('OpenRA*.dll')):
  dll.update(f.name.encode()+b'\0'+f.read_bytes())
 for z in ['OpenRA.exe','mods/cameo-dev/mod.yaml']:files[z]=fh(tree/z)
 return yaml.hexdigest()[:16],dll.hexdigest(),files
def main(source,folder,tag,arm):
 for s in (folder,tag):require(re.fullmatch('[A-Za-z0-9_-]+',s),'tag')
 base=HERE/tag;path=HAR/folder
 require(not base.exists(),'tag exists')
 a,b,intake=CONFIG[source];wanted=SRC/source/'pairs.csv';pf=HAR/(source+('-mixed-plan-v2' if source=='default-01'else '-mixed-plan'))/'plan.json'
 if source in ARM11:pf=HAR/ARM11[source][0]/'plan.json'
 require(fh(wanted)==a,'source changed')
 q=rows(wanted);ref={(x['actor_id'],x['opponent'],x['role']):x for x in q}
 plan=load(pf); require(plan.pop('sha256')==canonical(plan)==b and len(plan['batches'])==1 and not plan['skipped'],'plan changed')
 require(len(ref)==len(q)==len(plan['batches'][0]['records'])//4,'duplicate questions')
 setup=load(path/'setup.json');rec=load(path/'receipt.json')
 if source=='army-05':
  require(arm=='candidate-stance' and folder=='army-05-candidate-seed-880516','candidate only')
  require(int(actors['army_machinegunner']['hp'])==19000 and int(actors['army_machinegunner']['cost'])==560,'stock authorization')
  actors['army_machinegunner']['hp']='36000'
 if source=='army-04':
  require(arm=='candidate-stance','both arms use a distinct physical runtime')
  is04=setup['rules_hash']=='a6a0db4b3e510e89'
  require(is04 or setup['rules_hash']=='72cbee2a1549d190','incorrect Army build')
  old=plan['batches'][0];require(len(old['records'])==56 and all(i['actor_id']=='army_machinegunner' and i['hp']==36000 and i['cost']==560 and i['subject_stance']==i['opponent_stance']=='AttackAnything'for i in old['records']),'baseline size, actor, price, stance')
  if is04:
   pf=HAR/'army-04-candidate-mixed-plan-v2/plan.json';new=load(pf);b=new.pop('sha256')
   require(b=='f29b5fa49ae266ad3e56bf526d6b12cc097fe8bbcd27073088276de95befd9e5' and b==canonical(new),'Army-04 packed plan')
   for i in old['records']:i['hp']=54000
   plan['source_sha256']=new['source_sha256'];require(plan==new,'other interventions')
  require(int(actors['army_machinegunner']['hp'])==19000 and int(actors['army_machinegunner']['cost'])==560,'stock authorization')
  actors['army_machinegunner']['hp']='54000' if is04 else '36000'
 if source in ('wave3-12','wave3-13'):require(arm=='candidate-stance' and bool(intake),'required crash/melee repair absent')
 if source=='wave3-07':require(arm=='candidate-stance' and intake=='harkonnen-death-01','death treatment required')
 if source=='dune-01-stock' and arm=='candidate-stance':
  import copy
  pr=HERE/'dune01-native-check.json'
  require(fh(pr)=='ed659d65f96f5b3b2341b44a7bf6cafa55ef0e1376f9f0851cab19799a06ddba','preflight delta')
  dune=load(pr);prices=load(SRC/'dune-01-stock'/'receipt.json')
  require(prices['files']==dune['stock'] and len(dune['names'])==5,'candidate drift')
  expected=copy.deepcopy(plan);changed=co.Counter()
  for k,s in dune['names'].items():
   require(int(actors[k]['hp'])==s['hp0'] and s['path'] in dune['stock'],'frozen HP')
   actors[k]['hp']=str(s['hp1'])
  for row in expected['batches'][0]['records']:
   k=row['actor_id']
   require(row['opponent'] not in dune['names'],'affected opponent')
   if k in dune['names']:
    require(row['hp']==dune['names'][k]['hp0'],'base HP drift')
    row['hp']=dune['names'][k]['hp1'];changed[k]+=1
   else:require(k=='tkm_rocketeer' and row['hp']==9000,'unexpected reference')
  require(len(changed)==5 and set(changed.values())=={28},'candidate shifts')
  hp_file=SRC/source/'changed-hp.csv';hp_sig=fh(hp_file)
  require(hp_sig=='7c8c3697fb6e6f553e6aa206590e7e32a3fd982cdf621d33ef8dbb33e784dba3','HP roster changed')
  specs={};found=set()
  for x in rows(hp_file):
   k=x['actor_id'];z=(k,x['opponent']);require(z not in found,'duplicate');found.add(z)
   s=dict(before_hp=int(x['before_hp']),after_hp=int(x['after_hp']),source=x['source'])
   require(specs.setdefault(k,s)==s,'ambiguous source')
   if k=='tkm_rocketeer':require(s['before_hp']==s['after_hp']==9000,'control')
   else:require((s['before_hp'],s['after_hp'],s['source'].rsplit(':',1)[0])==(dune['names'][k]['hp0'],dune['names'][k]['hp1'],dune['names'][k]['path']),'native mismatch')
  require(len(specs)==6 and found=={(v[0],v[1]) for v in ref},'wrong coverage')
  expected.update(source_stock_plan_sha256=b,candidate_hp_sha256=hp_sig,candidate_hp_changes=specs)
  pf=HAR/'dune-01-candidate-mixed-plan/plan.json';plan=load(pf);b=plan.pop('sha256')
  require(b=='c178576de9ff881be21bfe4d9dfdd24654656cbdcf3617df16e1692d76961838' and canonical(plan)==b and plan==expected,'candidate test framing')
  require(setup['seed']==880701 and setup['rules_hash']=='5a52e590b211eeac','candidate launcher')
  intake='dune-hp-01'
 if source=='corrino-extended-01' and '2000-seed-' in folder:
  import copy
  launch=load(path/'launch-preflight.json'); prior=HAR/'corrino-extended-01-candidate-seed-880201'; prior_setup=load(prior/'setup.json');sourceproof=load(HAR/(prior.name+'.provenance.json'))
  require(setup['cap_ticks']==launch['cap_ticks']==2000 and launch['record_caps']==[2000] and launch['source_plan_sha256']==b==prior_setup['plan_sha256'],'timer provenance')
  require(launch['seed']==setup['seed']==prior_setup['seed']==880201 and setup['fixtures_sha256']==prior_setup['fixtures_sha256'],'seed or cases')
  for k in ['rules_hash','dll_hash']:require(launch[k]==setup[k]==prior_setup[k]==sourceproof[k],k)
  before=copy.deepcopy(plan);before['cap_ticks']=2000;before['source_plan_sha256']=b
  for row in before['batches'][0]['records']:row['cap_ticks']=2000
  pf=HAR/'corrino-extended-01-2000-plan/plan.json';plan=load(pf);b=plan.pop('sha256')
  require(before==plan and canonical(plan)==b==launch['plan_sha256']==setup['plan_sha256'],'non-timing intervention')
  require(h(text(path/'variants/cameo_unit_arena/test.lua').encode())==launch['test_lua_sha256'],'render')
  require('corrino-01-candidate-dev-v2' in text(HAR/'run_corrino_2000.py') and Path(sourceproof['runtime'])==HAR/'corrino-01-candidate-dev-v2','dev mismatch')
  proof=dict(launch,batch=setup['batch'],runtime=sourceproof['runtime'])
 elif source=='army-04':
  pre=HAR/'army-04-preflight.json';require(fh(pre)=='f0e69d6fb222a8b8a7cf58867b3bb5ebf8e9bcdd4695be9f219a8e9ba72afd5c','army runtime binding')
  arm_name='candidate' if is04 else 'baseline';spec=load(pre)
  require(folder=='army-04-'+arm_name+'-seed-880516' and spec[arm_name+'_plan_sha256']==b and spec[arm_name+'_hp']==int(actors['army_machinegunner']['hp']),'plan binding')
  proof=dict(spec['runtimes'][arm_name],plan_sha256=spec[arm_name+'_plan_sha256'],batch=0,seed=spec['seed'])
 elif source=='rifle-compact-04-06':
  pre=HAR/'rifle-compact-preflight.json'
  require(fh(pre)=='0e8433250d9af061d85182a31d08aba67c0ff7ecf61fb63f2ebfdb04e0ffc387' and arm=='candidate-stance','compact bound')
  pp=load(pre);bound=pp['input_plan']
  require(pp['seed']==880918 and bound['packed_plan_sha256']==b and len(q)==bound['pairs']==17 and bound['rounds']==68,'compact questions')
  require(all(fh(SRC/source/key)==v for key,v in bound['input_hashes'].items()),'changed compact input')
  a1,=[x for x in pp['arms'] if x['rules_hash']==setup['rules_hash']];version=a1['name']
  require(version in ('04','05','06') and version in folder and folder.endswith('880918') and pp['cap_ticks']==1250,'compact source folder')
  proof=dict(a1,batch=0,plan_sha256=b,seed=pp['seed'])
  pv=HAR/(folder+'.provenance.json')
  if pv.exists():require(all(proof[k]==v for k,v in load(pv).items()if k in ('runtime','plan_sha256','seed','dll_hash','rules_hash')),'launcher mismatch')
 else:proof=load(HAR/(folder+'.provenance.json'))
 if source=='army-05':
  require(fh(HAR/(folder+'.provenance.json'))=='a2483c515f5f48b0eaa3185220b2c9edd529b34c86042ea2e337121e5536fab3' and proof['expected_mg_hp']==36000,'army runtime preflight')
  require(len(plan['batches'][0]['records'])==56 and all(x['actor_id']=='army_machinegunner' for x in plan['batches'][0]['records']),'56 gunners')
  proof=dict(proof,rounds=56)
 if 'batch'not in proof:
  require((source in PREFLIGHT5 or source in PREFLIGHT7 or source in PREFLIGHT8 or source in ARM11) and setup['batch']==0 and len(plan['batches'])==1 and Path(proof['plan_dir'])==pf.parent and proof['rounds']==len(plan['batches'][0]['records']) and proof.get('rng_orders_added',False) is False,'single plan proof')
  proof['batch']=0
 require(proof['plan_sha256']==b and all(proof[k]==setup[k] for k in ['batch','plan_sha256','rules_hash','dll_hash','seed']),'run mismatched')
 if source in ARM11:require(setup['seed']==ARM11[source][-1]and arm in ['stance','candidate-stance'],'seed or orders')
 dev=Path(proof['runtime']); stable=HAR/'lean-baseline';yr,dr,starter=inspect(stable)
 require(yr=='d9bca9e2fa09800d','reference drift')
 expect_trace=arm in ('stance','candidate-stance')
 if arm in ('baseline','stance'):require(dev==stable,'wrong baseline runtime');rules,dll,files=yr,dr,starter;delta={};refhash=None
 elif source=='army-05':
  marker=HERE/'army05-isolation.json';refhash=fh(marker)
  require(refhash=='7a3ca46577adf461c41806462d15b2894fd297a3092fe31b93c449b38eb3543a','army native receipt')
  spec=load(marker);rules,dll,files=inspect(dev)
  require(dev==HAR/'army-05-candidate-dev' and fh(SRC/source/'receipt.json')==spec['packet'],'variant')
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==spec['after'][:16] and delta==spec['delta05'] and len(delta)==2,'Army physical files')
  prior=load(HAR/'army-04-baseline-seed-880516/setup.json')
  for k in ('plan_sha256','fixtures_sha256','map_hashes','seed','dll_hash'):require(setup[k]==prior[k],k)
 elif source=='army-04':
  marker=HERE/'army04-isolation.json';refhash=fh(marker)
  require(refhash=='b17dc0df308f6c535c4a45571f8459c8d9114ed5f5bcee3c6b93e844336d2f93','Army isolate evidence')
  spec=load(marker);version='04' if is04 else '03';rules,dll,files=inspect(dev)
  require(dev==HAR/('army-04-army'+version+'-dev'),'runtime selection')
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==spec['after' if is04 else 'before'][:16] and delta==spec['delta'+version] and len(delta)==2,'Army physical files')
 elif source=='joint-02':
  marker=HERE/'joint-02-native-crosscheck.json';refhash=fh(marker)
  require(refhash=='7de63e0a5d068ac687ca0a04171525bc43280de5644831836af38b5b0aef7b7b','candidate native proof')
  selected=HERE/'joint-02-read-only/read-only-proof.json'
  require(fh(selected)==load(marker)['preflight'] and fh(SRC/source/'receipt.json')==load(marker)['packet'],'physical copy proof')
  wanted_actual=load(selected);rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==wanted_actual['after'][:16] and delta==wanted_actual['delta'] and len(delta)==8,'outside 8-file union')
  prior=load(HAR/'joint-02-baseline-seed-880912/setup.json')
  for k in ('plan_sha256','fixtures_sha256','map_hashes','seed','dll_hash'):require(setup[k]==prior[k],k)
 elif source=='rifle-compact-04-06':
  name='rifle-escort-'+version;marker=HERE/(name+'-native-crosscheck.json');refhash=fh(marker);spec=load(marker)
  require(refhash==proof['crosscheck_sha256'] and fh(HERE/(name+'-read-only')/'read-only-proof.json')==spec['preflight'] and fh(SRC/name/'receipt.json')==spec['packet'],'source proof')
  require(dev==HAR/('rifle-escort-04-candidate-dev' if version=='04'else 'rifle-compact-'+version+'-dev'),'variant runtime')
  rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==spec['after'][:16] and delta==spec['delta'] and len(delta)==proof['changed_yaml_count'],'native form and contents')
  require('Fatal Lua' not in text(Path(rec['support'])/'Logs/lua.log') and 'Uncaught CLR' not in text(Path(rec['support'])/'Logs/lua.log'),'terminal failure')
 elif source=='rifle-escort-04':
  marker=HERE/'rifle-escort-04-native-crosscheck.json';refhash=fh(marker)
  require(refhash=='b3857f5c9bf385d459a357725f9fbe5186459179037b4fe784f5164ca04a2d0d','candidate native proof')
  selected=HERE/'rifle-escort-04-read-only/read-only-proof.json'
  require(fh(selected)==load(marker)['preflight'] and fh(SRC/source/'receipt.json')==load(marker)['packet'],'physical copy proof')
  wanted_actual=load(selected);rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==wanted_actual['after'][:16] and delta==wanted_actual['delta'] and len(delta)==12,'outside 12-file union')
  prior=load(HAR/'rifle-escort-04-stock-seed-880916/setup.json')
  for k in ('plan_sha256','fixtures_sha256','map_hashes','seed','dll_hash'):require(setup[k]==prior[k],k)
 elif source=='joint-01':
  marker=HERE/'joint-01-native-crosscheck.json';refhash=fh(marker)
  require(refhash=='1f038279f091f56233b96211c0d1cdac435e79902a630e3cf12b681d2576cc52','native union')
  selected=HERE/'joint-01-read-only/read-only-proof.json'
  require(fh(selected)==load(marker)['inputs'],'changed native inputs')
  wanted_actual=load(selected);rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==wanted_actual['after'][:16] and delta==wanted_actual['delta'] and len(delta)==12,'outside 12-file union')
  prior=load(HAR/'joint-01-baseline-seed-880912/setup.json')
  for k in ('plan_sha256','fixtures_sha256','map_hashes','seed','dll_hash'):require(setup[k]==prior[k],k)
 elif source=='escort-probe-01':
  marker=HERE/'escort-probe-01-native.json';refhash=fh(marker)
  require(refhash=='8ac3c13950f585f25cbfe26461ae01bacd314531a9a19d489befd074a7d3c322','unbound intervention')
  selected=load(marker)['runtime']
  rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==selected['after'][:16] and delta==selected['delta'] and len(delta)==8,'beyond native review scope')
  prior=load(HAR/'escort-probe-01-stock-seed-880901/setup.json')
  for k in ('plan_sha256','fixtures_sha256','map_hashes','seed','dll_hash'):require(setup[k]==prior[k],k)
 elif source=='td-rifle-02':
  marker=HERE/'td02-native-probes.json';refhash=fh(marker)
  require(refhash=='b5f56f0aae53865fbfd3721bd1f500c756a04b37956c91084eb9d2987b11b5bc','unbound intervention')
  variants=load(marker)['arms']
  armkey,=[x for x in variants if '-'+x+'-' in folder]
  selected=variants[armkey]
  rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  require(rules==selected['trial'][:16] and delta==selected['delta'] and len(delta)==4,'beyond native review scope')
  prior=load(HAR/'td-rifle-02-stock-seed-880802/setup.json')
  for k in ('plan_sha256','fixtures_sha256','map_hashes','seed','dll_hash'):require(setup[k]==prior[k],k)
 else:
  require(bool(intake),'unexpected change')
  sourceproof=HERE/'intake'/intake/'proposed.json';refhash=fh(sourceproof)
  changes=load(sourceproof)['paths'];rules,dll,files=inspect(dev)
  delta={k:dict(before=starter.get(k),after=files.get(k)) for k in sorted(set(files)|set(starter)) if files.get(k)!=starter.get(k)}
  if source=='dune-01-stock':
   require(refhash==dune['source'] and changes==dune['integrated'],'integration parents changed')
   require(dev==HAR/'dune-01-candidate-dev','wrong runtime')
   changes=dune['stock'];refhash=fh(pr)
  require(delta==changes,'runtime differs from frozen candidate')
 require(setup['rules_hash']==rules and setup['dll_hash']==dr==dll,'runtime does not match')
 emitted,n,clash,special,exc,reps=arena(path,'harness',actors,set())
 require(not any([clash,special,exc,reps]),(clash,special,exc,reps))
 trial=dict(path=str(path.relative_to(EV)),rounds=n,seconds=rec['active_seconds'],end_utc=rec['ended_utc'])
 checks,pkg=meters(path,trial,plan,ref,source,rules,expect_trace)
 require(len(checks)==4*len(q),'missing questions')
 pairs=[]
 for key,question in ref.items():
  each=[x for x in checks if (x['actor_id'],x['opponent'],x['role'])==key]
  require(len(each)==4 and {(x['gap'],x['orientation'])for x in each}=={(4,1),(4,-1),(12,1),(12,-1)},'mirrors')
  m=[x['margin_pct'] for x in each];oc=co.Counter(x['outcome'] for x in each)
  pairs.append(dict(subject=key[0],target=key[1],role=key[2],kind=question['category'],spend=each[0]['spend'],enemy_spend=each[0]['opponent_spend'],won=oc['won'],lost=oc['lost'],timeout=oc['timeout'],mutual=oc['mutual'],minimum_hp_margin=min(m),max_hp_margin=max(m),max_ticks=max(x['ticks'] for x in each),rounds='|'.join(str(x['round']) for x in each)))
 if expect_trace:
  logs=Path(rec['support'])/'Logs/lua.log'
  raw=text(logs)
  active={};defaults={}
  for i,team,idx,native,actual in re.findall(r'(?m)^TRACE_STANCE (\d+),([AB]),(\d+),(\w+),(\w+)$',raw):
   key=(int(i),team,int(idx))
   require(key not in active,'duplicate actor stance')
   active[key]=(native,actual)
  for i,team,idx,native in re.findall(r'(?m)^TRACE_NATIVE_STANCE (\d+),([AB]),(\d+),(\w+)$',raw):
   key=(int(i),team,int(idx))
   require(key not in defaults,'duplicate native stance')
   defaults[key]=native
  require(active and set(defaults)==set(active),'incomplete stances')
  sidefile=SRC/source/'stances.csv'
  instructions={(r['actor_id'],r['opponent'],r['role']):r for r in rows(sidefile)}if sidefile.exists()else None
  if instructions and source=='default-01':require(fh(sidefile)=='40344512e085f93640738485f0e5e44a5a9fcc5f4bb5c30319069feafcd52fde','revised stance manifest')
  expected_stances=0
  rendered=json.loads(text(path/'variants/cameo_unit_arena/test.lua').splitlines()[2].split(' = ',1)[1].translate(str.maketrans('{}','[]')))
  for i,(r,z,t)in enumerate(zip(plan['batches'][0]['records'],rendered,checks,strict=True),1):
   if instructions:
    v=instructions[r['actor_id'],r['opponent'],r['role']]
    aim=[v['subject_stance'],v['opponent_stance']]
    require(z[12:]==aim and [r['subject_stance'],r['opponent_stance']]==aim and v['case']==r['stance_case'],'stance fixture mismatch')
   else:require(source=='corrino-01' and z[12:]==['AttackAnything','Defend'],'wrong custom fixture');aim=['AttackAnything','Defend']
   for label,num,kind,want in (('A',z[1],z[6],aim[0]),('B',z[3],z[7],aim[1])):
    if kind=='fixed':
     require(want=='fixed','fixed mismatch');continue
    for j in range(1,num+1):
     expected_stances+=1;key=(i,label,j);native,actual=active[key]
     require(defaults[key]==native and actual==want and (want!='AttackAnything' or native==want),'native order mismatch')
   t.update(subject_stance=aim[0],opponent_stance=aim[1])
  require(len(active)==expected_stances,'missing/excess stance receipts')
  pkg['checked_stances']=expected_stances
  pkg['stance_source']=fh(sidefile) if instructions else 'Corrino only, AttackAnything against Defend'
 base.mkdir()
 csvdump(base/'rounds.csv',checks);csvdump(base/'pairs.csv',pairs)
 dump(base/'proof.json',dict(asof=datetime.now(timezone.utc).isoformat(),arm=arm,plan=b,questions=a,engine=dll,rules=rules,files=len(files),file_delta=delta,intake=refhash,seed=setup['seed'],fixtures=setup['fixtures_sha256'],map=setup['map_hashes'],pack=pkg,source=source,log=rec['lua_sha256'],rounds=fh(base/'rounds.csv'),pairs=fh(base/'pairs.csv'),limits='Verified comparisons only. Disabled opponents may be controls, not price evidence. No full-game, visual or owner sign-off.'))
 print(tag,source,arm,fh(base/'proof.json'),len(pairs),'pairs',n,'rounds',len(delta),'changed files',pkg['seconds'],'s')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',choices=CONFIG);p.add_argument('folder');p.add_argument('tag');p.add_argument('arm',choices=['baseline','candidate','stance','candidate-stance']);main(**vars(p.parse_args()))
