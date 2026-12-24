"""Acquire source evidence for unqueued support power hosts. Uses the system map folder only."""
from grouped import *
from scoped import mobile
from verify_army import Active
from miniyaml import load_manifest
from extract import flat
import zipfile
context=D/'power-evidence'
terms=['casinocrate','powerproxy.parabombs','powerproxy.sonarpulse','powerproxy.paratroopers','powerproxy.emp','ra2caairp','ra2caairpv','cratespawner','crateactors','crateactorshares','crates_enabled','ra2caairp.husk','ra2caairpv.husk']
rx=re.compile(r'(?<![\w.])('+'|'.join(re.escape(n)for n in terms)+r')(?![\w.])',re.I)
def find(path,data,scope,seen):
 for i,line in enumerate(data.decode('utf-8-sig',errors='replace').splitlines(),1):
  text=line.split('#')[0].split('--')[0].strip()
  for k in rx.findall(text):
   seen.append(dict(scope=scope,source=path,line=i,name=k.lower(),content=text[:160]))
def survey():
 m=load_manifest(mobile)
 seen=[];root=mobile/'mods/cameo'
 for f in m.rules+m.weapons:
  find(f.relative_to(root).as_posix(),f.read_bytes(),'active',seen)
 base=root/'maps'
 yml=0;archives=0;unreadable=[];readers=[]
 for p in sorted(base.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(root).as_posix();ext=p.suffix.lower()
  if ext=='.oramap':
   archives+=1
   if not zipfile.is_zipfile(p):unreadable.append(rel);continue
   with zipfile.ZipFile(p)as z:
    for ent in z.infolist():
     if Path(ent.filename).suffix.lower()in ('.yaml','.lua','.ftl','.yml'):
      assert ent.file_size<12000000
      yml+=Path(ent.filename).name.lower()=='map.yaml'
      find(rel+'!'+ent.filename,z.read(ent),'bundled',seen)
  elif ext in ('.yaml','.lua','.ftl','.yml'):
   yml+=p.name.lower()=='map.yaml'
   find(rel,p.read_bytes(),'bundled',seen)
 for code in [mobile/'OpenRA.Mods.Cameo',Path.home()/'repo/Cameo-mod/engine/OpenRA.Mods.Common',Path.home()/'repo/Cameo-mod/engine/OpenRA.Mods.AS']:
  for p in code.rglob('*.cs'):
   if {'obj','bin'}.intersection(p.parts):continue
   b=p.read_bytes()
   if b'powerproxy.'in b.lower()or b'casinocrate'in b.lower() or b'ra2caairp'in b.lower():find(code.name+'/'+p.relative_to(code).as_posix(),b,'code',seen)
 print('maps',archives,yml,len(unreadable),collections.Counter((row['scope'],row['name'])for row in seen))
 save(context/'references.csv',encode(seen))
 save(context/'scan.json',jsonb(dict(active_rule_files=len(m.rules),active_weapon_files=len(m.weapons),packaged_archives=archives,map_descriptors=yml,unreadable=unreadable,paths='mods/cameo/maps system content only. No personal or downloaded maps. YAML and Lua literal references. Dynamic concatenations not excluded.')))
def cases():
 rs=Active(mobile)
 found={}
 for n in terms[:7]+['world','crate','wwcrate','ts_crate','ra2_crate']:
  x=rs.resolve(n);f={}
  for k in x.children:
   if n=='world'and not any(t in k.key.lower()for t in ('crate','power')):continue
   if n.endswith('crate')and 'Crate'not in k.key:continue
   if n.startswith('ra2caairp')and not re.search(r'Power|Captur|Provides|Prerequisite|Transform|Owner|Tooltip|Health|Buildable',k.key):continue
   f[k.key]=dict(value=flat(k),source=Path(k.file).resolve().relative_to(mobile).as_posix()+':'+str(k.line))
  found[n]=f
 save(context/'host-resolved.json',jsonb(found))
 print(found['world'].get('CrateSpawner'))
if __name__=='__main__':
 context.mkdir(exist_ok=True)
 survey();cases()
