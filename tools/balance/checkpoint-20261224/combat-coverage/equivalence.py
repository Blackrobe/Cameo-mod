"""Conservative base trait equivalence. Never grant an untested actor a native result or a price."""
from full_reach import *
from collections import defaultdict,Counter
def inspect():
 cosmetic={'Tooltip','BotRoles','Voiced','ProductionCostTooltip','ProductionTimeMultiplierTooltip','MapEditorData','RenderSprites','RenderVoxels','WithNameTagDecoration','Icon','ActorStatValues'}
 groups=defaultdict(list);small={};records={};links=[]
 for n,o in all_traits():
  if n not in fighters:continue
  small[n]=o
  # Keep facing, hit shape, attack animation, sequences, rank and condition-specific logic.
  d={k:v for k,v in o.items()if k.split('@')[0]not in cosmetic|{'Buildable','Valued'}}
  m=o.get('Buildable',{})
  refs={v['Weapon']:W[v['Weapon']]for k,v in o.items()if k.startswith('Armament')and isinstance(v,dict) and v.get('Weapon')in W}
  assert refs or not arms(n)
  cmp=dict(traits=d,weapons=refs,build_limit=m.get('BuildLimit','0')if isinstance(m,dict)else '0')
  sha=rawsha(jsonb(cmp));groups[sha].append(n);records[n]=sha
 for sha,v in groups.items():
  if len(v)<2:continue
  for n in sorted(v):
   links.append(dict(actor_id=n,canonical=sorted(v)[0],count=len(v),fingerprint=sha,price=price(n),build_limit=limit(n),queue=field(A[n],'Buildable','Queue'),gate=field(A[n],'Buildable','Prerequisites'),source=A[n]['__source'],requires='Per-ID native owner proof and pilot test. Price, access, visuals, BotRoles and mixed context remain separate.'))
 print('cohorts',sum(len(v)>1 for v in groups.values()),'actors',len(links),'repeated',sum(len(v)-1 for v in groups.values()))
 print([v for v in groups.values()if len(v)>1][:8])
 if links:strict(D/'native/equivalent-traits.csv',encode_all(sorted(links,key=lambda x:x['actor_id'])))
 pairs=[('atreides_rockettrooper','harkonnen_rockettrooper'),('atreides_rockettrooper','corrino_trooper'),('ixian_rockettrooper','ordos_rockettrooper'),('atreides_lightinfantry','harkonnen_lightinfantry'),('atreides_lightinfantry','corrino_lightinfantry'),('atreides_sandbike','atreides_trike'),('td_gdi_minigunner','td_nod_minigunner')]
 for a,b in pairs:
  d=sorted(k for k in set(small[a])|set(small[b])if small[a].get(k)!=small[b].get(k))
  print(a,b,records[a]==records[b],[k for k in d if k.split('@')[0]not in cosmetic|{'Buildable','Valued'}][:5])
 strict(D/'native/comparison-differences.json',jsonb([dict(a=a,b=b,same=records[a]==records[b],differences={k:[small[a].get(k),small[b].get(k)]for k in sorted(set(small[a])|set(small[b]))if small[a].get(k)!=small[b].get(k)})for a,b in pairs]))
if __name__=='__main__':inspect()
