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

ng=f/'rules-reader';old=f/'ornistrike-02-native.json';o=read(old)
d=cd/'ornistrike-03';rr=read(d/'receipt.json');be=rr['beacon']
tr=f/'ornistrike-03-read-only/read-only-proof.json'
a=ng/'ornistrike-02.json';b=ng/'ornistrike-03.json';v=read(tr)
assert dig(a)==o['reader'] and dig(b)=='6aaa3173b8ce9c2b808b2514c93b7575f723921a744550a188e026d53d490f92'
assert v['inputs']==dig(d/'receipt.json') and v['patch']==dig(d/'change.patch') and v['after'].startswith('93a8cae723cbaa10')
s=read(a);t=read(b)
assert s['weapons']==t['weapons'] and len(t['weapons'])==3639
assert set(s['rules'])==set(t['rules']) and len(t['rules'])==4523
assert [x for x in s['rules'] if s['rules'][x]!=t['rules'][x]]==['atreides_palace']
p2=s['rules']['atreides_palace'];p3=t['rules']['atreides_palace']
assert p3.count('\n\tClockSequence: clock\n')==1 and p3.replace('\n\tClockSequence: clock\n','\n')==p2, [line for line in p3.splitlines() if 'Beacon' in line or 'Clock' in line]
assert rr['asset_check']==o['assets']and rr['ftl']==o['ftl']
man=(root/'mods/cameo/mod.yaml').read_text(encoding='utf-8-sig')
assert '\n\tcameo|sequences/misc.yaml' in man and 'cameo|bits: bits'in man
m=root/be['sequence']; assert dig(m)==be['sha256'] and dig(root/be['clock'])==be['asset']
text=m.read_text(encoding='utf-8-sig').split('\nbeacon:\n',1)[1].split('\n\n',1)[0]
assert '\tairstrike:\n\t\tFilename: bombicon.shp\n\t\tOffset: 0,-42'in text and '\tclock:\n\t\tFilename: beaconclock.shp\n\t\tLength: *\n\t\tOffset: 0,-42'in text
exception,=(eco/'palace-airstrike-ornistrike02-probe-20261224T0605Z').rglob('exception*.log')
assert dig(exception)==be['exception'] and 'Beacon..ctor' in exception.read_text(encoding='utf-8-sig',errors='replace')
engine=root/'engine/OpenRA.Mods.Common'
bc=engine/'Effects/Beacon.cs';ac,=engine.rglob('AirstrikePower.cs')
assert 'clock.PlayFetchIndex(clockSequence' in bc.read_text() and 'ClockSequence' in ac.read_text()
print(write_one(f/'ornistrike-03-native.json',dict(time=dt.datetime.now(dt.timezone.utc).isoformat(),prior=dig(old),reader=dig(b),before=dig(a),packet=dig(d/'receipt.json'),patch=dig(d/'change.patch'),files=v['delta'],sources=rr['files'],runtime=v['after'],preflight=dig(tr),change='atreides_palace.ClockSequence=clock vs 02 only',weapons_preserved=len(s['weapons']),rules=len(t['rules']),asset=be,sources_engine=[dig(bc),dig(ac)],pending='Native three new units, airstrike against separated target through exit with actual physical files, interception, visual owner review.')))
