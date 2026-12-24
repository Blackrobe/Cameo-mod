import json,hashlib,pathlib,copy
p=pathlib.Path(__file__).resolve().parent
base=json.loads((p/'asset-plan'/'plan.json').read_text(encoding='utf-8-sig'))
base.pop('sha256')
doc=copy.deepcopy(base)
for r in doc['batches'][0]['records']:
    r['power_per_actor']=25
# A10 is a non-ejecting, armed TD support aircraft. Keep its control cases after
# the original-price GDI Guard Tower protected-asset cases in this isolated map.
for gap in (4,12):
    for orientation in (1,-1):
        doc['batches'][0]['records'].append(dict(
            actor_id='td_gdi_advancedguardtower', opponent='A10', role='intended',
            count=3, enemy_count=2, gap=gap, orientation=orientation,
            kind='def', enemy_kind='air', hp=140000, enemy_hp=50000,
            cost=1600, enemy_cost=0, enemy_cost_status='special-support-no-purchase-price',
            asset='td_gdi_barracks', power_per_actor=80))
doc['budget']=8000
doc['sha256']=hashlib.sha256(json.dumps(doc,sort_keys=True,separators=(',',':')).encode()).hexdigest()
out=p/'asset-plan-native-gdi-r1'
out.mkdir(exist_ok=False)
(out/'plan.json').write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n',encoding='utf8')
print('native GDI power plan:',len(doc['batches'][0]['records']),'rounds; guard baseline 8 + A10 control 4')
