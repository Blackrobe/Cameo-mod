"""Capture isolated technical and stock approvals without assigning owner acceptance."""
from cross_receipts import *
def id_receipts():
 p=f/'verified/0012-rocket-scouts.json'
 for v in jload(p)['items']:
  n=v['id'];assert n in (Y,PB)and v['state']=='integrated'
  report=D.parent/v['proof'];assert lp.hashfile(report)==v['sha256']
  rev=jload(report);entry=rev['actors'][n]
  prior=6 if n==Y else 4
  src=D/'decisions'/entry['assessment']
  assert src.name==f'{n}-{prior-1:03}.json' and entry['lead']==lp.hashfile(src)
  assert rev['paired']==lp.hashfile(f/'combined-comparison-02.json')
  assert n in rev['native']and ('as42rockets'if n==Y else 'PitbullRockets')in rev['native']
  data=jload(D/'decisions'/f'{n}-{prior:03}.json')
  assert data['supersedes']==src.stem and data['price_status']=='verified' and data['owner_acceptance']=='pending'
  add(n,prior,dict(stage='base_stock_reviewed_integrated',integration='integrated_stock_review_no_gameplay_change',integration_time=v['asof'],phase_review='integrated_stock_review',blocker=v['open'],field_scope=data['field_scope']+' Foreman reviewed the preceding price receipt and retained both base roles on field-build-01, with native actor and weapon continuity to isolated image 02. The separate field-1120 review was recorded afterwards.',owner_acceptance='pending'),[p,report,src])
 p2=f/'verified/0011-scrin-disintegrator-technical.json'
 v,=jload(p2)['items'];path=D.parent/v['proof']
 assert v['id']=='scrin_disintegrator' and v['state']=='technical' and lp.hashfile(path)==v['sha256']
 add(v['id'],3,dict(technical_review=v['asof'],technical_review_open=v['open'],owner_acceptance='pending'),[p2,path])
if __name__=='__main__':id_receipts()
