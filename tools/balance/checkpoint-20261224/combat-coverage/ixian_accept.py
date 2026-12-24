from cross_receipts import *
def verify():
 n='ixian_rockettrooper';p=f/'verified/0013-ixian-rocket.json';v,=jload(p)['items'];assert v['id']==n and v['state']=='technical'
 report=D.parent/v['proof'];assert lp.hashfile(report)==v['sha256']
 done=f/'intake/dune-ixian-01/applied.json';v0=jload(report);a=jload(done)
 assert v0['receipt']==lp.hashfile(done)
 assert a['paths']==jload(D/'dune-01-ixian/receipt.json')['files']
 assert all(lp.hashfile(D.parent/k)==x for k,x in a['proof'].items())
 assert jload(D/'dune-01-ixian/resolved.json')['actor_changes']=={n:{'/Health/HP':['12000','18000']}}
 assert a['unchanged_count']==68
 prior=jload(D/'decisions'/f'{n}-004.json')
 assert int(prior['price'])==300
 add(n,4,dict(integration='applied_isolated_technical_only',integration_time=a['integrated_at'],technical_review=v['asof'],stage='base_job_price_applied_field_pending',phase_review='opening_cargo_upgrade_and_field_open',blocker=v['open'],owner_acceptance='pending',hp_before=12000,hp_effective=18000,hp_intake='../foreman/intake/dune-ixian-01/applied.json',hp_intake_sha256=lp.hashfile(done),technical_scope=prior['technical_scope']+' Foreman isolated intake restricted to Ixian, only 12000 to 18000 HP. Original trial was five units and retained the same Ixian file. No field clearance.'),[p,report,done])
if __name__=='__main__':verify()
