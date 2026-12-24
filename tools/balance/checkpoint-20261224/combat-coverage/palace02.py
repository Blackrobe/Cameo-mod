"""HUD successor and complete repair, immutable independent of all worktrees."""
from palace_ui import *
def prepare():
 o=mc.ROOT/label;parent=mc.ROOT/'ornistrike-hud-01';m=load_manifest(mc.mobile)
 root=mc.mobile/'mods/cameo/ContentPacks/D2k/Atreides'
 ftl=root/'translations/en.ftl'
 assert ftl in m.fluent
 lines=ftl.read_text(encoding='utf-8-sig')
 assert re.search(r'(?m)^actor_atreides_fremen =\n\s*\.name = Desert Phantom$',lines)
 assert 'actor_atreides_ornithopter ='in lines
 assert not any(re.search(r'(?i)ornithopter airstrike|fremen guerrilla|fremen guerilla',p.read_text(encoding='utf-8-sig'))for p in m.fluent)
 ref=mc.read(parent/'after'/bp);u=mc.canon(ref).decode()
 changes=[('\t\t\t1: Fremen Guerrillas\n','\t\t\t1: actor_atreides_fremen.name\n'),('\t\t\t1: Automatically produces three Fremen warriors at a Palace.\n','\t\t\t1: Automatically produces three Desert Phantoms at open Palace exits.\n')]
 y=mc.part(u,host,changes)
 assert y.count('OrderName: callatrfremen')==1 and '\t\tActors: atreides_fremen, atreides_fremen, atreides_fremen\n'in y
 assert '\t\tUnitTypes:\n\t\t\t1: atreides_ornithopter_bomber'in y and '\t\tBeaconPosters:\n\t\t\t1: airstrike'in y
 assert y.count('\t\tIconImage: fremen_faction\n\t\tIcons:\n\t\t\t1: icon\n\t\tIconPalette: d2kunit')==1
 assert y.count('\t\tIconImage: ornithopter\n\t\tIcons:\n\t\t\t1: icon\n\t\tIconPalette: d2kunit')==1
 p1=json.loads((o/'receipt.json').read_bytes())
 for tag,keys,phase in [('ornistrike-hud-02',[bp],'after'),('ornistrike-02',[ap,bp],'before')]:
  d=mc.ROOT/tag;parts={};patch=b''
  for k in keys:
   initial=mc.read(o/phase/k);assert mc.h(initial)==p1['files'][k][phase]
   final=mc.eol_like(ref,y)if k==bp else mc.read(o/'after'/ap)
   if phase=='before':assert mc.canon(initial)==mc.canon(mc.baseline(k))
   assert initial!=final
   for what,data in [('before',initial),('after',final)]:mc.save_copy(d,what,k,data)
   parts[k]=dict(before=mc.h(initial),after=mc.h(final))
   patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,mc.canon(initial).splitlines(True),mc.canon(final).splitlines(True),('a/'+k).encode(),('b/'+k).encode()))
  mc.write_new(d/'change.patch',patch)
  for which,flags in (('before',[]),('after',['--reverse'])):
   subprocess.run(['git','--no-optional-locks','-C',str(d/which),'apply','--check','--whitespace=error',*flags,str(d/'change.patch')],check=True,capture_output=True)
  result={'files':parts,'head':mc.expect[1],'source_zip':mc.expect[2],'patch':mc.h(patch),'forward':True,'reverse':True,'approved_for_intake':False,'parent':label if phase=='after'else'original 59','asset_check':json.loads((parent/'receipt.json').read_bytes())['asset_check'],'ftl':{'path':ftl.relative_to(mc.mobile).as_posix(),'sha256':mc.h(ftl.read_bytes()),'existing':'actor_atreides_fremen.name','value':'Desert Phantom'},'palace_01':mc.h((o/'receipt.json').read_bytes()),'scope':'Version 02. No timer, auto-production, palette or artwork changes. Existing player-facing name. Two level-1 icon sequences. Direct actor creation in WorldLoaded still needs the separate lifecycle correction in fixtures. No build, boot or gameplay claim.'}
  mc.write_new(d/'receipt.json',(json.dumps(result,sort_keys=True,indent=1)+'\n').encode())
  print(tag,result['patch'],parts[bp]['after'])
 return y
if __name__=='__main__':prepare()
