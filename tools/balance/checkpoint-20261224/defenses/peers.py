"""Find comparable towers; recommendations require actual battle evidence."""
import csv,json,pathlib,collections,statistics
p=pathlib.Path(__file__).resolve().parent
rows=list(csv.DictReader((p/'resolved-roster.csv').open(encoding='utf8')))
inv={r['actor_id']:r for r in csv.DictReader((p/'roster.csv').open(encoding='utf-8-sig'))}
def n(x):
    try:return float(x)
    except:return 0
def active(w):
    c=w['condition']
    return not c or all(t.strip().startswith('!') for t in c.split('&&'))
def role(w):
    return tuple(sorted(t.strip().lower() for t in w.split(',') if t.strip()))
data=[]
for r in rows:
    arms=json.loads(r['arms']); use=[w for w in arms if active(w)]
    roles=tuple(sorted(set(role(w['targets']) for w in use)))
    power=json.loads(inv[r['actor_id']]['power'])
    draw=sum(max(0,-n(w['amount'])) for w in power if not w['requires'])
    cost=n(r['cost']); hp=n(r['hp'])
    dps=sum(sum(h['damage'] for h in w['hits'] if h['type'] in ('AreaDamage','SpreadDamage','TargetDamage','Damage'))*w['burst']/w['cycle'] for w in use if w['cycle']>0)
    special=any(x.split('@')[0].lower() in ('mindcontroller','spawnsactor','spawnsproduction','carrier','heals','repairsnearby','supportpower') for x in inv[r['actor_id']]['traits'].split('|'))
    if r['status']!='combat' or min(cost,hp,dps)<=0 or special or not roles or any(not t for t in roles):continue
    data.append(dict(id=r['actor_id'],factions=r['factions'].split('|'),role=roles,cost=cost,hp=hp,draw=draw,dps=dps,range=max(w['range_cells'] for w in use)))
out=[]
for a in data:
    peers=[b for b in data if a['id']!=b['id'] and set(a['factions'])&set(b['factions']) and a['role']==b['role'] and .7<=b['cost']/a['cost']<=1.4]
    for b in peers:
        out.append(dict(actor_id=a['id'],peer=b['id'],role=str(a['role']),cost=a['cost'],peer_cost=b['cost'],power=a['draw'],peer_power=b['draw'],hp_ratio=round((a['hp']/a['cost'])/(b['hp']/b['cost']),3),nominal_dps_ratio=round((a['dps']/a['cost'])/(b['dps']/b['cost']),3),range_ratio=round(a['range']/b['range'],3) if b['range'] else ''))
with (p/'peer-screen.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print('screened',len(data),'direct non-special towers;',len(out),'same-faction comparable pairs')
for x in sorted(out,key=lambda x:x['hp_ratio'],reverse=True)[:15]:print(x)

