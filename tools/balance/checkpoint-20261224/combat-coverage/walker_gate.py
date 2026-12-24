from cross_receipts import *
def accept():
 p=f/'verified/0014-scrin-gun-walker.json'
 v,=jload(p)['items'];n=v['id'];assert n=='scrin_gun_walker'and v['state']=='integrated'
 report=D.parent/v['proof'];assert lp.hashfile(report)==v['sha256']
 rec=jload(report);src=D/'decisions/scrin_gun_walker-002.json';native=f/'reader-crosscheck-01.json'
 assert rec['reader']==lp.hashfile(native)and rec['decision']==lp.hashfile(src)
 prior=jload(src)
 assert prior['price_status']=='verified'and prior['owner_acceptance']=='pending'and '500'in rec['verdict']
 add(n,2,dict(stage='base_stock_reviewed_integrated',integration='integrated_stock_review_no_gameplay_change',integration_time=v['asof'],phase_review='integrated_stock_review',blocker=v['open'],field_scope=prior['field_scope']+' Independent stock review 0014 retains the 500 escort with nine seat acquisitions. Human play and veteran interactions remain open.',owner_acceptance='pending'),[p,report,src,native])
if __name__=='__main__':accept()
