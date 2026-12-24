"""Preserve the twelve approved replacement fixtures without expanding orientations."""
import csv,json,pathlib,sys,collections
p=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(p.parent/'harness'))
import arena_batch as h
with (p.parent/'combat-coverage/actors.csv').open(encoding='utf-8-sig') as f: actors={r['actor_id']:r for r in csv.DictReader(f)}
with (p.parent/'combat-coverage/preorder-replacements.csv').open(encoding='utf-8-sig') as f: rows=[r for r in csv.DictReader(f) if r['test']=='fixed_powered']
assert len(rows)==12
groups=collections.defaultdict(list)
for r in rows:
 a,b=actors[r['actor_id']],actors[r['opponent']]
 assert int(r['adverse'])==0
 n,m=int(r['subject_count']),int(r['opponent_count'])
 cost,ecost,hp,ehp=map(int,(a['cost'],b['cost'],a['hp'],b['hp']))
 # Preserve approved counts even when budgets differ by more than 5%.
 f=('scrin',b['factions'].split('|')[0])
 assert 'scrin' in a['factions'].split('|')
 groups[f].append(dict(actor_id=r['actor_id'],opponent=r['opponent'],role=r['role'],count=n,enemy_count=m,
   cost=cost,enemy_cost=ecost,kind='def',enemy_kind=b['kind'],hp=hp,enemy_hp=ehp,gap=int(r['gap']),
   orientation=int(r['orientation']),adverse=0,former_game=r['former_game'],former_round=r['former_round']))
batches=[dict(index=i,factions=list(f),terrain='land',records=v) for i,(f,v) in enumerate(sorted(groups.items()))]
doc=dict(version=1,budget=3000,batches=batches,skipped=[])
doc['sha256']=h.digest(doc)
out=p/'scrin-replacement-plan';out.mkdir(exist_ok=False)
(out/'plan.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8')
print('Preserved',len(rows),'fixtures in',len(batches),'faction batches')

