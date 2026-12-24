from common import *
M=Path(r"C:/BUILDUSER/repo/Cameo-mod-worktrees/balance-20261224-mobile")
sys.path.insert(0,str(M/'tools/audit'))
from miniyaml import load_manifest
man=load_manifest(M)

import hashlib
def get_ftl():
 out={};src={}
 for f in man.fluent:
  cur=key=''
  for ln,s in enumerate(f.read_text(encoding='utf-8-sig').splitlines(),1):
   if not s.strip()or s.lstrip().startswith('#'):key='';continue
   x=re.match(r"^([a-zA-Z0-9_.-]+)\s*=\s*(.*)$",s)
   y=re.match(r"^\s+\.([a-zA-Z0-9_-]+)\s*=\s*(.*)$",s)
   if x:key=cur=x[1];v=x[2]
   elif y and cur:key=cur+'.'+y[1];v=y[2]
   elif s[0].isspace()and key:
    out[key]+='\n'+s.strip();continue
   else:key=cur='';continue
   out[key]=v.strip();src[key]=f.relative_to(M).as_posix()+':'+str(ln)
 return out,src
tx,src=get_ftl()
def get(n,k,p):
 raw=field(A[n],k,p)
 if isinstance(raw,dict):raw=raw.get('$','')
 return tx.get(raw,raw).replace(r'\n','\n'),src.get(raw,A[n]['__source'])
result={}
for n in eligible:
 desc,ds=get(n,'Buildable','Description')
 name,ns=get(n,'Tooltip','Name')
 result[n]={'name':name,'name_ref':ns,'description':desc,'description_ref':ds}
files={str(p.relative_to(M).as_posix()):hashlib.sha256(p.read_bytes()).hexdigest()for p in man.fluent}
(D/'tooltips.json').write_text(json.dumps({'hashes':files,'labels':result},indent=1,ensure_ascii=False),encoding='utf-8')
print(len(tx),'localized entries',len(files),'live files',sum(1 for x in bodies if re.search('strong|weak',result[x]['description'],re.I)),'role hints')
for a in ('td_nod_minigunner','td_gdi_humvee','ixian_ixprojector','tkm_t30','japan_exorcistoitank','futuretech_futuretank','ra1_soviets_volkov'):
 print(a,result[a]['name'],result[a]['description'][:132].replace('\n',' '))
