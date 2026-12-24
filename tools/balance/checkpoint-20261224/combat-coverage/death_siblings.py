"""Independent optional sequence guards for referenced frames. No edits to any checkout."""
from split_patch import make
from mobile_changes import *
from d2k_death import Ruleset,flat,img,basepath
from grouped import jsonb,strict,readcsv,encode
import struct
patch='death-siblings-01'
d=ROOT/patch
po=basepath+'Ordos/yaml/sequences.yaml'
pn='mods/cameo/sequences/tiberiansun.yaml'
pc='mods/cameo/sequences/civilian.yaml'
repl={
 po:('ordos_facedancer','\tdie2:\n\t\tScale: 1\n\t\tStart: 181\n','\tdie3:\n\t\tScale: 1\n\t\tStart: 181\n\t\tLength: 15\n'),
 pn:('altengi','\t\tFilename: ts_nod_engineer_altengi.shp\n','\tdie3:\n\t\tStart: 149\n\t\tLength: 15\n\t\tShadowStart: 441\n'),
 pc:('moebius','\tdie6:\n\t\tStart: 214\n\t\tLength: 3\n','\tdie7:\n\t\tFilename: electro.shp\n\t\tLength: *\n')}
def emit():
 delta={}
 for p,(actor,old,new)in repl.items():
  source=read(pathsafe(p));assert canon(source)==canon(baseline(p))
  modified=part(text(p),actor,[(old,old+new)])
  delta[p]=(source,eol_like(source,modified))
 make(patch,delta,['harkonnen-death-01/death-references.csv'],'Supplemental only. Add the three missing death keys for four active definitions. No edit to a worktree.')
def frames(rel):
 data=read(mobile/basepath/rel);assert data[:8]==b'\x89PNG\r\n\x1a\n'
 txt={};i=8
 while i+8<len(data):
  n,k=struct.unpack('>I4s',data[i:i+8])
  if k==b'tEXt':
   a,b=data[i+8:i+8+n].split(b'\0',1)
   if a in [b'FrameAmount',b'FrameSize']:txt[a.decode()]=b.decode()
  i+=12+n
 return dict(file=rel,sha256=h(data),**txt)
def inspect():
 class Seq(Ruleset):
  def _merge_files(self,paths):
   if paths is not self.manifest.sequences:return {}
   return Ruleset._merge_files([d/'after'/p.relative_to(mobile) if p.relative_to(mobile).as_posix()in repl else p for p in paths])
 rs=Seq(mobile)
 def seq(n):return flat(rs._resolve_generic(n,rs.sequence_image,(),cache_prefix='seq:'))
 a=seq('ordos_facedancer');b=seq('altengi');c=seq('moebius')
 assert a['die2']==a['die3']and b['die2']==b['die3']==seq('tsengineer')['die3']
 assert c['die7']==seq('chan')['die7']==seq('c1')['die7']
 rows=readcsv(ROOT/'harkonnen-death-01/death-references.csv')
 fixed=[x['actor_id']for x in rows if x['missing']]
 assert set(fixed)=={'ordos_facedancer','ts_nod_engineer','chan','moebius'}
 for x in rows:
  if not x['sequence_names']:continue
  missing=set(x['sequence_names'].split('|'))-set(seq(x['image']))
  assert not missing,(x,missing)
 details={n:{k:v for k,v in seq(n).items()if k in ('die3','die7','die2','die-crushed','die','Defaults')}for n in ('ordos_facedancer','altengi','moebius','chan',img)}
 sheets=[frames('Harkonnen/files/sprites/harkonnen_sardaukar_baron_elite.png'),frames('Ordos/files/sprites/tleilax_facedancer.png')]
 assert int(sheets[0]['FrameAmount'])==176+4*16 and int(sheets[1]['FrameAmount'])>=181+15
 n=len({x['actor_id']for x in rows})
 result=dict(scanned_actors=n,trait_entries=len(rows),repaired=sorted(fixed),unresolved=0,images=details,frame_checks=sheets,method='Python manifest and sequence resolution on optional files alongside the isolated Harkonnen fix. Existing SHP frames reused. Native replay and art review separate.')
 strict(d/'static.json',jsonb(result))
 print('after virtual overlay',n,len(rows),'keys missing',0)
if __name__=='__main__':emit();inspect()
