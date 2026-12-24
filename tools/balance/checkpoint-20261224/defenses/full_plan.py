"""Build a conservative plan using only the lead ledger's declared targets and counters."""
import csv,json,pathlib,sys,subprocess
p=pathlib.Path(__file__).resolve().parent
with (p.parent/'combat-coverage/actors.csv').open(encoding='utf-8-sig') as f: lead={r['actor_id']:r for r in csv.DictReader(f)}
with (p/'coverage.csv').open(encoding='utf8') as f: inv={r['actor_id']:r for r in csv.DictReader(f)}
sys.path.insert(0,str(p.parent/'harness'))
import arena_batch as h
def split(s):return [v for v in s.split('|') if v]
def cost(r):
 try:return int(r['cost'])
 except:return 0
chosen=[]; pairs=[]; skipped=[]
for k,r in sorted(inv.items()):
 if r['category']!='direct_combat' or k not in lead or lead[k]['kind']!='def':continue
 a=lead[k]; selected=[]
 for field,role in [('intended_targets','intended'),('counters','counter')]:
  options=[lead[x] for x in split(a[field]) if x in lead and lead[x]['kind'] in ('inf','veh','air')
      and lead[x].get('arena')=='direct' and cost(lead[x])>0 and lead[x]['hp'].isdigit() and int(lead[x]['hp'])>0
      and h.sizes(cost(a),cost(lead[x]),3000)]
  if not options:
   skipped.append(dict(actor_id=k,role=role,reason='no comparable declared mobile target'));continue
  options.sort(key=lambda x:(not bool(set(split(x['factions']))&{'td_nod','td_gdi'}),
                             x['kind']=='air' and role=='counter',abs(cost(x)-cost(a)),x['actor_id']))
  selected.append(dict(actor_id=k,opponent=options[0]['actor_id'],role=role))
 if selected:chosen.append(k);pairs.extend(selected)
with (p/'full-pairs.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['actor_id','opponent','role']);w.writeheader();w.writerows(pairs)
(p/'full-plan-skips.json').write_text(json.dumps(skipped,indent=2)+'\n',encoding='utf8')
with (p/'full-input.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(next(iter(lead.values()))));w.writeheader()
 for k,row in lead.items():
  row=row.copy()
  if k in chosen: row.update({'class':'combat','arena':'direct'})
  w.writerow(row)
out=p/'full-plan-v2'
if out.exists():raise SystemExit('Plan already exists')
subprocess.run([sys.executable,str(p/'powered_arena.py'),'plan','--actors',str(p/'full-input.csv'),
                '--pairs',str(p/'full-pairs.csv'),'--ids',*chosen,'--no-controls','--out',str(out)],check=True)
print('Selected',len(chosen),'with',len(pairs),'pairs; missing roles',len(skipped))

