from cross_receipts import *
records={x['actor_id']:x for x in readcsv(D/'base-1219/technical.csv')}
for i in (16,17):
 path,=f.glob('verified/%04d-*.json'%i)
 for item in jload(path)['items']:
  n=item['id']; proof=D.parent/item['proof'];assert lp.hashfile(proof)==item['sha256']
  common=dict(technical_review=item['asof'],technical_review_open=item['open'],independent_stage=item['state'])
  if i==16:
   assert n==K and item['state']=='role'
   add(n,6,dict(common,stage='armor_aa_role_price_reopened',price_status='reopened_margin',technical_scope='Retain only the observed Titan and Orca roles with rifle counter.',phase_review='price_reopened',price_watch='Heavy Koda 3200 vs 3300. Close 59.645 and 62.724 percent left. Long approach +1 lost with enemy 7.567 percent, reverse win with 16.136 percent. Earlier reverse test 1.872 percent.',blocker=item['open'],risks='Approach and first loss timing change multi-launcher concentration.',retest='Compare other launchers against identical Heavy Koda line with matched formation and timing.'),[path,proof,G/'joint-01-baseline-orders/rounds.csv'])
  else:
   x=records[n]; assert item['state']=='technical' and lp.hashfile(D/'decisions'/(x['event']+'.json'))==x['sha256']
   add(n,int(x['event'][-3:]),dict(common,phase_review='independent_technical_price_verified'),[path,proof,D/'base-1219/technical.csv'])
  print(n,item['state'])
