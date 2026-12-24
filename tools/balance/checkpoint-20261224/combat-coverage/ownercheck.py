"""Reconcile raw owner telemetry and pre-order damage without changing earlier records."""
from verify_decisions import *
from scoped import write_new
p=D/'decision-evidence-02.csv'
flt=readcsv(p);raw=readcsv(D/'decision-evidence-01.csv')
indexed={};proofs=[]
for row in raw:
 src=(D/row['raw']).resolve().parent
 if src in indexed:continue
 logs=[q for q in (src/'games').glob('**/Logs/cameo-ai-players-*.jsonl')if q.stat().st_size>0]
 actual=set()
 for f in logs:
  for ln in f.read_text(encoding='utf-8-sig').splitlines():
   if not ln.strip():continue
   r=json.loads(ln)
   if r['seat']=='seat_4':actual.add(r['faction'])
 expected=factions(row['actor_id'])[0]
 verdict='match_seat_only' if actual=={expected}else 'mismatch' if actual else 'unknown'
 v=dict(game=row['game'],raw=rel(src),expected=expected,player_seat4=many(sorted(actual)),status=verdict,proof=many(rel(f)for f in logs),hashes=many(hashfile(f)for f in logs))
 indexed[src]=v;proofs.append(v)
save(D/'owner-audit.csv',encode(proofs))
print('owners',len(proofs),collections.Counter(x['status']for x in proofs))
for n in active+['army_bazooka','army_biplane','army_machinegunner','army_grenadier','army_halftrack','army_plane']:
 src=D/'decisions'/(n+'-001.json');old=json.loads(src.read_bytes())
 rows=[x for x in flt if x['actor_id']==n]
 tgt=[x for x in rows if x['role']=='intended'];c=[x for x in rows if x['role']=='counter']
 if n=='scrin_seeker':
  old.update(reason='36 primary starts without prior damage all won. Weakest 61.4% HP. All 40 counter games lost. Twelve additional close starts are diagnostics with pre-order damage.',measured='36/36 intended clean starts at 61.4% minimum, 0/40 counter wins. Excluded 12/88 prior starts from the clean count.',retest='Repeat the 12 contaminated close orientations under locked native owners. Spot-check legal counters and cloak detection.')
 old.update(event=n+'-002',at_utc=recordtime(),proof=many([old['proof'].replace('decision-evidence-01.csv','decision-evidence-02.csv'),'owner-audit.csv','preorder-scorecard.csv']),evidence_hash=hashfile(p)if rows else '',case_count=len(rows),blocker='Native owner confirmation required. '+old['blocker'],scope_verification='diagnostic_only',supersedes=n+'-001',owner_proof='mismatch_or_missing',primary_cases=len(tgt),counter_cases=len(c))
 dst=D/'decisions'/(n+'-002.json')
 if dst.exists():old['at_utc']=json.loads(dst.read_bytes())['at_utc']
 write_new(dst,(json.dumps(old,ensure_ascii=False,indent=1,sort_keys=True)+'\n').encode())
repl=[]
for v in readcsv(D/'preorder-excluded.csv'):
 if not v['scorecard_line']:continue
 repl.append(dict(actor_id=v['unit'],opponent=v['opponent'],role='intended',subject_count=v['count'],opponent_count=v['enemy_count'],gap=v['gap'],orientation=v['orientation'],adverse=v['rear'],former_game=v['game'],former_round=v['round'],test='fixed_powered'if kind(v['unit'])=='def'else 'mobile'))
save(D/'preorder-replacements.csv',encode(repl))
print(collections.Counter(r['test']for r in repl))
