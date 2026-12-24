import json,hashlib,pathlib
p=pathlib.Path(__file__).resolve().parent
base=json.loads((p/'asset-plan'/'plan.json').read_text(encoding='utf-8-sig'))
base.pop('sha256')
for r in base['batches'][0]['records']:
    r['power_per_actor']=25
    r['asset_power']=20
doc=base
doc['sha256']=hashlib.sha256(json.dumps(doc,sort_keys=True,separators=(',',':')).encode()).hexdigest()
out=p/'asset-plan-native-gdi-baseline-r2'
out.mkdir(exist_ok=False)
(out/'plan.json').write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n',encoding='utf8')
print('native GDI Guard baseline',len(doc['batches'][0]['records']),'rounds; all original $500 towers')
