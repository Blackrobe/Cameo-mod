import csv,json,pathlib,statistics,collections,re
p=pathlib.Path(__file__).resolve().parent
rows=list(csv.DictReader((p/'resolved-roster.csv').open(encoding='utf-8')))
def n(x): 
    try:return float(x)
    except:return 0
out=[]
for r in rows:
    a=json.loads(r['arms']); power=json.loads(r['power'])
    active=[w for w in a if not w['condition'] or w['condition'].startswith('!')]
    roles=sorted({w['targets'] for w in active if w['targets']})
    # Nominal, unarmored direct damage only. Excludes conditional positive slots.
    dmg=sum(sum(h['damage'] for h in w['hits'] if h['type'] in ('AreaDamage','SpreadDamage','TargetDamage','Damage'))*w['burst']/w['reload'] for w in active if w['reload']>0)
    cost=n(r['cost']); hp=n(r['hp']); pw=sum(max(0,-x['amount']) for x in power if not x['condition'])
    role='|'.join(roles)
    out.append(dict(actor_id=r['actor_id'],factions=r['factions'],status=r['status'],role=role,cost=cost,hp=hp,power_draw=pw,nominal_dps=round(dmg,2),range_cells=max([w['range_cells'] for w in active] or [0]),conditional_slots=len(a)-len(active),source=r['source'],hp_per_cost=round(hp/cost,2) if cost else 0))
with (p/'screen.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for r in sorted((x for x in out if x['status']=='combat' and x['cost']>=300 and x['nominal_dps']>0),key=lambda x:x['hp_per_cost'])[:25]:
    print(r['actor_id'],r['factions'],r['role'],r['cost'],r['hp'],r['hp_per_cost'],r['power_draw'],r['nominal_dps'])
print('roles',collections.Counter(x['role'] for x in out if x['status']=='combat').most_common(8))

