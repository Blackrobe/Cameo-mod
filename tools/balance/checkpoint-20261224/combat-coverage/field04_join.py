from cross_receipts import *
a=f/'verified/0018-cabal-targeting.json';b=f/'cabal-after-04.json';c=f/'intake/cabal-autotarget-02/applied.json';image=f/'field-build-04/manifest.json'
assert lp.hashfile(c)==jload(b)['applied']
rel,=jload(c)['paths'];assert jload(c)['paths']==jload(D/'cabal-02/receipt.json')['files']
assert jload(image)['paths'][rel]['after']==jload(c)['paths'][rel]['after']
for x in jload(a)['items']:
 n=x['id'];assert lp.hashfile(b)==x['sha256']and x['state']=='role'
 add(n,1 if n=='cabal_dissolver'else 3,dict(technical_review=x['asof'],technical_review_open=x['open'],phase_review='field04_acquisition_only',integration='local_acquisition_fix',integration_time=jload(c)['integrated_at'],independent_stage='role',field_scope='Baseline exposure only. Post-fix field image verified. Actual purchases not yet verified on that image.'),[a,b,c,image])
q=D/'fusion-01'
obs=readcsv(q/'ordinary.csv')
index=f/'field1223/match-index.json'
out=[]
for v in obs:
 uid=v['uid'];seat=v['seat']
 proof=next(x for x in jload(index)['proof']if x['uid']==uid)
 path=D.parent/proof['source_path']
 data={}
 for k in ['unit-queue-','placements']:
  log,=path.rglob('cameo-ai-'+k+'*.jsonl')
  assert lp.hashfile(log)==proof['sources'][k]
  with log.open(encoding='utf-8-sig')as fh:data[k]=[x for x in map(json.loads,filter(str.strip,fh))if x['game_uid']==uid and x['seat']==seat]
 rq=sorted(x['tick']for x in data['unit-queue-']if x['kind']=='queued'and x['type']=='scrin_upgrade_fusion_reactor'and x['tick']<=int(v['ready']))
 centers=sorted(x['placed_tick']for x in data['placements']if x['actor']=='scrin_nerve_center' and x['placed_tick']<=int(v['ready']))
 plants=sorted(x['placed_tick']for x in data['placements']if x['actor']=='scrin_reactor'and x['placed_tick']<=int(v['ready']))
 assert rq[0]==int(v['queued']) and centers[0]==int(v['nerve'])
 out.append(dict(**v,queues='|'.join(map(str,rq)),centers='|'.join(map(str,centers)),last_request_interval=int(v['ready'])-rq[-1],basic_placements=len(plants),basic_ticks='|'.join(map(str,plants)),source=proof['sources']['placements'],requests=proof['sources']['unit-queue-']))
strict(q/'queue-chronology.csv',encode(out))
print([(x['uid'][:5],x['queues'],x['centers'],x['last_request_interval'],x['basic_placements'])for x in out])
