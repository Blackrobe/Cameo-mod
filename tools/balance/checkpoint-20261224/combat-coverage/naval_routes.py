from wave3 import *
ns=sorted(n for n,x in r.items()if x['test_route']=='naval')
routes={}
for job,nums in {'carrier':[1,5,11,27,35,39],'cargo':[3,10],'shore objective':[7,9,13,17,18,20,23,34,37,40,42],'anti-ship sabotage':[14],'isolated persistent terrain':[15],'air and AA upgrade':[25],'anti-sub aircraft':[28],'squid removal':[29],'interceptable projectile':[30],'entanglement':[31],'dual torpedo and missile':[51]}.items():
 for i in nums:routes[ns[i]]=job
rows=[]
for n,x in r.items():
 if x['kind']!='nav':continue
 present=[]
 for i in range(1,4):
  g=readcsv(D/f'naval-{i:02}/pairs.csv')
  for key in ['actor_id','opponent']:
   if any(z[key]==n for z in g):present.append(f'{i:02} {key}')
 q=A[n];rows.append(dict(id=n,role=x['effective_player_description'],queue=x['queue'],prereqs=x['prerequisites'],price=x['cost'],planned_only='|'.join(present),separate=routes.get(n,('depth'if 'Cloak@underwater'in q else 'surface')if n in ns else x['test_route']),carrier=q.get('CarrierMaster',{}).get('Actors',''),detector=q.get('DetectCloaked',{}).get('DetectionTypes',''),target_flags='|'.join(targets(n))if n in ns else '',hold_terrain=n in ban,source=x['source']))
assert len(rows)==58 and all(x['planned_only']or x['id']in routes or x['id']not in ns for x in rows)
strict(D/'naval-01'/'routes.csv',encode(rows))
