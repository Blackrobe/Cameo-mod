"""Tie technical decisions to original s50 and live receipts, with separable future acceptance."""
from role_pairs import *
from batchcheck import verify,hashfile
from pathlib import Path
from datetime import datetime,timezone
import json,zipfile,hashlib
from scoped import mobile as repo
def recordtime():return datetime.now(timezone.utc).isoformat()
def rel(p):return Path(os.path.relpath(p,D)).as_posix()
def split(s):return [x.strip()for x in s.split('|')if x.strip()]
def check_archive():
 idx=json.loads((SCRIN/'index.json').read_bytes())
 assert hashfile(SCRIN/'scrin-review.zip')=='40fdbeae924992c247de543f8ae9daf8e4a9d51ca6405a0d290918f6c3d2258e'
 assert 'Checked 74 role rows against 912 unique starts' in (D/'scrin-verified.txt').read_text(encoding='utf-8-sig')
 assert all(hashfile(repo/k)==v for k,v in idx['payload'].items()),[k for k,v in idx['payload'].items() if hashfile(repo/k)!=v]
 z=zipfile.ZipFile(SCRIN/'scrin-review.zip')
 nms=z.namelist()
 for f in ('scorecard.csv','matchups.csv','effects.csv','reference/roster.csv'):
  same=[s for s in nms if s==f or s.endswith('/'+f)]
  assert any(z.read(n)==(SCRIN/f).read_bytes() for n in same),(f,same[:5])
active='scrin_buzzers scrin_devourer_tank scrin_seeker'.split()
def prior():
 check_archive()
 cards=readcsv(SCRIN/'scorecard.csv')
 used=set();records=[]
 for n in active:
  for ix,x in enumerate(cards,2):
   if 'scrin_'+x['actor']!=n:continue
   row=[]
   for g,nums in zip(split(x['games']),split(x['rounds_by_game']),strict=True):
    folder=SCRIN.parent/'runs'/g
    checked=json.loads((folder/'verified.json').read_bytes())
    assert all(hashfile(folder/name)==chk for name,chk in checked['hashes'].items())
    fixtures=json.loads((folder/'fixtures.json').read_bytes())
    result=readcsv(folder/'results.csv')
    for token in nums.split(','):
     i=int(token.strip()); k=(g,i);assert k not in used;used.add(k)
     f=fixtures[i-1];r=result[i-1]
     assert f['unit']==n and int(r['round'])==i
     opp=f['opponent']
     assert price(n)*f['count']==f['cost'] and price(opp)*f['enemy_count']==f['enemy_cost']
     assert all(int(field(A[a],'Health','HP'))*count==hp for a,count,hp in [(n,f['count'],f['hp0']),(opp,f['enemy_count'],f['enemy_hp0'])])
     assert abs(f['cost']-f['enemy_cost'])*20<=min(f['cost'],f['enemy_cost'])
     assert f['count']<=limit(n)and f['enemy_count']<=limit(opp)
     record=dict(actor_id=n,opponent=opp,question=x['question'],case=x['opening'],role='counter'if x['question']=='counter'else 'intended',game=g,seed=checked['seed'],round=i,qty=f['count'],spend=f['cost'],enemy_qty=f['enemy_count'],enemy_spend=f['enemy_cost'],gap=f['gap'],orientation=f['orientation'],outcome=r['outcome'],hp=r['hp'],remaining_pct=r['hp_pct'],enemy_remaining_pct=r['enemy_hp_pct'],ticks=r['ticks'],scorecard_line=ix,proof=rel(folder/'verified.json'),raw=rel(folder/'results.csv'))
     records.append(record);row.append(record)
   assert len(row)==int(x['starts'])
   assert sum(t['outcome']=='won' for t in row)==int(x['wins'])
   assert all(t['outcome']==('lost'if t['role']=='counter'else'won')for t in row)
   assert all(float(t['remaining_pct'])>=30 for t in row if t['role']=='intended')
 return records
def army():
 root=D.parent/'harness';run=root/'wave1-serial-a/batch-0000-seed-871003'
 rows=verify(run,root/'wave1-v2-plan')
 saved=[]
 for x in rows:
  n=x['actor_id'];u=x['opponent']
  assert x['cost']==price(n)and x['enemy_cost']==price(u)
  assert x['hp']==int(field(A[n],'Health','HP')) and x['enemy_hp']==int(field(A[u],'Health','HP'))
  assert not capfail(x)
  p,q=x['count']*x['cost'],x['enemy_count']*x['enemy_cost'];assert abs(p-q)*20<=min(p,q)
  assert x['rules_hash']=='60346f3b0002576c'
  saved.append(dict(actor_id=n,opponent=u,question=x['role'],case='close'if x['gap']==4 else 'adverse',role=x['role'],game=run.name,seed=x['seed'],round=x['result']['round'],qty=x['count'],spend=p,enemy_qty=x['enemy_count'],enemy_spend=q,gap=x['gap'],orientation=x['orientation'],outcome=x['result']['outcome'],hp=x['result']['hp'],remaining_pct=x['result']['hp_pct'],enemy_remaining_pct=x['result']['enemy_hp_pct'],ticks=x['result']['ticks'],scorecard_line='',proof=rel(run/'setup.json'),raw=rel(run/'actor_receipts.json')))
 return saved
if __name__=='__main__':
 rows=prior()+army()
 out=D/'decision-evidence-01.csv'
 b=encode(rows);assert not out.exists()or out.read_bytes()==b
 save(out,b)
 print(len(rows),hashfile(out))
 for n in active+['army_bazooka']:
  intended=[x for x in rows if x['actor_id']==n and x['role']=='intended']
  counter=[x for x in rows if x['actor_id']==n and x['role']=='counter']
  print(n,len(intended),len(counter),min(float(k['remaining_pct'])for k in intended),min(float(k['enemy_remaining_pct'])for k in counter))
