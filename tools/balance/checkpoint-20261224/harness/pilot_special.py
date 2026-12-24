"""Generate air and water pilot pairs from resolved rules."""
import csv
from arena_batch import arena, HERE

rules = arena.Ruleset(arena.ROOT)
entries = [
    ('scrin_stormrider', 'scrin', 'air', 'scrin_seeker'),
    ('scrin_seeker', 'scrin', 'veh', 'scrin_stormrider'),
    ('td_gdi_missileboat', 'td_gdi', 'nav', 'td_nod_lasercorvette'),
    ('td_nod_lasercorvette', 'td_nod', 'nav', 'td_gdi_missileboat'),
]
rows=[]
for name, faction, kind, opponent in entries:
    a=rules.resolve(name)
    rows.append(dict(actor_id=name, factions=faction, kind=kind, cost=a.get('Valued','Cost'),
                     hp=a.get('Health','HP'), intended_targets=opponent, counters='', peers=''))
with (HERE/'pilot-special.csv').open('x', newline='', encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
