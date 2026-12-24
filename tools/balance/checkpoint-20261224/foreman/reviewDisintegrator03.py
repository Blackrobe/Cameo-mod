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

k='scrin_disintegrator'
at0=read(f/'verified/0011-scrin-disintegrator-technical.json')['items'][0]
assert at0['id']==k and at0['state']=='technical'and dig(ev/at0['proof'])==at0['sha256']
lead=cd/'decisions/scrin_disintegrator-005.json'
assert read(lead)['decision']=='retain' and int(read(lead)['price'])==150
sie=f/'siege-screen-93121-verified.json'
assert dig(sie)=='43790f456231717a10d8e72c0487520f4245ddeeaeb936c3a292b9d7a8410771'
mp=f/'walker-integrated-03.json'
assert dig(mp).startswith('05e6a1a91edfc5a8')
reader=f/'reader-crosscheck-01.json'
assert read(mp)['reader']==dig(reader)
for n,arr in read(reader)['deltas'].items():
 assert not {'scrin_disintegrator','ScrinDisintegratorBeam','scrin_portal','ts_nod_powerplant','ts_nod_lightinfantry'}.intersection(arr)
regular=[r for r in snapshot('w3-01')if r['subject']==k]
assert len(regular)==5 and all((r['won']=='4'and float(r['minimum_hp_margin'])>=42.35)if r['role']=='intended'else r['lost']=='4'for r in regular)
other=[r for r in snapshot('w3-08')if r['target']==k];assert len(other)==6 and all(q['lost']=='4'for q in other)
def dataset(m):
 path=f/('mixed-verified-03-'+m);d=read(path/'proof.json')
 assert dig(path/'proof.json')==read(f/'combined-comparison-03.json')['inputs'][m]
 assert all(dig(path/name)==sign for name,sign in d['outputs'].items())
 return [z for z in rows(path/'types.csv') if z['side']=='A'and z['actor']==k]
mixed={m:dataset(m)for m in ['native','human']}
def four(x):return len(x)==4
for mode,gg in mixed.items():
 x1=[r for r in gg if r['package']=='one-walker' and r['profile']=='armor-escort']
 x2=[r for r in gg if r['package']=='one-walker' and r['profile']=='disc-screen']
 assert four(x1) and four(x2)
 assert all(r['count']=='7'and int(r['alive'])>=1 and float(r['remaining_pct'])>=64 for r in x1)
 assert all(r['alive']=='0'for r in x2)
for profile,good in [('armor-escort',True),('disc-screen',False)]:
 d0=[r for r in mixed['native'] if r['package']=='disintegrators'and r['profile']==profile]
 assert four(d0)and all((int(r['alive'])>0)==good for r in d0)
fp=f/'field1200/actors.csv'
assert dig(fp)==read(f/'field1200/match-index.json')['files']['actors.csv']
base=rows(fp)
live=[r for r in base if r['actor']==k and r['faction']=='scrin']
assert len(live)==9 and len({r['uid']for r in live})==8 and len({r['opponent']for r in live})==4
for r in live:
 plants=[i for i in base if i['seat']==r['seat']and i['uid']==r['uid']and i['actor']=='scrin_portal']
 assert len(plants)==1 and int(plants[0]['first_placed'])<=int(r['first_queued'])<=int(r['first_ready'])<=min(int(r['earliest_above_start_count']),int(r['first_contact_after_ready']))
 assert r['seat_matches_roster']==r['producer_matches_roster']=='True'
sumv=lambda x,j:sum(int(i[j])for i in x)
assert (sumv(live,'created'),sumv(live,'lost'))==(1042,933)
selected=[r for r in live if r['uid']in read(mp)['verified_across_builds']]
assert (len(selected),len({r['map']for r in selected}),sumv(selected,'created'),sumv(selected,'lost'),sumv(selected,'combat_kill_credit'))==(4,2,670,589,45070)
assert any('ts_nod_tiberiumrefinery'in json.loads(r['opponents_credited'])for r in live)
assert any('ts_gdi_vulcantower'in json.loads(r['credited_attackers'])for r in selected)
risk='Reopen upon changes to anti-armor peers, infantry screens, escort damage or entry cost. Exposed and guarded buildings use explicit attacks. Different distances to footprint at the two orientations. Economic assistance in field matches. Later research, clean player economy, manual controls, faction and human acceptance are separate.'
out=dict(decision='Retain the 150-credit stock Disintegrator as early anti-armor and objective demolition. Its short reach, lack of AA and dependence on protection from infantry justify that price against the reviewed peers.',prior=at0,lead=dig(lead),source=dig(reader),direct=regular,reversed=other,guarded=dig(sie),mixed_hash=dig(f/'combined-comparison-03.json'),mixed=mixed,field=live,lookup=dig(fp),verified=[r['uid']for r in selected],linked=read(mp)['images'],explanation='Open plant falls 4/4 against four and eight attackers; guarded versus eight same-price attackers falls 1/4. The three surviving plants retain 1420, 49930 and 12200 HP. All guards finish undamaged. The eight attackers were ordered at the plant. Distinct from the eight mixed starts against mobile armor and the eight defeats facing Disc and rifles. Reversed heavy Koda holds one low 19.145% remaining group sample, watched separately.',limits=risk)
issue_record(15,'scrin-disintegrator','disintegrator-integrated-03.json',out,[('primary_combat',k,'integrated',risk)])
