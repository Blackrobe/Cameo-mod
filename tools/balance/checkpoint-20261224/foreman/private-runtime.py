"""Prepare a fresh field image. Immutable art may share storage with the existing private field lab; all rules, engine inputs, launchers, maps and mod descriptors are physically separate. No game start."""
import datetime as dt,hashlib,shutil,os,json,sys,re
from pathlib import Path
f=Path(__file__).resolve().parent;ev=f.parent
def dig(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def read(x):return json.loads(x.read_bytes())
def build(base,tag,manifest):
 assert re.fullmatch('field-build-[0-9]{2}',base)and re.fullmatch('field-build-[0-9]{2}',tag) and base!=tag
 target=f/tag;ref=f/base
 exp=read(target/'expected-yaml.json');parent=read(ref/'runtime-proof.json');doc=read(target/'manifest.json');old=read(ref/'expected-yaml.json')
 assert dig(target/'manifest.json')==manifest and len(exp)==len(old)==doc['files']==779 and old.keys()==exp.keys()
 source=ev/parent['runtime'];dest=f/('runtime-'+tag)
 assert source.resolve().is_relative_to(ev) and source.is_dir()and not dest.exists()and not (target/'runtime-proof.json').exists()
 delta={k:v for k,v in exp.items()if old[k]!=v}
 assert len(delta)>0 and all(dig(target/'after'/k)==v==doc['paths'][k]['after']for k,v in delta.items())
 assert all(dig(source/k)==v for k,v in old.items())
 assert len(parent['assemblies'])==15 and all(dig(source/k)==v for k,v in parent['assemblies'].items())
 assert '^EngineDir|mods/cameo: cameo' in (source/'mods/cameo-dev/mod.yaml').read_text()
 selected=set('.png .vxl .hva .aud .wav .shp .mix .pal .tem .des .sno .urb .lun .ubn .wav .fnt .ogg .avi .vqa .wsa .flac .ttf'.split())
 stamp=dt.datetime.now(dt.timezone.utc);dest.mkdir();shared=0;reserved=0;n=0;size=0
 for cur,dirs,files in os.walk(source,followlinks=False):
  cur=Path(cur);rel=cur.relative_to(source);folder=dest/rel
  for leaf in dirs:
   node=cur/leaf;assert not node.is_symlink()and not node.is_junction()
   (folder/leaf).mkdir()
  for leaf in files:
   name=(rel/leaf).as_posix();x=target/'after'/name if name in delta else cur/leaf;z=folder/leaf
   assert x.is_file()and not x.is_symlink()and not z.exists();u=x.stat().st_size
   if x.suffix.lower()in selected and name.startswith('mods/cameo/') and not name.startswith('mods/cameo/maps/')and name not in delta:
    os.link(x,z);shared+=1;reserved+=u
   else:shutil.copyfile(x,z)
   n+=1;size+=u
 assert all(dig(dest/k)==v for k,v in exp.items())
 items=sorted(t for t in (dest/'mods/cameo').rglob('*.yaml')if t.relative_to(dest/'mods/cameo').parts[0]!='maps')
 assert len(items)==len(exp)
 y=hashlib.sha256()
 for t in items:y.update(t.relative_to(dest/'mods/cameo').as_posix().encode()+b'\0'+t.read_bytes())
 assert y.hexdigest()==doc['candidate_yaml']
 bins=sorted(dest.glob('OpenRA*.dll'))
 assert {z.name:dig(z)for z in bins}==parent['assemblies']
 dh=hashlib.sha256(b''.join(z.name.encode()+b'\0'+z.read_bytes()for z in bins)).hexdigest()
 assert dh==doc['dll']==parent['dll']
 assert all(dig(dest/k)==dig(source/k)for k in ['OpenRA.exe','mods/cameo-dev/mod.yaml','mods/cameo/mod.yaml'])
 assert all(dig(source/k)==v for k,v in old.items())
 info=dict(time=dt.datetime.now(dt.timezone.utc).isoformat(),runtime=str(dest.relative_to(ev)),files=len(exp),manifest=manifest,private_changed_paths=len(doc['paths']),dll=dh,assemblies=parent['assemblies'],parent=dig(ref/'runtime-proof.json'),staged=stamp.isoformat(),delta=delta,inputs=n,footprint=size,shared_static_files=shared,shared_bytes=reserved,allow='Input only. Never edit/remove any hard-linked artwork or assets. No trial completed by staging.')
 with (target/'runtime-proof.json').open('x')as fd:json.dump(info,fd,indent=2)
 print(dig(target/'runtime-proof.json'),str(dest),n,shared,(size-reserved)//1048576,'private MiB')
if __name__=='__main__':build(*sys.argv[1:])