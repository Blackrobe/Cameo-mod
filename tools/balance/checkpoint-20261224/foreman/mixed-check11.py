"""Independent manual check of combined arms tests. This never launches the game."""
import argparse, csv, collections as co, hashlib, json, re
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
EV=HERE.parent
HAR=EV/'harness'
SRC=EV/'combat-coverage'
ROOT=Path.home()/'repo/Cameo-mod'
def require(q,s):
 if not q:raise ValueError(str(s))
def h(b):return hashlib.sha256(b).hexdigest()
def fh(f):return h(f.read_bytes())
def text(f):return f.read_text(encoding='utf-8-sig')
def load(f):return json.loads(f.read_bytes())
def canonical(x):return h(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def dump(f,x):
 with f.open('x')as a:json.dump(x,a,indent=2)
def sheet(f,x):
 with f.open('x',newline='')as a:
  cw=csv.DictWriter(a,fieldnames=list(x[0]));cw.writeheader();cw.writerows(x)
def lua(obj):
 if isinstance(obj,dict):return '{'+','.join('['+json.dumps(k)+']='+lua(v)for k,v in obj.items())+'}'
 if isinstance(obj,list):return '{'+','.join(map(lua,obj))+'}'
 return json.dumps(obj)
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

def run(folder,tag,arm,seed,template_hash):
 for a in [folder,tag]:require(re.fullmatch('[a-zA-Z0-9_-]+',a),'invalid')
 b=HAR/folder;out=HERE/tag;require(not out.exists(),'occupied destination')
 m=b/'variants/cameo_unit_arena'
 p=load(b/'setup.json');r=load(b/'receipt.json')
 sup=Path(r['support']);log=sup/'Logs/lua.log'
 require(sup.resolve().is_relative_to(b) and r['exit_code']==0 and r['status']=='ok' and r['lua_sha256']==fh(log),'no successful completion')
 require(p['batch']==0 and p['rooms']==1 and p['seed']==seed,'seed/rooms')
 require(canonical(load(b/'fixtures.json'))==p['fixtures_sha256'],'fixture fingerprint')
 require(all(fh(m/k)==s for k,s in p['map_hashes'].items()) and set(p['map_hashes'])=={'map.yaml','map.bin','rules.yaml','test.lua','map.png'},'map proof')
 require('Fatal Lua Error' not in text(log) and 'Uncaught CLR exception' not in text(log),'terminal errors')
 yaml,dll,files=inspect(HAR/'lean-baseline')
 require(yaml==p['rules_hash']=='d9bca9e2fa09800d' and p['dll_hash']==dll=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9','rules')
 preset={880607:(7,24,180,'20b0ee067fa4b144d4712b9d9981f2a915ab0f131a807645daec7e72541086c9','a95697e960548a2882e3b1cdffce24d945398a9684c89a4986553eb5f0d609b1'),880608:(8,32,248,'a6bac65ec3557f5da52767eabdcad72545a289c9292d0b16f8bc124153fd3573','a5f8b11748799a4bafc0dd9ecca923a41a6da8677ab1909b1789c510fa9c7a87')}
 index,n,qty,bref,stage=preset[seed];sub='combined-%02d'%index
 pre=HERE/('combined%d-preflight.json'%index);driver=HAR/(sub+'-plan-preflight.json')
 require(fh(pre)==bref and fh(driver)==stage,'preflight binding')
 a=load(pre);b0=load(driver)
 require(arm=='native' and folder==sub+'-field-seed-'+str(seed),'wrong run')
 require(a['cases']==n==b0['cases'] and qty==sum(a['units'].values())==b0['units'] and b0['seed']==seed and b0['human_arm']is None,'plans')
 require(b0['rules_hash']==a['stock']==yaml and b0['dll_hash']==dll and b0['stance']=='AttackAnything both sides','orders')
 require(all(fh(SRC/sub/k)==v for k,v in a['control_manifest'].items()) and all(fh(SRC/sub/k)==v for k,v in b0['input_hashes'].items()),'drift')
 refs=load(SRC/sub/'teams.json')['cases'];require(len(refs)==n,'sources')
 mode='AttackAnything'
 plan_path=HAR/(sub+'-team-plan')/'plan.json';pack=load(plan_path);p_sha=pack.pop('sha256')
 require(canonical(pack)==p_sha==p['plan_sha256']==b0['plan_sha256'],'unbound plan')
 require(len(pack['batches'])==1,'multiple batches')
 given=[r['team_case']for r in pack['batches'][0]['records']]
 expected=[dict(v,mode='direct'if v['gap']==4 else 'adverse')for v in refs]
 require(given==expected,'drift from source plus mode')
 script=text(m/'test.lua');declaration='local cases = '+lua(given)
 require(script.count(declaration)==1,'formation not exact')
 template=script.replace(declaration,'local cases = CASES')
 require(h(template.encode())==template_hash and 'u.Stance = "HoldFire"' in template and 'tick >= case.cap_ticks' in template and 'Stance ~= "HoldFire"' in template,'review Lua and staging implementation')
 mm=text(m/'map.yaml')
 for c in refs:
  for side,other in [('A','B'),('B','A')]:
   name='Arena'+side+'_'+c['owner_'+side.lower()];against='Arena'+other+'_'+c['owner_'+other.lower()]
   sl=mm.split('PlayerReference@'+name+':')
   require(len(sl)==2,'player count')
   sec=sl[1].split('PlayerReference@')[0]
   require('\t\tName: '+name+'\n' in sec and '\t\tFaction: '+c['owner_'+side.lower()]+'\n' in sec and '\t\tLockFaction: True' in sec and against in sec.split('Enemies: ')[1].splitlines()[0].split(', '),'map seats')
 raw=text(log);require('BATCH_FAIL' not in raw and 'Exception' not in raw,'fixture reported issue')
 events=co.defaultdict(lambda:co.defaultdict(list))
 for t,v in re.findall(r'(?m)^(OWNER_OK|BATCH_[A-Z_]+|UNIT_[A-Z_]+|GROUP_END|STANCE_[A-Z_]+|TRACE_FINAL_STATUS) ([^\n]+)$',raw):
  i,*bits=v.split(',');events[int(i)][t].append(bits)
 require(set(events)==set(range(1,len(refs)+2)),'cleanup boundaries')
 tt=0;cc=[];dd=[];units=[];allframes=[]
 for i in range(1,len(refs)+2):
  lines=events[i]
  require(len(lines['BATCH_CLEAN'])==1,'cleanup count')
  first,last,z1,z2=map(int,lines['BATCH_CLEAN'][0]);require(tt<first<last and z1==z2==0,'world not clear');tt=last
  if i>len(refs):
   require(set(lines)=={'BATCH_CLEAN'},'extra trials');break
  c=refs[i-1]
  require(lines['OWNER_OK']==[[c['owner_a'],c['owner_b']]],'wrong owners')
  require([list(map(int,t))for t in lines['BATCH_INIT']]==[[len(c['a']),c['hp_a'],len(c['b']),c['hp_b'],0,0]],'preorder health')
  require(len(lines['BATCH_END'])==len(lines['TRACE_FINAL_STATUS'])==1,'terminal')
  tick,n1,h1,n2,h2,t1,t2,d1,d2=map(int,lines['BATCH_END'][0])
  require(0<tick<=c['cap_ticks']==1750,'cap')
  status='TIMEOUT' if n1 and n2 else 'END'
  require((status=='END' or tick==1750) and lines['TRACE_FINAL_STATUS']==[[status,'1750',str(tick),str(n1),str(n2)]],'final status')
  ids={(side,j,s['id']):s for side in 'AB' for j,s in enumerate(c[side.lower()],1)}
  info={};combined={}
  for name in ['UNIT_INIT','STANCE_NATIVE','STANCE_APPLIED','UNIT_END','UNIT_DAMAGE','UNIT_DEATH']:
   bucket=co.defaultdict(list)
   for side,j,k,*rest in lines[name]:
    key=(side,int(j),k);require(key in ids,'unknown unit');bucket[key].append(rest)
   if name not in ('UNIT_DAMAGE','UNIT_DEATH'):require(set(bucket)==set(ids) and all(len(v)==1 for v in bucket.values()),'omitted '+name)
   info[name]=bucket
  for side,n,hp,inj,death in [('A',n1,h1,t1,d1),('B',n2,h2,t2,d2)]:
   team=side.lower();owner=c['owner_'+team];player='Arena'+side+'_'+owner
   living=[];hurt=[];dead=[];groups=co.defaultdict(lambda:[0]*5);healed=False
   for j,s in enumerate(c[team],1):
    k=s['id'];key=(side,j,k);start=info['UNIT_INIT'][key][0]
    require(start[:2]==[player,owner]and list(map(int,start[2:7]))==[s['hp']]*3+[s['x'],s['y']]and start[7]==s['facing'] and [int(t)//1024 for t in start[8:]]==[s['x'],s['y']],'placement')
    require(info['STANCE_NATIVE'][key]==[['AttackAnything']]and info['STANCE_APPLIED'][key]==[['AttackAnything' if k=='scrin_buzzers' else mode]],'wrong applied stance')
    prev=0;remaining=s['hp'];before=remaining;series=[]
    for at,old,new in info['UNIT_DAMAGE'][key]:
     t,x,y=map(int,[at,old,new]);require(prev<t<=tick and 0<=y<x and 0<remaining<=x,'broken damage trace')
     if remaining<x:healed=True
     series.append((t,x,y));hurt.append(t);prev=t;remaining=y;before=x
    if remaining==0:dead.append(prev)
    require(info['UNIT_DEATH'][key]==([[str(prev),str(before)]] if remaining==0 else []),'death mismatch')
    alive,terminal,maximum,cost=map(int,info['UNIT_END'][key][0])
    require(alive==int(remaining>0) and terminal>=remaining and terminal<=maximum and (terminal==0)==(alive==0)and cost==s['cost'] and maximum>=s['hp'],'terminal health')
    if terminal>remaining or maximum!=s['hp']:healed=True
    living.append(terminal);vals=[1,alive,terminal,s['hp'],cost]
    groups[k]=[x+y for x,y in zip(groups[k],vals)]
    units.append(dict(round=i,side=side,index=j,actor=k,initial_hp=s['hp'],final_hp=terminal,max_hp=maximum,alive=alive,cost=cost,first_hit=series[0][0]if series else -1,last_hit=prev,damage_series=canonical(series)))
   require((n,hp,inj,death)==(sum(x>0 for x in living),sum(living),min(hurt,default=-1),min(dead,default=-1)),'terminal reconciliation')
   require((not hurt and n==0)==False,'unobserved casualty')
   reported=[j for j in lines['GROUP_END']if j[0]==side]
   require(len(reported)==len(groups)and all([side,k,*map(str,v),player]in reported for k,v in groups.items()),'type aggregate')
   value=0
   for k,(total,alive,life,start,spend)in sorted(groups.items()):
    value+=life*spend/start
    dd.append(dict(round=i,package=c['package'],profile=c['profile'],gap=c['gap'],orientation=c['orientation'],side=side,actor=k,count=total,alive=alive,hp=life,initial=start,spend=spend,remaining_pct=round(100*life/start,3)))
   combined[team]=dict(living=n,hp=hp,hurt=inj,death=death,credit_hp_pct=round(100*value/c['spend_'+team],3),healing_or_rank=healed)
  cc.append(dict(round=i,package=c['package'],profile=c['profile'],gap=c['gap'],orientation=c['orientation'],ticks=tick,result='timeout'if n1 and n2 else 'a'if n1 else 'b'if n2 else 'mutual',**{s+'_'+k:x for s,v in combined.items()for k,x in v.items()}))
  allframes.append(canonical({k:v for k,v in lines.items() if k not in ('BATCH_CLEAN','STANCE_APPLIED')}))
 require(len(units)==(sum(a['units'].values()) if arm=='native' else sum(a['human_stances'].values())),'unit count')
 out.mkdir();sheet(out/'types.csv',dd);sheet(out/'cases.csv',cc);sheet(out/'units.csv',units)
 digest={k:fh(out/k)for k in ['types.csv','cases.csv','units.csv']}
 item=dict(asof=datetime.now(timezone.utc).isoformat(),folder=folder,arm=arm,seed=seed,preflight=fh(pre),runtime=[yaml,dll],control_source=a['control'],scripts=template_hash,driver=fh(b/'receipt.json'),seconds=r['active_seconds'],log=fh(log),maps=p['map_hashes'],body_count=len(units),cases=len(cc),outputs=digest,sequence=allframes,scope='Scripted mixed formation fights, cost weighted HP evaluated against starting HP. Ordered stance approximates default play. No direct evidence of player choices, individual damage attribution or owner acceptance.')
 dump(out/'proof.json',item)
 print(tag,fh(out/'proof.json'),len(units),'units',co.Counter((t['package'],t['profile'],t['result'])for t in cc))
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 for name in ('folder','tag','arm','seed','template_hash'):ap.add_argument(name,type=int if name=='seed' else str)
 args=ap.parse_args();require(args.arm in ('native','human','subset'),'arm');run(**vars(args))
