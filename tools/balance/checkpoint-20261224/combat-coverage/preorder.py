"""Exclude pre-order damage on either side. Never edit the pilot archive."""
from verify_decisions import *
from scoped import write_new
import io
def rows(b):return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
def scan():
 archive=SCRIN/'scrin-review.zip'
 assert hashfile(archive)=='40fdbeae924992c247de543f8ae9daf8e4a9d51ca6405a0d290918f6c3d2258e'
 z=zipfile.ZipFile(archive)
 known=set(x['game']for x in readcsv(SCRIN/'retained_games.csv'))
 cs=readcsv(SCRIN/'scorecard.csv')
 refs={}
 for j,card in enumerate(cs,2):
  for game,idx in zip(split(card['games']),split(card['rounds_by_game']),strict=True):
   for num in idx.split(','):
    k=(game,int(num.strip()))
    assert k not in refs;refs[k]=(j,card['actor'])
 agg=collections.Counter();raw=[];indexed={}
 for path in z.namelist():
  if not path.endswith('/results.csv'):continue
  gd=path.rsplit('/',1)[0];g=gd.split('/')[-1]
  data=rows(z.read(path))
  ok=bool(data)and all(k in data[0] for k in ('pre_order_damage','pre_order_enemy_damage'))
  agg['maps']+=1;agg['starts']+=len(data)
  if not ok:
   agg['not_instrumented']+=len(data);continue
  parent=gd
  if gd.startswith('direct/'):
   parent='games/'+next(x['reference']for x in readcsv(SCRIN/'evidence/direct.csv')if x['game']==g)
  plan=json.loads(z.read(parent+'/fixtures.json'))
  assert len(plan)==len(data)
  agg['instrumented_maps']+=1
  for i,(case,outcome)in enumerate(zip(plan,data),1):
   assert int(outcome['round'])==i
   key=g,i;assert key not in indexed
   a=int(outcome['pre_order_damage']);b=int(outcome['pre_order_enemy_damage'])
   line,subject=refs.get(key,('',''))
   flag=bool(a or b)
   agg['instrumented']+=1
   if flag:agg['nonzero']+=1
   if g in known:agg['retained_instrumented']+=1;agg['retained_nonzero']+=flag
   if line:agg['scorecard_instrumented']+=1;agg['scorecard_nonzero']+=flag
   item=dict(game=g,round=i,unit=case.get('unit',''),opponent=case.get('opponent',''),count=case.get('count',''),enemy_count=case.get('enemy_count',''),gap=case.get('gap',''),orientation=case.get('orientation',''),rear=case.get('adverse',''),pre_order_damage=a,pre_order_enemy_damage=b,retained=int(g in known),scorecard_line=line,outcome=outcome['outcome'],claim='diagnostic_only' if flag else 'no_start_damage',raw=path)
   indexed[key]=item
   if flag:raw.append(item)
 assert set(refs)<=set(indexed)
 clean=[]
 for j,card in enumerate(cs,2):
  allrows=[indexed[k]for k,v in refs.items()if v[0]==j]
  keep=[q for q in allrows if q['claim']=='no_start_damage']
  clean.append(dict(actor=card['actor'],row=j,question=card['question'],opening=card['opening'],target_types=card['target_types'],raw=len(allrows),excluded=len(allrows)-len(keep),clean=len(keep),clean_wins=sum(q['outcome']=='won'for q in keep),clean_losses=sum(q['outcome']=='lost'for q in keep),clean_timeouts=sum(q['outcome']=='timeout'for q in keep),clean_mutual=sum(q['outcome']=='mutual'for q in keep)))
 save(D/'preorder-excluded.csv',encode(raw));save(D/'preorder-scorecard.csv',encode(clean))
 save(D/'preorder-report.json',json.dumps(dict(agg),indent=1).encode())
 first=readcsv(D/'decision-evidence-01.csv')
 filtered=[r for r in first if not r['actor_id'].startswith('scrin_')or indexed[(r['game'],int(r['round']))]['claim']=='no_start_damage']
 print(dict(agg));print('initial',len(first),len(filtered),collections.Counter(r['actor_id']for r in first if r not in filtered))
 for n in active:
  g=[r for r in filtered if r['actor_id']==n and r['role']=='intended']
  print(n,len(g),min(float(y['remaining_pct'])for y in g))
 save(D/'decision-evidence-02.csv',encode(filtered))
 print(collections.Counter((r['unit'],r['opponent'])for r in raw if r['scorecard_line']))
 return filtered
if __name__=='__main__':scan()
