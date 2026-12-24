"""Case-sensitive grant keys, including derived crate actors. Preserve faction, weighting and starts."""
from mobile_changes import *
from corrino_trial import prior_names
from common import A,field,traits,spl,D
from full_reach import all_traits
from decisionio import strict,encode_all,jsonb
folder='op2-crate-01'
target='mods/cameo/rules/misc.yaml'
names={'eden':'eden_convec_structure_factory','plymouth':'plymouth_convec_structure_factory'}
def submit():
 prior=prior_hashes(*prior_names,'corrino-01')
 source=text(target);updates=[]
 for fac,n in names.items():
  assert n in A and 'Mobile' in traits(n) and 'BaseBuilding'in traits(n)
  old=f'\t\tUnits: {n.upper()}\n\t\tValidFactions: {fac}\n'
  assert source.count(old)==1
  updates.append((old,old.replace(n.upper(),n)))
 save_delta(folder,{target:part(source,'CRATE',updates)},prior)
def audit():
 rows=[];other=[];starts={};locos=set()
 for actor,o in all_traits():
  for k,v in o.items():
   ty=k.split('@')[0]
   if ty=='Locomotor'and actor=='world':locos.add(v.get('Name'))
   if ty=='StartingUnits'and actor=='world':
    for f in spl(v.get('Factions','')):starts.setdefault(f,set()).add(v.get('BaseActor','').lower())
   if 'CrateAction'not in ty:continue
   if ty not in ('GiveBaseBuilderCrateAction','GiveUnitCrateAction'):
    if any(q in v for q in ('Actor','Actors','Unit','Units','Proxy','ProxyActor','Weapon')):other.append((actor,k,v))
    continue
   for unit in spl(v['Units']):
    lower=unit.lower();assert lower in A,(actor,k,unit)
    x=A[lower];dest=field(x,'Transforms','IntoActor').lower()
    fs=spl(v.get('ValidFactions',''))
    assert (unit in A)or(lower in names.values()and fs==[lower.split('_')[0]])
    rows.append(dict(crate=actor,key=k,old=unit,exact_before=unit in A,after=lower,exact_after=lower in A,factions=','.join(fs),selection=v.get('SelectionShares'),no_base=v.get('NoBaseSelectionShares'),base_building='BaseBuilding'in traits(lower),mobile=field(x,'Mobile','Locomotor'),into=dest,into_exists=dest in A,into_base=bool(dest in A and 'BaseBuilding'in traits(dest)),source=A[lower].get('__source')))
 for r in rows:
  r['start_match']=all(r['after']in starts.get(f,set())for f in spl(r['factions']))
  r['locomotor_exists']=r['mobile']in locos
 print('grants',len(rows),'hosts',sorted({r['crate']for r in rows}),'distinct',len({r['after']for r in rows}),'broken',sum(not r['exact_before']for r in rows),'other',len(other),'starts',len(starts),'locomotors',len(locos))
 print('unusual',[(r['factions'],r['after'],r['into'],r['base_building'],r['start_match'],r['locomotor_exists'])for r in rows if r['crate']=='crate' and not all(r[k]for k in ['into_exists','base_building','start_match','locomotor_exists'])][:9])
 print('extra',[(a,k)for a,k,v in other][:10])
 for f,n in names.items():
  print(f,starts.get(f),[r for r in rows if r['after']==n][:1])
 strict(D/folder/'grants.csv',encode_all(rows))
 strict(D/folder/'extras.json',jsonb(other))
 strict(D/folder/'starts.json',jsonb({k:sorted(v)for k,v in starts.items()}))
if __name__=='__main__':
 if 'write'in sys.argv:submit()
 if 'audit'in sys.argv:audit()
