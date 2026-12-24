from cross_receipts import *
for i in (21,22,23):
 file,=f.glob(f'verified/{i:04}*.json')
 for x in jload(file)['items']:
  n=x['id'];rep=D.parent/x['proof'];assert lp.hashfile(rep)==x['sha256']
  extra=[file,rep]
  if i==23:extra.extend([D/'mixed-proof-05/proof.json',D/'mixed-proof-05/cases.csv'])
  add(n,5 if i==23 else 1,dict(independent_stage=x['state'],technical_review=x['asof'],technical_review_open=x['open'],phase_review='integrated_stock_only' if i==23 else 'operational_capture_only',integration='integrated_stock' if i==23 else 'unchanged_base',blocker=x['open']),extra)
