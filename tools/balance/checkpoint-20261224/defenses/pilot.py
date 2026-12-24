import csv,json,gzip,pathlib
p=pathlib.Path(__file__).resolve().parent
q=p.parent/'combat-coverage'
with gzip.open(q/'resolved.json.gz','rt',encoding='utf8') as f:d=json.load(f)
acq=json.loads((q/'acquisition.json').read_text(encoding='utf8'))['options']
ids=['td_gdi_guardtower','td_nod_gunturret','td_nod_minigunner','td_nod_lighttank']
with (p/'pilot-actors.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['actor_id','factions','kind','cost','hp']);w.writeheader()
 for k in ids:
  a=d['actors'][k];w.writerow(dict(actor_id=k,factions='|'.join(f for f,v in acq.items() if k in v),kind='def' if 'Building' in a else a['__kind'],cost=a['Valued']['Cost'],hp=a['Health']['HP']))
with (p/'pilot-pairs.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['actor_id','opponent','role']);w.writeheader()
 for k in ids[:2]:
  for o in ids[2:]:w.writerow(dict(actor_id=k,opponent=o,role='intended' if o==('td_nod_minigunner' if k=='td_gdi_guardtower' else 'td_nod_lighttank') else 'counter'))

