"""Restore the shipped Lunar Rocket description. Keep translations, combat and all other purchases byte-identical."""
from dune_sizing import *
from verify_army import Active
label='lunar-tooltip-01'
actor='schwarzermond_lunarrocket'
path=r[actor]['source'].rsplit(':',1)[0]
old='template_scout_infantry.description'
new='actor_schwarzermond_lunarrocket.description'
def active_text():
 sys.path.insert(0,str(mc.mobile/'tools/audit'))
 from miniyaml import load_manifest
 manifest=load_manifest(mc.mobile)
 assert mc.mobile/path in manifest.rules
 hits=[]
 for f in manifest.fluent:
  lines=f.read_text(encoding='utf-8-sig').splitlines()
  for i,line in enumerate(lines):
   if line.startswith('actor_schwarzermond_lunarrocket ='):
    assert [s.strip()for s in lines[i+1:i+3]]==['.description = Rocket infantry. Effective against vehicles and aircraft.','Benefits from Vril Infusion.']
    hits.append(dict(file=f.relative_to(mc.mobile).as_posix(),line=i+1,sha256=lp.hashfile(f),value=' '.join([lines[i+1].split('=',1)[1].strip(),lines[i+2].strip()])))
 assert len(hits)==1 and hits[0]['line']==75
 return hits[0]
def apply():
 before=mc.prior_hashes(*previous,'dune-01');last=jload(D/'dune-01/preservation.json')['after']
 assert last=={k:mc.h(mc.read(mc.mobile/k))for k in mc.before_check()}
 src=active_text()
 assert A[actor]['Buildable']['Description']==old
 assert A[actor]['FirepowerMultiplier@schwarzermond_upgrade_vrilinfusion']['Modifier']=='125'
 assert A[actor]['GrantConditionOnPrerequisite@schwarzermond_upgrade_vrilinfusion']['Prerequisites']=='schwarzermond_upgrade_vrilinfusion'
 s=mc.text(path);v=mc.part(s,actor,[('\t\tDescription: '+old+'\n','\t\tDescription: '+new+'\n')])
 assert mc.part(v,actor,[('\t\tDescription: '+new+'\n','\t\tDescription: '+old+'\n')])==s
 mc.save_delta(label,{path:v},before)
 assert mc.prior_hashes(*previous,'dune-01',label)
 now={k:mc.h(mc.read(mc.mobile/k))for k in mc.before_check()}
 assert set(now)==set(last)|{path} and {k for k in now if now[k]!=last.get(k)}=={path}
 assert src==active_text()
 strict(D/label/'intent.json',jsonb(dict(actor=actor,from_key=old,to_key=new,active=src,parent=lp.hashfile(D/'dune-01/preservation.json'),unchanged_paths=len(last)-int(path in last),current_hashes=now,orders=lp.hashfile(G/'wave3-01-orders/controls.json'),armaments=[v['Weapon']for k,v in A[actor].items()if k.startswith('Armament')],scope='Description only. Preserve Vril, rank and garrison. The dedicated active entry matches W3 anti-vehicle and anti-air behavior. No gameplay edits.')))
def verify():
 from scoped_resolution import resolve,emit
 rs,data=resolve(label,[actor]);assert data['actor_changes'][actor]=={'/Buildable/Description':[old,new]}
 assert active_text()==jload(D/label/'intent.json')['active']
 emit(label,data)
if __name__=='__main__':
 import sys
 for stage in sys.argv[1:]:{'apply':apply,'resolve':verify}[stage]()
