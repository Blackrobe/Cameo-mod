import csv,json,hashlib,pathlib,copy
p=pathlib.Path(__file__).resolve().parent
base=json.loads((p/'asset-plan'/'plan.json').read_text(encoding='utf-8-sig'))
base.pop('sha256')
for r in base['batches'][0]['records']:
    r['count']=7 if r['opponent']=='td_nod_minigunner' else 15
out=p/'asset-plan-guard300';out.mkdir(exist_ok=False)
doc=copy.deepcopy(base)
doc['sha256']=hashlib.sha256(json.dumps(base,sort_keys=True,separators=(',',':')).encode()).hexdigest()
(out/'plan.json').write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n',encoding='utf8')
with (p/'candidate-screen.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['role','opponent','baseline_count','baseline_cost','baseline_power_draw','candidate_count','candidate_cost','candidate_power_draw','opponent_count','opponent_cost','credits_delta_vs_opponent','power_draw_delta']);w.writeheader()
    for role,opponent,bc,cc,ec,price,pb,pc in [
        ('intended','td_nod_minigunner',4,7,16,130,25,15),
        ('counter','td_nod_lighttank',9,15,5,930,25,15)]:
        basecost=bc*500; candcost=cc*300; enemycost=ec*price
        w.writerow(dict(role=role,opponent=opponent,baseline_count=bc,baseline_cost=basecost,baseline_power_draw=bc*pb,
            candidate_count=cc,candidate_cost=candcost,candidate_power_draw=cc*pc,opponent_count=ec,opponent_cost=enemycost,
            credits_delta_vs_opponent=round(candcost-enemycost,2),power_draw_delta=(cc*pc-bc*pb)))
print('plan rounds',len(doc['batches'][0]['records']),'screen rows 2')
