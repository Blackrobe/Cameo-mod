"""Scoped sibling evidence. No game or asset changes."""
from death_siblings import *
from common import A,eligible
from grouped import price,fits,field,labels
from miniyaml import load_manifest
import zipfile
def check():
 out=[]
 for x in ['ts_nod_engineer','ordos_facedancer']:
  assert x in eligible and fits(x)
  out.append(dict(actor=x,route='purchased',context=','.join(sorted(fits(x))),source=A[x]['__source'],sha256=h(read(mobile/A[x]['__source'].split(':')[0])),evidence=field(A[x],'Buildable','Prerequisites'),trigger='inspect die3 under native death type'))
 root=mobile/'mods/cameo/maps'
 rx=re.compile(r'^\s*[^:\s]+:\s*(chan|moebius)\s*(?:#.*)?$',re.I)
 count=0
 for f in sorted(root.rglob('*')):
  if f.is_dir():continue
  if f.suffix.lower()=='.oramap':
   with zipfile.ZipFile(f)as z:
    files=[(f.relative_to(root).as_posix()+'!'+n,z.read(n))for n in z.namelist()if Path(n).name.lower()=='map.yaml']
  elif f.name.lower()=='map.yaml':files=[(f.relative_to(root).as_posix(),read(f))]
  else:continue
  for rel,raw in files:
   count+=1;inactors=False
   for no,line in enumerate(raw.decode('utf-8-sig').splitlines(),1):
    if not line.startswith(('\t',' ','#'))and line.strip():inactors=line.startswith('Actors:')
    m=rx.match(line)
    if m and inactors:out.append(dict(actor=m[1].lower(),route='system_map_placement',context=rel,source=rel+':'+str(no),sha256=h(raw),evidence=line.strip(),trigger='inspect die7 on electrical death'))
 assert count==386 and {k['actor']for k in out}=={'moebius','chan','ts_nod_engineer','ordos_facedancer'}
 strict(d/'reachability.csv',encode(out))
 for name,chosen in [('mobile', [po,pn]),('map-civilians',[pc])]:
  make('death-siblings-'+name,{p:(read(d/'before'/p),read(d/'after'/p))for p in chosen},['death-siblings-01/reachability.csv','death-siblings-01/static.json'],name+' subset only. Use this or combined patch once.')
 print(len(out)-2,'placed in',len({y['context']for y in out[2:]}),'shipped maps,',count,'checked')
if __name__=='__main__':check()
