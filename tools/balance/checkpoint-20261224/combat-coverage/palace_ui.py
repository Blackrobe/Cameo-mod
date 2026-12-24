"""Unapplied successor to ornistrike-01 only. Keep all tactical properties intact."""
import subprocess,difflib,json,re
import mobile_changes as mc
from pathlib import Path
from ornistrike import bp,ap,label,host
from sys import path
path.insert(0,str(mc.mobile/'tools/audit'))
from miniyaml import load_manifest
def test():
 d=mc.ROOT/'ornistrike-hud-01';old=mc.ROOT/label
 receipt=json.loads((old/'receipt.json').read_bytes());m=load_manifest(mc.mobile)
 datafile=mc.base/'economy/runtime-palace-candidate-field02-20261224T0454Z'
 for x in [bp,ap]:
  assert mc.mobile/x in m.rules
  b=(old/'after'/x).read_bytes()
  assert mc.h(b)==receipt['files'][x]['after']
  assert mc.canon(b)==mc.canon((datafile/x).read_bytes())
 assert (mc.mobile/bp).read_bytes()==(old/'after'/bp).read_bytes()
 ref=(old/'after'/bp).read_bytes();oldtext=mc.canon(ref).decode()
 rpt={};symbols={}
 for q in m.sequences:
  key=None
  for i,v in enumerate(q.read_text(encoding='utf-8-sig').splitlines(),1):
   if v and not v.startswith(('\t',' ','#')):key=v.split(':')[0].lower()
   if key in ('ornithopter','atreides_ornithopter','fremen_faction')and v.strip().startswith('Filename: d2k_atreides_icons|'):
    symbols.setdefault(key,[]).append((q.relative_to(mc.mobile).as_posix(),i,v.strip().split('|')[-1]))
 assert set(symbols)=={'ornithopter','fremen_faction'}
 for k,image in [('ornithopter','atreides_ornithopter_build_icon.png'),('fremen_faction','fremenicon.shp')]:
  rel,num,asset=symbols[k][-1]
  file=mc.mobile/rel
  lines=file.read_text(encoding='utf-8-sig').splitlines()
  assert lines[num-2].strip()=='icon:'and asset==image
  art=mc.mobile/'mods/cameo/ContentPacks/D2k/Atreides/files/icons'/asset
  rpt[k]=dict(sequence=rel,icon_line=num-1,seq_hash=mc.h(file.read_bytes()),file=asset,asset_hash=mc.h(art.read_bytes()))
 before='\t\tName: Fremen Guerilla\n\t\tDescription: Deploys 3 Fremen warriors anywhere on map\n\t\tIcon: fremenicon\n'
 after='\t\tNames:\n\t\t\t1: Fremen Guerrillas\n\t\tDescriptions:\n\t\t\t1: Automatically produces three Fremen warriors at a Palace.\n\t\tIconImage: fremen_faction\n\t\tIcons:\n\t\t\t1: icon\n'
 ng='\t\tIconImage: ornithopter\n\t\tIcons:\n\t\t\t1: icon\n'
 g='\t\tIconImage: atreides_ornithopter\n'
 newtext=mc.part(oldtext,host,[(g,ng),(before,after)])
 assert newtext.replace(ng,g).replace(after,before)==oldtext
 fresh=mc.eol_like(ref,newtext)
 for section,bit in [('before',ref),('after',fresh)]:mc.save_copy(d,section,bp,bit)
 patch=b''.join(difflib.diff_bytes(difflib.unified_diff,mc.canon(ref).splitlines(True),mc.canon(fresh).splitlines(True),('a/'+bp).encode(),('b/'+bp).encode()))
 mc.write_new(d/'change.patch',patch)
 for phase,flags in (('before',[]),('after',['--reverse'])):
  subprocess.run(['git','--no-optional-locks','-C',str(d/phase),'apply','--check','--whitespace=error',*flags,str(d/'change.patch')],check=True,capture_output=True)
 out={'head':mc.expect[1],'source_zip':mc.expect[2],'files':{bp:dict(before=mc.h(ref),after=mc.h(fresh))},'parent':label,'parent_receipt':mc.h((old/'receipt.json').read_bytes()),'asset_check':rpt,'unchanged_companion':receipt['files'][ap]['after'],'patch':mc.h(patch),'forward':True,'reverse':True,'scope':'Static HUD only. Retain both charge and supply contracts, Fremen actor list and airstrike order. Display level 1 icons, plural field keys. The single-actor timing crash remains a separate WorldLoaded fixture issue. Prove typed level loading, palette and tooltip rendering independently.','approved_for_intake':False}
 mc.write_new(d/'receipt.json',(json.dumps(out,sort_keys=True,indent=1)+'\n').encode())
 print(out['patch'],mc.h(fresh))
if __name__=='__main__':test()
