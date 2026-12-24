"""Check the frozen candidate against the incident, resolver, actual active image trees and originals."""
from pathlib import Path
from datetime import datetime,timezone
import collections as co,re,json,hashlib,csv
d=Path(__file__).resolve().parent
ev=d.parent
s=ev/'combat-coverage'
def read(f):return f.read_text(encoding='utf-8-sig')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())
def blocks(f):
 z={}
 for line in read(f).splitlines():
  if not line:continue
  if not line.startswith('\t'): key=line.split(':')[0]; assert key not in z;z[key]=[line]
  else:z[key].append(line)
 return z
def mappings(z,key):return dict(t.strip().split(': ',1) for t in z[key][1:] if ': ' in t)
proof=dict(status='Static and native resolver checks. In-game trigger and presentation separate.',at=datetime.now(timezone.utc).isoformat(),candidates={},sequences={},actors={})
for pack,tag in [('harkonnen-death-01','harkonnen-death-01'),('death-siblings-01','death-siblings-02')]:
 r=s/pack; target=d/'intake'/tag
 q=load(r/'receipt.json'); src=load(target/'proposed.json')
 assert q['patch']==sha(r/'change.patch') and src['patch_sha256']==sha(target/'proposed.patch') and q['files']==src['paths']
 def sections(f):return sorted(re.split(r'(?m)^--- a/',read(f))[1:])
 assert sections(r/'change.patch')==sections(target/'proposed.patch') and len(q['files'])==len(sections(r/'change.patch'))
 for path,v in q['files'].items():
  for side in ('before','after'):
   assert sha(r/side/path)==v[side]==sha(target/side/path)
 proof['candidates'][tag]={'worker_receipt':sha(r/'receipt.json'),'frozen':sha(target/'proposed.json'),'patch':q['patch'],'intake_patch':src['patch_sha256'],'same_hunks':True,'files':src['paths']}
base=ev/'economy/full-paired/economy_14_atreides_vs_harkonnen'
ex=next((base/'games').rglob('exception-*.log'))
assert not load(base/'proof.json')['valid'] and 'Image ' in read(ex) and 'harkonnen_sardaukar_baron_elite' in read(ex) and 'die1' in read(ex)
proof['incident']=dict(path=str(ex.relative_to(ev)),sha256=sha(ex))
hr='harkonnen_sardaukar'
bfile=d/'harkonnen-01-integration-before'/(hr+'.yaml'); afile=d/'harkonnen-01-mobile-after'/(hr+'.yaml')
br=blocks(bfile); ar=blocks(afile)
assert set(br)-set(ar)=={'WithDeathAnimation@effect'} and not set(ar)-set(br)
assert [k for k in ar if br[k]!=ar[k]]==['WithDeathAnimation']
assert ar['WithDeathAnimation']==br['WithDeathAnimation']+['\tUseDeathTypeSuffix: false']
im='harkonnen_sardaukar_baron_elite'
assert mappings(ar,'RenderSprites')['Image']==im and mappings(ar,'WithDeathAnimation')['CrushedSequence']=='die-crushed'
assert mappings(br,'WithDeathAnimation')['ExplosionDeath']=='1' and mappings(br,'WithDeathAnimation@effect')['FireDeath']=='5'
proof['actors'][hr]=dict(before=sha(bfile),after=sha(afile),image=im,regular='die',crushed='die-crushed',tested_types=['ExplosionDeath','FireDeath'])
for actor,image,trigger,seq,group in [('ordos_facedancer','ordos_facedancer','SmallExplosionDeath','3','death-01-actors'),('ts_nod_engineer','altengi','SmallExplosionDeath','3','death-01-actors'),('MOEBIUS','moebius','ElectricityDeath','7','death-01-neutral-actors'),('CHAN','chan','ElectricityDeath','7','death-01-neutral-actors')]:
 f=d/group/(actor+'.yaml');tree=blocks(f)
 assert mappings(tree,'RenderSprites').get('Image',actor.lower())==image
 refs=[(k,mappings(tree,k)[trigger]) for k in tree if k.startswith('WithDeathAnimation') and trigger in mappings(tree,k)]
 assert any(v==seq for k,v in refs)
 proof['actors'][actor]=dict(native=sha(f),image=image,trigger=trigger,requested=refs)
for image,added in [(im,''),('ordos_facedancer','die3'),('altengi','die3'),('chan','die7'),('moebius','die7')]:
 bf=d/'death-01-seqs-before'/(image+'.yaml');af=d/'death-01-seqs-after'/(image+'.yaml')
 a=blocks(af); b=blocks(bf)
 assert set(a)-set(b)==({added} if added else set()) and all(a[k]==val for k,val in b.items())
 if image==im:
  assert 'die-crushed' in a and 'die1' not in b
  ref=mappings(a,'die');assert int(ref['Start'])+int(ref['Length'])*int(ref['Facings'])==240
 elif added=='die3':assert mappings(a,'die2')==mappings(a,'die3') and mappings(a,'die3')['Length']=='15'
 else:assert mappings(a,'die7')=={'Filename':'electro.shp','Length':'*'}
 proof['sequences'][image]=dict(before=sha(bf),after=sha(af),new=added,expected=mappings(a,added or 'die'))
with (d/'death-native-proof.json').open('x',encoding='utf-8') as f:json.dump(proof,f,indent=2)
print('Resolver proof',len(proof['actors']),len(proof['sequences']),sha(d/'death-native-proof.json'))
