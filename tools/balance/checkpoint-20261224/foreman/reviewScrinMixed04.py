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

players=('scrin_buzzers','scrin_seeker','scrin_devourer_tank')
fnd=cd/'mixed-proof-04';primary=read(f/'six-prices-1219.json')
assert dig(f/'six-prices-1219.json').startswith('9452f8700683')
proof=read(fnd/'proof.json')
direct={who:[]for who in players}
for name in ('w3-10','w3-11'):
 for r in snapshot(name):
  if r['subject'] in direct:direct[r['subject']].append(r)
for who,records in direct.items():
 assert len(records)==6 and primary['technical'][who]['price']==int(scope_rows[who]['cost'])
 assert sum(int(u['won'])for u in records if u['role']=='intended')==(12 if who==players[-1]else 16)
 assert all(int(t['lost'])==4 for t in records if t['role']=='counter')and sum(int(t['won'])for t in records if t['role']=='peer')==4
 assert read(cd/'decisions'/(who+'-005.json'))['decision']=='retain'
roll={};linked={};loads={}
for name in ('field01-image-use-29-32.json','field02-image-use-33-34.json'):
 w=read(f/name);linked[name]=dig(f/name)
 tag='field-build-'+name[5:7]
 assert dig(f/tag/'runtime-proof.json')==w['image']
 for game in w['groups']:
  if game['run'].split('_')[1]in ('31','32','33','34'):loads[game['uid']]=(tag,game)
assert len(loads)==4
m=f/'field1223';meta=read(m/'match-index.json');assert all(dig(m/k)==s for k,s in meta['files'].items())
seats={(x['uid'],x['seat']):x for x in rows(m/'sides.csv')};events={(x['uid'],x['seat'],x['actor']):x for x in rows(m/'actors.csv')}
for who in players:
 data=[]
 for r in rows(fnd/'occurrence.csv'):
  if r['uid'] not in loads or r['id']!=who:continue
  uid=r['uid'];seat=r['seat'];tag,raw=loads[uid];mm,=[u for u in meta['proof']if u['uid']==uid]
  assert mm['seed']==raw['seed']and p(mm['source_path']).name==raw['run']and dig(ev/mm['source_path']/'proof.json')==raw['source']
  seatdata=seats[uid,seat];x=events[uid,seat,who]
  assert seatdata['faction']=='scrin' and seatdata['opponent']=='ts_gdi' and float(seatdata['insurance_pct'])>0
  assert x['seat_matches_roster']==x['producer_matches_roster']=='True'
  for first,second in [('created','created'),('lost','lost'),('combat_credit','combat_kill_credit'),('above_starts','earliest_above_start_count'),('queued','first_queued'),('ready','first_ready')]:
   assert r[first]==x[second],(who,first,r[first],x[second])
  assert int(r['queued'])<int(r['ready'])<=int(r['above_starts'])and r['own']==r['possible_before_change']=='1'
  data.append(dict(uid=uid,seat=seat,opponent=r['opponent'],home=seatdata['home'],image=tag,created=int(r['created']),lost=int(r['lost']),credit=int(r['combat_credit']),taken=json.loads(x['credited_attackers']),inflicted=json.loads(x['opponents_credited']),queue=int(r['queued']),ready=int(r['ready']),seen=int(r['above_starts']),insurance_pct=r['insurance_pct'],result=r['result']))
 assert len(data)==4 and len({r['home'] for r in data})>=2 and {r['result']for r in data}=={'won','lost'}
 roll[who]=dict(uses=data,total={k:sum(t[k] for t in data)for k in ('created','lost','credit')})
variants={};images=read(f/'reader-crosscheck-01.json')['images']
for label in ('stock','field-build-01','field-build-02','integration-04'):
 file=f/'rules-reader'/(label+'.json')
 if label!='integration-04':assert dig(file)==images[label]['sha']
 else:assert dig(file)==read(f/'cabal-after-04.json')['after']
 d=read(file);marks={}
 for k in players:
  armed=set(re.findall(r'(?m)^\tWeapon: (\S+)$',d['rules'][k]))
  assert armed
  m2={name.lower():v for name,v in d['weapons'].items()};marks[k]=dict(actor=sha(d['rules'][k].encode()),weapons={w:sha(m2[w.lower()].encode())for w in sorted(armed)})
 variants[label]=marks;del d
assert all(v==variants['stock']for v in variants.values())
mixed={};norm=[]
for arm in ['field','human']:
 folder=f/('mixed04-'+arm);info=read(folder/'proof.json')
 assert info['seed']==880604 and all(dig(folder/k)==v for k,v in info['outputs'].items())
 cases=rows(folder/'cases.csv');types=rows(folder/'types.csv');units=rows(folder/'units.csv')
 assert len(cases)==(36 if arm=='field'else 16)and len(units)==(300 if arm=='field'else 208)
 norm.append([x['result'] for x in cases[:16]])
 groups=[]
 for pkg,profile in sorted(set((t['package'],t['profile'])for t in cases)):
  group=[t for t in cases if(t['package'],t['profile'])==(pkg,profile)];assert len(group)==4
  loss={};wins=sum(t['result']=='a'for t in group)
  for who in players:
   records=[r for r in types if r['actor']==who and r['package']==pkg and r['profile']==profile]
   if records:loss[who]=dict(alive=sum(int(t['alive'])for t in records),brought=sum(int(t['count']) for t in records),min_hp=min(float(t['remaining_pct'])for t in records))
  groups.append(dict(team=pkg,against=profile,wins=wins,result=loss))
  if pkg in ('buzz-tank','buzz-seeker'):
   assert wins==(1 if (pkg,profile)==('buzz-seeker','tank-line')else 4)
   if pkg=='buzz-tank':assert loss[players[-1]]['alive']==4 and loss[players[-1]]['min_hp']>=79.9
   else:assert loss['scrin_seeker']['alive']==(8 if profile=='disc-line'else int(arm=='human'))
 mixed[arm]=dict(source=dig(folder/'proof.json'),cases=groups,counts=len(units))
assert norm[0]==norm[1]
result=dict(verified_base=variants['stock'],direct=direct,physical=linked,verified_games=roll,arms=mixed,judgments={k:dig(cd/'decisions'/(k+'-005.json'))for k in players},price=dig(f/'six-prices-1219.json'),prior=dig(fnd/'proof.json'),observed=dig(fnd/'occurrence.csv'),sources=dig(f/'field1223/match-index.json'),limits='All four image-linked games vs TS GDI, two distinct maps, both seats, independent seeds. Other opponents appear in the complete corpus. Assisted budgets. Pre-modifier observations do not isolate condition, rank or killer. No direct threat-value attribution for mixed teams. Scripted human stances only. Hold dry Devourer pending overmatch, separate crystal testing.')
dest=f/'scrin-mixed04-audit.json'
if dest.exists():assert read(dest)==result
else:write_one(dest,result)
print(dig(dest),[roll[k]['total']for k in players])
