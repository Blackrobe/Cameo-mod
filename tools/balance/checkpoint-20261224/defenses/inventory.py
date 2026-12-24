"""Fixed defense inventory from active resolved Cameo rules. Run from repository root."""
import csv, sys, pathlib, json, re
root = pathlib.Path.cwd()
sys.path[:0] = [str(root/'tools/audit'), str(root/'tools/balance')]
from cameo_model import Model
from armament_roles import role_of_targets
out = pathlib.Path(__file__).resolve().parent
m = Model(root)
factions = [f.internal for f in m.real_factions() if f.selectable]
extra = frozenset(m.lobby_tokens())
owners = {}
for f in factions:
    for a in m.roster(f, extra):
        owners.setdefault(a, []).append(f)
rows = []
def val(n,*p): return n.get(*p) or '' if n else ''
for a, fac in sorted(owners.items()):
    n = m.rs.resolve(a)
    if n is None or not n.child('Building') or n.child('Mobile') or n.child('Aircraft'): continue
    b = n.child('Buildable')
    queue = val(b,'Queue')
    arms = n.children_named('Armament')
    attacks = [c for c in n.children if c.key.startswith('Attack')]
    defense = any(x in queue.lower() for x in ('defen', 'defenc'))
    if not (arms or attacks or defense): continue
    weapons = []
    for arm in arms:
        w = val(arm,'Weapon')
        try: wr = m.rs.resolve_weapon(w) if w else None
        except Exception: wr = None
        role, unknown = role_of_targets(val(wr,'ValidTargets'),val(wr,'InvalidTargets')) if wr else ('unresolved',())
        weapons.append(dict(slot=arm.key, weapon=w, role=role, unknown=list(unknown), range=val(wr,'Range'), reload=val(wr,'ReloadDelay'), requires=val(arm,'RequiresCondition'), burst=val(wr,'Burst')))
    traits = [c.key for c in n.children if c.key not in ('Building','Buildable','Valued','Health','Armor','Tooltip')]
    power = [dict(trait=c.key, amount=val(c,'Amount'), requires=val(c,'RequiresCondition')) for c in n.children_named('Power')]
    status = 'combat' if any(w['weapon'] for w in weapons) else 'support'
    if not b: status = 'conditional'
    rows.append(dict(actor_id=a,factions='|'.join(sorted(fac)),status=status,queue=queue,prerequisites=val(b,'Prerequisites'),cost=val(n,'Valued','Cost'),hp=val(n,'Health','HP'),armor=val(n,'Armor','Type'),power=json.dumps(power),weapons=json.dumps(weapons),traits='|'.join(traits),source=f'{n.file}:{n.line}'))
with (out/'roster.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['actor_id']); w.writeheader(); w.writerows(rows)
print('factions',len(factions),'fixed entries',len(rows),'statuses',{s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})})

