"""Freeze the exact original cases first. Check both native owners, zero starting damage and spend."""
from stance_proof import *
import sys
trial={
1:'9152f0cb4495112b9b8b010da6ad3d332fa3bce369982245b00ac779fd4ec090',
2:'0109e4ba0f579aa3c2d9b6bed73f5f84315bcf87c55efe2177dee16c666d3529',
3:'9e9bc25d89ae8119b5956395f1ff87032602c42491cfa687819b48e46ef87c85',
4:'8c89e9eabcaad53eed16a8485c1c7af16661fad39d4418cb24d7b91f480e7474',
5:'19ef70d5cc283c7e7eb4b7aa4ffd5f2fc1b25b49acb6026dca2b0b5eda12b71a',
6:'b07df58710f4ce11f50914859cdfe7a7ed5fd17e2277ef65d69927bc4295931b'}
def verifyw(k,seed=None,sha=None):
 name=f'wave3-{k:02}';plan=R/(name+'-mixed-plan');run=R/f'{name}-seed-{seed or (880500+k)}'
 if k==4:
  check=jload(R/'corrino-extended-01-cap-comparison-and-wave3-04-preflight.json')['wave3_04']
  check['packed_plan_sha256']=check['plan_sha256']
 else:check=jload(R/(name+'-preflight.json'))
 for x in ('pairs','stances'):assert check[x+'_sha256']==lp.hashfile(D/name/(x+'.csv'))
 p,checksum=lp.ab.read_plan(plan)
 assert checksum==(sha or trial[k])==check['packed_plan_sha256']
 pair={namekey(x):x for x in readcsv(D/name/'pairs.csv')}
 rows=p['batches'][0]['records']
 assert len(pair)==36 and len(rows)==144 and len(p['batches'])==1 and not p['skipped']
 assert Counter((namekey(r),r['gap'],r['orientation'])for r in rows)==Counter((key,gap,o)for key in pair for gap in [4,12]for o in [1,-1])
 for r in rows:
  x=pair[namekey(r)]
  for side,n,pricekey,qtykey,spendkey in [(0,r['actor_id'],'cost','count','subject_spend'),(1,r['opponent'],'enemy_cost','enemy_count','opponent_spend')]:
   assert price(n)==r[pricekey] and price(n)*r[qtykey]==int(x[spendkey]),(n,r,x)
   assert attrs(n)['ai']==r['subject_stance'if side==0 else'opponent_stance'] and r['owner_factions'][side]in fits(n)
   assert int(A[n]['Health']['HP'])==r['hp'if side==0 else'enemy_hp']
  a,b=int(x['subject_spend']),int(x['opponent_spend']);assert abs(a-b)*20<=min(a,b)
 print(name,checksum[:12],'verified all inputs')
 if (run/'actor_receipts.json').is_file():
  stance=jload(run/'stance-validation.json')
  assert stance['status']=='verified' and stance['plan_sha256']==checksum
  trace(name,name+'-orders',run,plan,'d9bca9e2fa09800d',checksum)
  assert jload(G/(name+'-orders')/'controls.json')['actor_stances']==stance['native_applied_unit_receipts']
if __name__=='__main__':
 for i in map(int,sys.argv[1:] or trial):verifyw(i)
