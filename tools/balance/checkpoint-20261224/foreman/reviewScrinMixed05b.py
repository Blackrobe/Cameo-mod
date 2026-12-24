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

zc=cd/'combined-05';team=cd/'mixed-proof-05';pr=read(team/'proof.json')
assert all(dig(team/z)==sig for z,sig in pr['outputs'].items()) and pr['outcome_match']==24
prior=f/'scrin-mixed04-audit.json';assert dig(prior)=='ac1ad7b833f6d5e215ee9de033f7cc0e6e011ba3039d6c5e47b50ef5a96705f9'
old=read(prior);subject='scrin_devourer_tank';direct=old['direct'][subject];standard=old['verified_games'][subject]
assert [sum(int(q['won'])for q in direct if q['role']==role)for role in ('intended','counter','peer')]==[12,0,4]
assert sum(int(q['lost'])for q in direct if q['role']=='counter')==8
for k,v in read(zc/'adapter.json')['files'].items():assert dig(zc/k)==v
raw=read(zc/'field.json')['raw']
assert all((ev/z).resolve().is_relative_to(ev)and dig(ev/z)==sig for z,sig in raw.items())
verified_ids={r['uid']for r in standard['uses']};obs=[r for r in rows(zc/'readiness.csv')if r['uid'] in verified_ids and r['package']in ('buzz-tank','dis-tank')]
assert len(verified_ids)==4 and len(obs)==8 and all(0<int(r['all_required_ready_by'])<=int(r['first_observed'])<int(r['ticks'])for r in obs)
assert all(sum(1 for r in obs if r['uid']==uid and r['package']==q)==1 for uid in verified_ids for q in ['buzz-tank','dis-tank'])
sets=read(zc/'teams.json')['cases'];assert len(sets)==36
for i in (0,8,16):
 for k in range(4):
  a,b=sets[i+k],sets[i+k+4]
  assert all(a[z]==b[z]for z in ('b','orientation','gap','spend_a','spend_b','owner_a','owner_b','profile','cap_ticks'))
  assert [x for x in a['a'] if x['id']==subject]==[x for x in b['a'] if x['id']==subject] and a['spend_a']==1850
  assert sum(1 for x in a['a']if x['id']=='scrin_buzzers')==5 and sum(1 for x in b['a']if x['id']=='scrin_disintegrator')==4
info={};ver=[];seq=[];ref={}
for a,mode,num,n,tag in [('field','ai',36,360,'d17b61e06e21d339'),('human','human',24,300,'a96dfb21d8268b6d')]:
 dd=f/('mixed-verified-05-'+a);pf=dd/'proof.json';m=read(pf);ver.append(dig(pf));assert dig(pf).startswith(tag)
 assert all(dig(dd/k)==v for k,v in m['outputs'].items())and m['body_count']==n and m['cases']==num and m['runtime'][0]=='d9bca9e2fa09800d'and m['seed']==880605
 assert m['control_source']==dig(zc/'teams.json')
 co1=[x for x in rows(team/'cases.csv')if x['mode']==mode];co2={(x['round'],x['side'],x['actor_id']):x for x in rows(team/'groups.csv')if x['mode']==mode}
 typed=rows(dd/'types.csv');units=rows(dd/'units.csv');cases=rows(dd/'cases.csv')
 assert len(typed)==len(co2)and len(units)==n and len(cases)==len(co1)==num
 for x in typed:
  q=co2[x['round'],x['side'],x['actor']]
  assert all(q[k]==x[k]for k in ['alive','hp','count','spend']) and q['hp0']==x['initial']
  assert sum(int(u['final_hp'])for u in units if all(x[k]==u[k]for k in ['round','side','actor']))==int(q['hp'])
 summary={}
 for j,(x,y) in enumerate(zip(cases,co1,strict=True)):
  assert all(x[k]==y[k]for k in ['round','package','profile','gap','orientation','ticks'])and x['result']==y['winner'].lower()
  assert (int(y['a']),int(y['b']))==(sets[j]['spend_a'],sets[j]['spend_b'])
  t=co2[x['round'],'A',subject];assert t['hp0']=='126000' and t['count']=='1'and t['spend']=='1250'
  key=x['package']+'/'+x['profile'];vals=summary.setdefault(key,dict(wins=0,tank_hp=[],team_hp=[],opposing_hp=[]))
  vals['wins']+=int(x['result']=='a');vals['tank_hp'].append(int(t['hp']));vals['team_hp'].append(float(x['a_credit_hp_pct']));vals['opposing_hp'].append(float(x['b_credit_hp_pct']))
  if a=='field':ref[j]=x['result']
  else:assert ref[j]==x['result']
 for k,v in summary.items():
  if k.startswith('buzz-tank/'):assert v['wins']==4 and min(v['tank_hp'])>0
  if k in ['dis-tank/launcher','dis-tank/disc-line','tank-only/rockets','tank-only/small-launcher']:assert not v['wins'] and max(v['tank_hp'])==0
 assert summary['dis-tank/tank-line']['wins']==3 and min(summary['buzz-tank/launcher']['tank_hp'])==2130
 info[a]=summary;seq.append(m['sequence'])
first=next((i for i,(x,y) in enumerate(zip(*seq),1)if x!=y),None)
print('first sequence change',first,'prior review',pr['first_difference'])
def first_named(name,fields):
 v,y=[rows(f/('mixed-verified-05-'+a)/(name+'.csv'))for a in ('field','human')]
 return next((int(x['round'])for x,z in zip(v,y)if any(x[k]!=z[k] for k in fields)),None)
unit=first_named('units',['first_hit','last_hit','damage_series'])
team_diff=first_named('cases',['result','ticks','a_hp','b_hp','a_living','b_living'])
assert first==unit==11 and team_diff==int(pr['first_difference'])==16
report=dict(time=dt.datetime.now(dt.timezone.utc).isoformat(),source=dig(prior),packet=dig(team/'proof.json'),scope='Equal cost change of escorts, same dry tank positions and defense. Screen counts vary. Human-stance probes remain scripted. Full match snapshots may include upgraded or charged units. No measured shot attribution. Earlier crystals separate.',prior_price=old['price'],direct=direct,verified_games=standard,readiness=obs,raw=dig(zc/'field.json'),preflight=dig(f/'combined-human5-preflight.json'),arms=ver,first_difference=first,first_team_total_difference=team_diff,detail=info,base_outcome='12/12 dry tank formation wins with a Buzzer screen, 3/12 with anti-armor screen, same results at second stance. 0/8 against unescorted rocket controls. The counter is real, the near-loss at 2130 HP is material. Mixed air and hidden targets were not tested.')
print(write_one(f/'scrin-mixed05-audit.json',report))
