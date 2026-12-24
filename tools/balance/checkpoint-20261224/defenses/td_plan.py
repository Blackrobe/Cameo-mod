import csv,pathlib
p=pathlib.Path(__file__).resolve().parent
a={r['actor_id']:r for r in csv.DictReader((p.parent/'combat-coverage/actors.csv').open(encoding='utf-8-sig'))}
units={
 'td_gdi_guardtower':('td_nod_minigunner','td_nod_lighttank'),
 'td_gdi_advancedguardtower':('td_nod_lighttank','td_nod_minigunner'),
 'td_gdi_skyshield':('td_nod_apacheattackhelicopter','td_nod_lighttank'),
 'td_nod_gunturret':('td_gdi_humvee','td_gdi_battletank'),
 'td_nod_laserturret':('td_gdi_humvee','td_gdi_battletank'),
 'td_nod_obeliskoflight':('td_gdi_battletank','td_gdi_minigunner'),
 'td_nod_samsite':('td_gdi_orca','td_gdi_battletank')}
with (p/'td-actors.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=['actor_id','factions','kind','cost','hp']);w.writeheader()
 for k in sorted(set(units)|{x for v in units.values() for x in v}):
  r=a[k];w.writerow({n:r[n] for n in w.fieldnames})
with (p/'td-pairs.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=['actor_id','opponent','role']);w.writeheader()
 for k,(intended,counter) in units.items():
  for o,role in [(intended,'intended'),(counter,'counter')]:w.writerow(dict(actor_id=k,opponent=o,role=role))
print(' '.join(units))

