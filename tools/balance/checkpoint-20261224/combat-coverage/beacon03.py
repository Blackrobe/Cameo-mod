from palace_ui import *
root=mc.ROOT;src=root/'ornistrike-02';old=json.loads((src/'receipt.json').read_bytes());m=load_manifest(mc.mobile)
assert all(mc.mobile/f in m.rules for f in [bp,ap])
seq,=[p for p in m.sequences if re.search(r'(?m)^beacon:',p.read_text(encoding='utf-8-sig'))]
chunk=re.search(r'(?m)^beacon:.*\n(?:[\t #].*\n|\n)*',seq.read_text(encoding='utf-8-sig'))[0]
assert '\tairstrike:\n\t\tFilename: bombicon.shp\n\t\tOffset: 0,-42'in chunk
assert '\tclock:\n\t\tFilename: beaconclock.shp\n\t\tLength: *\n\t\tOffset: 0,-42'in chunk
clock,=list((mc.mobile/'mods/cameo').rglob('beaconclock.shp'))
assert clock.stat().st_size>0
db=json.loads((mc.base/'foreman/rules-reader/integration-03.json').read_bytes())
rules={k.lower():v for k,v in db['rules'].items()}
assert all('\tClockSequence: clock\n'in rules[n]for n in ('td_gdi_communicationscenter','japan_japaneseairfield','army_radio'))
ex,=list((mc.base/'economy').glob('palace-airstrike-ornistrike02-probe-*0605Z/**/exception*.log'))
log=ex.read_text(encoding='utf-8-sig');assert all(t in log for t in ['Beacon.cs:line 81','PlayFetchIndex','AirstrikePower.cs:line 208'])
ref=mc.read(src/'after'/bp);sig='\t\tBeaconPosters:\n\t\t\t1: airstrike\n';extra='\t\tClockSequence: clock\n'
b=mc.canon(ref).decode();t=mc.part(b,host,[(sig,sig+extra)])
assert t.count(extra)==b.count(extra)+1 and t.replace(sig+extra,sig,1)==b
assert all(k in t for k in ['DisplayBeacon: True','DisplayRadarPing: True','1: atreides_ornithopter_bomber','Actors: atreides_fremen, atreides_fremen, atreides_fremen'])
final=mc.eol_like(ref,t)
for name,phase,paths in [('ornistrike-beacon-03','after',[bp]),('ornistrike-03','before',[bp,ap])]:
 folder=root/name;patch=b'';files={}
 for f in paths:
  a=mc.read(src/phase/f);assert mc.h(a)==old['files'][f][phase]
  if phase=='before':assert mc.canon(a)==mc.canon(mc.baseline(f))
  e=final if f==bp else mc.read(src/'after'/f)
  if f==ap:assert mc.h(e)==old['files'][ap]['after']
  for q,v in [('before',a),('after',e)]:mc.save_copy(folder,q,f,v)
  files[f]=dict(before=mc.h(a),after=mc.h(e))
  patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,mc.canon(a).splitlines(True),mc.canon(e).splitlines(True),('a/'+f).encode(),('b/'+f).encode()))
 mc.write_new(folder/'change.patch',patch)
 for k,opt in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','--no-optional-locks','-C',str(folder/k),'apply','--check','--whitespace=error',*opt,str(folder/'change.patch')],check=True,capture_output=True)
 rec=dict(old,files=files,patch=mc.h(patch),parent='ornistrike-02'if phase=='after'else'original 59',scope='Requires clock when poster and flight fraction exist. Keep enabled poster, camera, radar, permissions, timing, palettes, HUD, Fremen and bomber unchanged from 02. Extra ground decorations remain optional. No artist or gameplay clearance.',beacon=dict(sequence=seq.relative_to(mc.mobile).as_posix(),sha256=mc.h(seq.read_bytes()),clock=clock.relative_to(mc.mobile).as_posix(),asset=mc.h(clock.read_bytes()),exception=mc.h(ex.read_bytes()),cause='AirstrikePower.cs:208 passes a non-null flight fraction. Beacon.cs:81 requires ClockSequence. Clock and airstrike have matching offsets.'))
 mc.write_new(folder/'receipt.json',(json.dumps(rec,sort_keys=True,indent=1)+'\n').encode())
 print(name,rec['patch'],files[bp]['after'])
