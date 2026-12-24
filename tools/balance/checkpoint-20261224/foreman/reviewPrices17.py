from pathlib import Path as p
import hashlib, json, re, csv, datetime as dt, collections as co
ev=p(__file__).resolve().parent.parent
def sha(data):return hashlib.sha256(data).hexdigest()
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
 at=read(out)['at']
 body=dict(at=at,**payload)
 encoded=json.loads(json.dumps(body))
 sign=write_one(out,encoded);records=[]
 for roster_kind,actor,status,conditions in items:
  assert status in ('role','technical','integrated','open') and actor==actor.lower()and conditions.strip()and actor in scope_rows
  records.append(dict(id=actor,kind=roster_kind,state=status,asof=at,proof=out.relative_to(ev).as_posix(),sha256=sign,open=conditions))
 new=f/'verified'/('%04d-%s.json'%(seq,what))
 print(out.name,sign,new.name,write_one(new,{'items':records}))
scope_rows={r['actor_id']:r for r in rows(ev/'roster-start-d3b167a46a47.csv')}

d=cd/'base-1219';r=read(f/'reader-crosscheck-01.json')
assert dig(d/'technical.csv')=='ebc48d6811984a00b6e4f9c2c424f6e8c011d6da0d90605d17cc88c0b469bd51'
assert dig(d/'native.csv')=='2e5730e9311eeb04fba0e8387a4b76af8ceb0ecadd2dddb092bd97a5f4a199e6'
actors0={};data={};output={};mark=[]
for src in rows(d/'sources.csv'):
 n=src['name'];file=(cd/src['path']).resolve()
 assert file.parent==f/'rules-reader' and src['sha256']==dig(file)==r['images'][n]['sha']
 obj=read(file)
 for row in rows(d/'native.csv'):
  if row['image']!=n:continue
  who=row['actor_id'];a=obj['rules'][who]
  assert sha(a.encode())==row['native']and row['same_as_stock']=='True'
  assert actors0.setdefault(who,row['native'])==row['native']
  assert row['price']==scope_rows[who]['cost']and row['hp']==scope_rows[who]['hp']
  assert '\tCost: '+row['price']+'\n' in a and '\tHP: '+row['hp']+'\n'in a and '\tSpeed: '+row['speed']+'\n'in a
  for sub,w,sh in json.loads(row['weapon_hashes']):
   assert sha(obj['weapons'][w].encode())==sh and '\tWeapon: '+w+'\n'in a
  data[n,who]=row
assert len(actors0)==19 and len(data)==38
groups=['w3-09','w3-10','w3-11','w3-06','escort01-stock','escort01-trial']
picks={i:snapshot(i)for i in groups}
limits={
'latinsyndicate_tankkiller':('w3-09',270,3,'Direct armor and fighter defense only. Weak against line infantry. No ordinary post-starter production evidence or elite comparison.'),
'forgotten_rocketinfantry':('w3-09',300,3,'Preserve the 19.233 percent weakest armor win as a sensitivity concern. Chemical upgrade, additional maps and human order checks remain.'),
'scrin_buzzers':('w3-10',120,4,'Infantry contact role. Separate free spawns, openings, blocked approaches and escort screens. Release sprite availability needs package verification.'),
'scrin_seeker':('w3-11',650,4,'Light vehicle hunting and AA, exposed to anti-armor. No cloak detection, water movement or player micro clearance.'),
'scrin_devourer_tank':('w3-11',1250,3,'Dry anti-tank job only. Real failures vs Technical, Recon Ranger and TS Nod Buggy require retest after escort changes. Check Tiberium bonus separately.'),
'cabal_cyborgreaper':('w3-11',1100,4,'Missile walker job only. Entrapment, upgrade substitution, tech cost, sustained denial and late field use remain open.')}
for c in rows(d/'technical.csv'):
 k=c['actor_id'];pack,price,nt,lim=limits[k]
 z=cd/'decisions'/(c['event']+'.json');assert dig(z)==c['sha256']
 dec=read(z);assert dec['actor_id']==k and dec['decision']=='retain'and int(dec['price'])==int(c['credits'])==int(data['stock',k]['price'])==price
 pp=[x for x in picks[pack]if x['subject']==k]
 assert len(pp)*4==int(c['cases'])
 target=[x for x in pp if x['role']=='intended'];counter=[x for x in pp if x['role']=='counter']
 assert len(target)==nt and all(x['won']=='4'for x in target)
 assert counter and all(x['lost']=='4'for x in counter)
 assert min(float(x['minimum_hp_margin'])for x in target)==float(c['own_floor'])
 assert min(-float(x['max_hp_margin'])for x in counter)==float(c['counter_floor'])
 st=[x for x in rows(f/pack/'rounds.csv')if x['actor_id']==k]
 assert all(x['subject_stance']==x['opponent_stance']=='AttackAnything'and 100*abs(int(x['spend'])-int(x['opponent_spend']))<=5*min(int(x['spend']),int(x['opponent_spend']))for x in st)
 assert all(sum(1 for t in st if t['opponent']==x['target']and t['gap']=='12' and t['outcome']=='won')==2 for x in target)
 output[k]=dict(lead=c['event'],file=c['sha256'],price=price,field=dec['blocker'],rationale=c['price_basis'],native=data['stock',k],matches=pp,limits=lim)
 mark.append(('primary_combat',k,'technical',lim+' Integrated game and owner approval remain separate.'))
assert set(output)==set(limits)
def match(pack,k,t):
 row,=[a for a in picks[pack]if a['subject']==k and a['target']==t];return row
ff='forgotten_rocketinfantry';la='latinsyndicate_tankkiller';sc='scrin_seeker';reap='cabal_cyborgreaper'
assert match('w3-09',ff,la)['won']=='2'and match('w3-09',ff,'asianalliance_tankkiller')['lost']=='4'and match('w3-09',la,'asianalliance_tankkiller')['won']=='1'
assert match('w3-11',reap,sc)['won']=='4'and match('w3-11',sc,'ts_gdi_hovermlrs')['won']=='4'and match('w3-10','scrin_buzzers','asianalliance_alligator')['won']=='4'
k='scrin_devourer_tank'
assert match('w3-11',k,'tkm_abrams')['won']=='4'and all(match('w3-06',k,op)['lost']=='4'for op in ('tkm_technical','ra1_allies_reconranger'))
for op in ('tkm_technical','ra1_allies_reconranger','ts_nod_attackbuggy'):
 assert match('escort01-stock',op,k)['won']=='4' and match('escort01-trial',op,k)['lost']=='4'
info=dict(technical=output,reader=dig(f/'reader-crosscheck-01.json'),source={k:dig(f/k/'proof.json')for k in groups},pricing=dig(d/'technical.csv'),scope='Technical retention of listed base prices against common goals and peers under adverse and close starts. Active base gates checked in resolved rules. 38 native hash checks over 19 actors. No rank, complete variant, human or faction signoff. Shared counter dependencies remain open.')
issue_record(17,'six-technical-prices','six-prices-1219.json',info,mark)
