from crate_fix import *
from scoped_resolution import overlays,flat,W
from decisionio import readcsv
def check():
 rs=overlays(folder)
 original=read(D/folder/'before'/target);new=read(D/folder/'after'/target)
 for n in names.values():
  old=n.upper().encode()
  assert original.count(old)==1
  original=original.replace(old,n.encode())
 assert original==new
 check=readcsv(D/folder/'grants.csv')
 old={(x['crate'],x['key']):x for x in check}
 assert len(old)==len(check)==124
 found={};other=[]
 for n in A:
  if not any('CrateAction'in y for y in traits(n)):continue
  o=flat(rs.resolve(n))
  for k,v in o.items():
   if 'CrateAction'not in k:continue
   if k.split('@')[0]in ('GiveBaseBuilderCrateAction','GiveUnitCrateAction'):
    ref=old[n,k]
    assert v['Units']==ref['after']and v['ValidFactions']==ref['factions']
    assert (v['SelectionShares'],v['NoBaseSelectionShares'])==('0','10000')
    assert all(ref[t]=='True'for t in ['locomotor_exists','into_base','into_exists','base_building','exact_after','start_match'])
    found[n,k]=v['Units']
   elif isinstance(v,dict):
    if 'Weapon'in v:assert v['Weapon']in W;other.append((n,k))
    if 'Proxy'in v:assert v['Proxy']in A;other.append((n,k))
 assert set(found)==set(old)and len(other)==4
 summary=dict(exact_original=len(old)-sum(x['exact_before']=='False'for x in check),corrected=len(found),hosts=sorted({n for n,k in found}),factions=len(set(found.values())),other_refs=other,missing_factions=sorted(set(json.loads(read(D/folder/'starts.json')))-{r['factions']for r in check}),delta='Two exact changes of case. All 124 active grants start, move and transform by resolved definitions. No runtime claim.')
 strict(D/folder/'verified.json',jsonb(summary));print(summary)
if __name__=='__main__':check()
