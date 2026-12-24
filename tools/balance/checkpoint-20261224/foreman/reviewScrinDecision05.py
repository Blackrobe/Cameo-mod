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

sub='scrin_devourer_tank';p5=f/'scrin-mixed05-audit.json';v=read(p5);assert dig(p5)=='a71bdc4c8b7bd18bf393a43748af65fee71cc4e34d3adfed1c1ef3fe3e3f3b3d'
ad=cd/'FOREMAN-UPDATE-1321.md';assert 'Retain $1250 dry Devourer anti-armor scope' in ad.read_text(encoding='utf-8-sig')
assert dig(cd/'mixed-proof-05/proof.json')==v['packet'] and dig(f/'scrin-mixed04-audit.json')==v['source']
assert dig(f/'six-prices-1219.json')==v['prior_price']
assert len(v['readiness'])==8 and len(v['verified_games']['uses'])==4 and v['first_difference']==11 and v['first_team_total_difference']==16
snap=read(f/'scrin-mixed04-audit.json'); assert sub in snap['verified_base']
assert sum(q['wins']for k,q in v['detail']['field'].items() if k.startswith('buzz-tank/'))==12
assert all(v['detail'][arm]['buzz-tank/launcher']['tank_hp']==[2130,2130,126000,126000]for arm in ('field','human'))
source=rows(f/'field1312/actors.csv')
field=[u for u in source if u['actor']==sub and u['uid']in {i['uid']for i in v['verified_games']['uses']} and u['faction']=='scrin']
assert len(field)==4 and all(u['seat_matches_roster']==u['producer_matches_roster']=='True'and u['first_queued']and int(u['first_queued'])<int(u['first_ready'])<=int(u['earliest_above_start_count']) for u in field)
assert len(set(u['home']for u in field))>=2 and len({u['map']for u in field})==2
assert [sum(int(u[k])for u in field)for k in ('created','lost','combat_kill_credit')]==[92,55,107662]
item=dict(lead=dig(ad),mixed=dig(p5),source=dig(f/'field1312/actors.csv'),earlier=v['source'],prices=v['prior_price'],field_images=snap['physical'],primary=v['direct'],games=v['verified_games'],review='Retain base $1250, anti-armor with credible infantry launcher counters. Four matched field games against TS GDI in both directions across two maps on verified images, plus dry controlled orders. Twelve primary wins with a minimum 38.459%, 0/8 rocket control, $600 Buzzer screen much stronger here than $600 additional anti-tank. Swapped screen changes the roster. At close range only 2130 tank HP left against the five rocket line, twice per stance. Damage chronology diverges in 11, terminal team totals in 16. No claim the charged weapon or natural unit rank caused field outcomes. Mix results depend on current enemy lines. Keep other opponents, counters to Buzzers, upgrade timing, crystal exposure and manual play open.')
issue_record(23,'devourer-dry','scrin-devourer-stock-05.json',item,[('primary_combat',sub,'integrated','Base uncharged anti-armor. Reopen for rifle, Wolverine, Buzzer, launcher or deployment changes. Crystal damage, harassment, varied escorts and human approval outstanding.')])
