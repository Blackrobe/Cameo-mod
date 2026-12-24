"""Resolve the Harkonnen death mismatch on the isolated mobile copy and audit D2K siblings."""
from mobile_changes import *
from grouped import strict,jsonb,encode,lp,D
from common import A,eligible,spl
from extract import flat
sys.path.insert(0,str(mobile/'tools/audit'))
from miniyaml import Ruleset
basepath='mods/cameo/ContentPacks/D2k/'
p=basepath+'Harkonnen/yaml/infantry.yaml'
name='harkonnen_sardaukar';img='harkonnen_sardaukar_baron_elite'
dest=ROOT/'harkonnen-death-01'
logs=base/'economy/full-paired/economy_14_atreides_vs_harkonnen/games/dev/match-0001-repeat-00-attempt-01/Logs'
error=logs/'exception-2026-12-24T013302Z.log'
def repair():
 assert 'Image '+chr(96)+img+chr(96)+' does not have a sequence named '+chr(96)+'die1' in error.read_text(encoding='utf-8-sig')
 prior=prior_hashes('army-01','army-02','cabal-01','cabal-refinement')
 t=part(text(p),name,[('\tRenderSprites:\n\t\tImage: '+img,'\t# The Baron sheet has one directional death and a separate crushed sequence.\n\tWithDeathAnimation:\n\t\tUseDeathTypeSuffix: false\n\t-WithDeathAnimation@effect:\n\tRenderSprites:\n\t\tImage: '+img)])
 save_delta('harkonnen-death-01',{p:t},prior)
def inspect():
 class Scoped(Ruleset):
  def _merge_files(self,paths):
   if paths is self.manifest.weapons:return {}
   return Ruleset._merge_files(paths)
 rs=Scoped(mobile);allrows=[];target={};idx={}
 for n in sorted(A):
  if 'WithDeathAnimation'not in A[n]['__traits'].split('|'):continue
  x=rs.resolve(n);traits=flat(x)
  images={x.get('RenderSprites','Image')or n}
  fi=traits.get('RenderSprites',{})
  if isinstance(fi,dict)and isinstance(fi.get('ImageByFaction'),dict):images.update(v for k,v in fi['ImageByFaction'].items()if k!='$')
  for i in images:
   seq=rs._resolve_generic(i,rs.sequence_image,(),cache_prefix='seq:')
   keys=set(c.key for c in seq.children)if seq else set()
   for k,v in traits.items():
    if k.split('@')[0]!='WithDeathAnimation':continue
    if not isinstance(v,dict):v={'$':v}
    suff=str(v.get('UseDeathTypeSuffix','true')).lower()=='true';prefix=v.get('DeathSequence','die')
    expected={v[k] for k in ('CrushedSequence','FallbackSequence')if v.get(k)}
    if suff:
     args=v.get('DeathTypes',{})
     if isinstance(args,dict):expected.update(prefix+t for h,val in args.items() if h!='$' for t in spl(val))
    else:expected.add(prefix)
    missing=sorted(expected-keys)
    d=dict(actor_id=n,image=i,trait=k,sequence_names='|'.join(sorted(expected)),missing='|'.join(missing),active=n in eligible,source=A[n]['__source'],d2k=basepath in A[n]['__source'])
    allrows.append(d)
   if n==name:
    assert i==img and all(s in keys for s in ('die','die-crushed','stand','run','shoot','prone-run','prone-stand','garrison-muzzle'))
    assert 'WithDeathAnimation@effect'not in traits and traits['WithDeathAnimation']['UseDeathTypeSuffix'].lower()=='false'
    assert traits['WithDeathAnimation']['CrushedSequence']=='die-crushed'
    assert not any('die'+str(i)in keys for i in range(1,8))
    target={k:v for k,v in traits.items() if k.startswith(('WithDeathAnimation','RenderSprites','WithInfantryBody'))}
    target['sequences']=flat(seq)
   if i==img:idx[n]=True
 assert idx=={name:True}
 d2k=[x for x in allrows if x['d2k']]
 assert all(not x['missing']for x in d2k if x['actor_id']==name)
 strict(dest/'death-references.csv',encode(allrows));strict(dest/'d2k-deaths.csv',encode(d2k))
 queue=next(logs.glob('cameo-ai-unit-queue-*.jsonl'))
 q=[json.loads(s) for s in queue.read_text(encoding='utf-8-sig').splitlines()if name in s]
 report=dict(manifest='mods/cameo/mod.yaml',actor=name,source=p,other_users=sorted(set(idx)-{name}),resolved=target,d2k_entries=len(d2k),d2k_actors=len(set(x['actor_id']for x in d2k)),d2k_misses=[x for x in d2k if x['missing']],all_actors=len(set(x['actor_id']for x in allrows)),all_missing_entries=sum(bool(x['missing'])for x in allrows),log_path=str(error),log_sha256=h(read(error)),queue_sha256=h(read(queue)),queue_ready=[x['tick']for x in q if x.get('kind')=='ready'],static_only=True)
 strict(dest/'resolved.json',jsonb(report))
 print(report['d2k_actors'],report['d2k_misses'][:3],report['all_actors'],report['all_missing_entries'],report['queue_ready'][:6])
if __name__=='__main__':
 if len(sys.argv)==1:repair()
 inspect()
