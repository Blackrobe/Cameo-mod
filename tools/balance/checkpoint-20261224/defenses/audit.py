"""Offline fixed-defense audit of the shared active resolved snapshot."""
import csv, gzip, json, pathlib, collections, re
here=pathlib.Path(__file__).resolve().parent
shared=here.parent/'combat-coverage'
with gzip.open(shared/'resolved.json.gz','rt',encoding='utf-8') as f: data=json.load(f)
acq=json.loads((shared/'acquisition.json').read_text(encoding='utf-8'))
actors=data['actors']; weapons={k.lower():v for k,v in data['weapons'].items()}
owners=collections.defaultdict(set)
for faction,ids in acq['options'].items():
    for a in ids: owners[a].add(faction)
def nodes(a,key): return [(k,v) for k,v in a.items() if k==key or k.startswith(key+'@')]
def number(x,default=0):
    try: return float(x)
    except (TypeError,ValueError): return default
def distance(x):
    if isinstance(x,str) and 'c' in x:
        a,b=x.split('c',1)
        return (number(a)*1024+number(b))/1024
    return number(x)/1024
def get(a,key,default=''): return a.get(key,default) if isinstance(a,dict) else default
def analyze(a):
    arms=[]
    for slot,arm in nodes(a,'Armament'):
        name=get(arm,'Weapon'); w=weapons.get(name.lower(),{})
        hits=[]
        for k,v in w.items():
            if not k.startswith('Warhead') or not isinstance(v,dict): continue
            dmg=number(v.get('Damage'))
            if dmg>0 and v.get('$') not in ('DamagesConcrete','CreateEffect'):
                hits.append(dict(type=v.get('$'),damage=dmg,targets=v.get('ValidTargets',''),versus=v.get('Versus',{}),percentage=v.get('PercentageVersus',{})))
        rng=distance(w.get('Range')); reload=number(w.get('ReloadDelay')); burst=number(w.get('Burst'),1)
        delays=[number(x) for x in str(w.get('BurstDelays','')).split(',') if x.strip()]
        gaps=max(0,int(burst)-1)
        cycle=reload+(sum(delays[:gaps]) if len(delays)>1 else gaps*(delays[0] if delays else 5))
        arms.append(dict(slot=slot,weapon=name,condition=get(arm,'RequiresCondition'),range_cells=round(rng,2),reload=reload,burst=burst,cycle=cycle,targets=w.get('ValidTargets',''),invalid=w.get('InvalidTargets',''),hits=hits,source=w.get('__source','')))
    return arms
rows=[]
for aid,fac in sorted(owners.items()):
    a=actors.get(aid,{})
    if not nodes(a,'Building') or nodes(a,'Mobile') or nodes(a,'Aircraft'): continue
    b=get(a,'Buildable',{}); queue=get(b,'Queue')
    arm=analyze(a)
    attacks=[k for k in a if k.startswith('Attack')]
    special=[k for k in a if any(x in k.lower() for x in ('intercept','detectcloaked','reveal','repair','supportpower','cloak','mine','shield','heal'))]
    defense=any(x in queue.lower() for x in ('defen','defenc'))
    if not (arm or attacks or defense or (special and defense)): continue
    power=[dict(trait=k,amount=number(get(v,'Amount')),condition=get(v,'RequiresCondition')) for k,v in nodes(a,'Power')]
    status='combat' if arm else 'support'
    if not b: status='conditional'
    row=dict(actor_id=aid,factions='|'.join(sorted(fac)),status=status,queue=queue,prerequisites=get(b,'Prerequisites'),cost=number(get(get(a,'Valued',{}),'Cost')),hp=number(get(get(a,'Health',{}),'HP')),armor=get(get(a,'Armor',{}),'Type'),power=json.dumps(power,separators=(',',':')),arms=json.dumps(arm,separators=(',',':')),attacks='|'.join(attacks),special='|'.join(special),traits=a.get('__traits',''),source=a.get('__source',''))
    rows.append(row)
with (here/'resolved-roster.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('fixed',len(rows),collections.Counter(r['status'] for r in rows))

