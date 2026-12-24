import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}
q1200=F/'routes1223'
rev={x['id']:x for x in read(q1200/'review-signals.csv')}
obs=read(q1200/'appearances.csv')
def im(k):return json.loads((F/'rules-reader'/(k+'.json')).read_bytes())
db=im('integration-03')
d={k.lower():x for k,x in db['rules'].items()};we={k.lower():x for k,x in db['weapons'].items()}
def vals(n,pat,ws=False):
 s=(we if ws else d)[n.lower()]
 return '\n'.join(p for p in re.split(r'(?m)(?=^[^\t\n ])',s) if re.match(pat,p))

from collections import Counter
out=[]
for x in read('powers.csv'):
 n=x['host_id'];t=x['trait'];z=vals(n,re.escape(t)+':')
 assert z,(n,t)
 def levels(key):
  m=re.search(r'(?m)^\t'+key+r':[^\n]*\n((?:\t\t[^\n]*\n?)*)',z)
  return dict(re.findall(r'(?m)^\t\t(\d+):[ \t]*(.*)$',m.group(1)))if m else{}
 need=['Icons','Names','Descriptions']
 if re.search(r'(?m)^\tGenericVisibility: (?!None)',z):need.append('GenericNames')
 gates=levels('Prerequisites')
 for level in gates or ['']:
  missing=[k for k in need if not levels(k).get(level or '1','').strip()]
  status='missing_numbered_gate'if not level else 'missing_hud'if missing else'numbered'
  out.append(dict(id=x['power_id'],level=level or '1-provisional',status=status,missing='|'.join(missing),gate=gates.get(level,''),icon=levels('Icons').get(level,''),sides=sum(bool(v['placed_in_faction']=='1' or v['ordered']=='1')for v in obs if v['id']==n and v['own']=='1'),source=x['source']))
assert len({v['id']for v in out})==95
s=D/'power-evidence/hud-integration03-levels.csv'
import io
tmp=io.StringIO();w=csv.DictWriter(tmp,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
data=tmp.getvalue().encode('utf8')
if s.exists():assert s.read_bytes()==data
else:s.write_bytes(data)
print(Counter(v['status']for v in out),hashlib.sha256(data).hexdigest())
for v in out:
 if v['status']!='numbered':print(v['id'],v['level']or'-',v['missing'],v['sides'])
