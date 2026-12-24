from rifle_04 import *
import escort_trial as et
import csv
def combine():
 label='rifle-escort-06'
 q=D/label
 a,b=D/'rifle-escort-05',D/'wolverine-06'
 pa,pb=[jload(z/'receipt.json')['files']for z in (a,b)]
 assert len(set(pa)&set(pb))==1
 patch=b'';rec={}
 for f in sorted(set(pa)|set(pb)):
  base=mc.read((a if f in pa else b)/'before'/f)
  after=mc.read((a if f in pa else b)/'after'/f)
  if f in pa and f in pb:
   assert base==mc.read(b/'before'/f)
   before=mc.canon(base).rstrip(b'\n')
   more=mc.canon(mc.read(b/'after'/f))
   assert more.startswith(before+b'\n\n')
   after=mc.eol_like(base,(mc.canon(after).rstrip(b'\n')+more[len(before):]).decode())
  for stage,blob in [('before',base),('after',after)]:mc.save_copy(q,stage,f,blob)
  rec[f]=dict(before=mc.h(base),after=mc.h(after))
  patch+=b''.join(x if x.endswith(b'\n') else x+b'\n\\ No newline at end of file\n' for x in difflib.diff_bytes(difflib.unified_diff,mc.canon(base).splitlines(True),mc.canon(after).splitlines(True),('a/'+f).encode(),('b/'+f).encode()))
 strict(q/'change.patch',patch)
 for phase,extra in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','--no-optional-locks','-C',str(q/phase),'apply','--check','--whitespace=error',*extra,str(q/'change.patch')],check=True)
 strict(q/'receipt.json',jsonb(dict(files=rec,head=mc.expect[1],source_zip=mc.expect[2],patch=mc.h(patch),forward=True,reverse=True,approved_for_intake=False)))
 additions={}
 for z in a,b:additions.update(jload(z/'resolved.json')['additions'])
 rs,log=resolve(label,team+[w],(),additions)
 assert log['additions']==additions
 for z in a,b:
  for n,delta in jload(z/'resolved.json')['actor_changes'].items():assert log['actor_changes'][n]==delta
 emit(label,log)
def make():
 import rifle_04 as m
 m.name='rifle-escort-05';m.p=D/m.name
 m.md={n:(wd,dict(Scout=24,Light=20,Heavy=16),'_trial05_'+n)for n,(wd,_,s)in md.items()}
 import inspect
 src=inspect.getsource(m.build).replace("['156','118']","['156','118','68']").replace("['12','9']","['12','9','3']").replace('Medium, Heavy, Shields','Heavy 68 to 16. Medium, Shields')
 exec(src,m.__dict__);m.build()
 prior.config=lambda label:m.md
 prior.projection=model_safe
 prior.verify(m.name)
 et.modules['wolverine-06']=({w:('TSAssaultCannon',dict(Flak=320))},'Infantry','_w06')
 et.materialize('wolverine-06');et.verification('wolverine-06')
 combine()
old=prior.projection
def model_safe(n,wd,delta):
 return old(n,wd,delta)if W[wd]['Warhead@Bullet_Light'].get('InvalidTargets')=='Air'else projected(wd,'Vehicle',delta)
if __name__=='__main__':make()
