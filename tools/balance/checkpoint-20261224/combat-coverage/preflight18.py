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

from decisionio import strict,jsonb,encode
from pathlib import Path
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
stock=im('stock')
z={k.lower():s for k,s in stock['rules'].items()};ws={k.lower():s for k,s in stock['weapons'].items()}
risk={'harkonnen_sardaukar_baron_elite','moebius','ordos_facedancer','ts_nod_engineer','corrino_sardaukar_berserker','corrino_sardaukar_sword','cabal_dissolver','cabal_rocketcyborg','ixian_rockettrooper','ixian_twinrockettrooper'}
q=[]
for j in range(12,19):
 folder=D/f'wave3-{j:02}';pairs=read(folder/'pairs.csv')
 ids={x[k]for x in pairs for k in ['actor_id','opponent']}
 checks=[]
 for n in sorted(ids):
  actor=z[n];images=set(re.findall(r'(?m)^\t(?:Image|ImageOverride): (\S+)',actor));weps=set(i.lower()for i in re.findall(r'(?m)^\tWeapon: (\S+)',actor) if i.lower()in ws)
  diff=sorted(i for i in weps if we[i]!=ws[i])
  changed=actor!=d[n]
  detail=sorted(({n}|images)&risk)
  checks.append(dict(actor=n,images='|'.join(sorted(images)),weapons='|'.join(sorted(weps)),changed_weapons='|'.join(diff),actor_delta=changed,repair='|'.join(detail)))
  if diff or detail or changed and n!='army_bazooka':print(j,n,detail,diff,changed)
  if j>=14:assert not detail and not diff and (not changed or n=='army_bazooka')
 need={12:'harkonnen-death-01',13:'corrino-01-local'}.get(j,'stock')
 p=folder/'required-inputs.json'
 strict(p,jsonb(dict(required=need,stock='d9bca9e2fa09800d',inputs=checks,limits='Direct weapons, actor and image dependency checks. See safety.csv for alternate/death paths. Never assume weapon equivalence across upgrades. Bazooka earlier text only. No automatic launch.',pairs=sha(folder/'pairs.csv'))))
 q.append(dict(batch=j,number=len(pairs),subjects=len(set(x['actor_id']for x in pairs)),required=need,pair_file=str(folder/'pairs.csv'),pair_hash=sha(folder/'pairs.csv'),checks=sha(p)))
strict(D/'driver-buffer-12-18.csv',encode(q))
