"""Create a compact GDI protected-asset tower plan from audited actor rows."""
import csv,json,hashlib,pathlib
p=pathlib.Path(__file__).resolve().parent
actors={r['actor_id']:r for r in csv.DictReader((p.parent/'combat-coverage'/'actors.csv').open(encoding='utf-8-sig',newline=''))}
records=[]
for actor,opponent,a,b,role in [
    ('td_gdi_guardtower','td_nod_minigunner',4,16,'intended'),
    ('td_gdi_guardtower','td_nod_lighttank',9,5,'counter')]:
    x=actors[actor]; y=actors[opponent]
    for gap in (4,12):
        for orientation in (1,-1):
            records.append(dict(actor_id=actor,opponent=opponent,role=role,count=a,enemy_count=b,
                gap=gap,orientation=orientation,kind='def',enemy_kind=y['kind'],
                hp=int(x['hp']),enemy_hp=int(y['hp']),cost=int(x['cost']),enemy_cost=int(y['cost']),
                asset='td_gdi_barracks'))
document=dict(version=1,budget=5000,batches=[dict(index=0,factions=['td_gdi','td_nod'],terrain='land',
    room_safe=False,records=records)],skipped=[])
document['sha256']=hashlib.sha256(json.dumps(document,sort_keys=True,separators=(',',':')).encode()).hexdigest()
out=p/'asset-plan'
out.mkdir(exist_ok=False)
(out/'plan.json').write_text(json.dumps(document,indent=2,sort_keys=True)+'\n',encoding='utf8')
print('created',len(records),'protected-asset rounds at',out)
