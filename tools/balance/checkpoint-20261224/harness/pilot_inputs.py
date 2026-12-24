"""Create a small pilot actor table from the live resolved rules."""
import csv
from pathlib import Path
from arena_batch import arena, HERE

rules = arena.Ruleset(arena.ROOT)
names = ['scrin_seeker', 'scrin_devourer_tank', 'scrin_annihilator_tripod']
rows = []
for name in names:
    a = rules.resolve(name)
    rows.append(dict(actor_id=name, factions='scrin', kind='veh', cost=a.get('Valued','Cost'),
                     hp=a.get('Health','HP'), intended_targets='|'.join(x for x in names if x != name),
                     counters='', peers=''))
with (HERE/'pilot-actors.csv').open('x', newline='', encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
