from cross_receipts import *
from decisionio import write_event
import hashlib,os
v=f/'capture-verified-02.json';assert lp.hashfile(v).startswith('5b316933adbb')
name='capture01-remaining-run-93132-r1';p=D.parent/'defenses'/name
proof=jload(v)['scenarios'][name]
files={'receipt':p/'receipt.json','setup':p/'setup.json','log':next(p.rglob('lua.log'))}
assert all(lp.hashfile(t)==proof[k]for k,t in files.items())
src=f/'routes1312/appearances.csv'
shas={os.path.relpath(t,D).replace('\\','/'):lp.hashfile(t) for t in [v,src,*files.values()]}
for n,x in proof['measurements'].items():
 assert x['power_shift']==100 and not x['retained']and x['delay'][0]==x['delay'][1]
 target='TS GDI'if n=='tkm_engineer'else 'TKM'
 uids={r['uid']for r in readcsv(src)if r['id']==n and r['own']=='1'and r['queued']and r['ready']and int(r['queued'])<=int(r['ready'])}
 reason=f"Paid {x['cost']} twice at {x['delay'][0]} ticks each. Screen costing {x['screen_cost']} denied the first at {x['loss']}, exposed {target} yard captured at {x['capture']} elapsed, engineer consumed, 100 power transferred. Foreign power plant order debited {x['foreign_debit']}."
 scope='Hold wider price and repair duties until real exposed approach, bridge, restoration and cross-tech placement checks.'
 data=dict(decision='retain',stage='operational_capture_only',technical_scope='Paid guarded denial and unguarded capture against '+target+' only.',scope_verification='scripted_capture',reason=reason,price_basis=f"{x['cost']} for {x['hp']} HP, same cost and durability as "+('TS GDI engineer'if n=='ts_nod_engineer'else 'FutureTech engineer')+'. Capture only.',price_status='provisional',owner_proof='confirmed',proof='|'.join(shas),evidence_hash=hashlib.sha256(jsonb(shas)).hexdigest(),integration='unchanged_base',owner_acceptance='pending',risks='Supplied sites and scripted screen removal. Foreign debit does not prove placement.',blocker=scope,retest=scope,field_scope=f"{len(uids)} matching-seat games with queue by first readiness. No natural capture inference.")
 write_event(n,1,data)
strict(D/'capture-01/verified-02.json',jsonb(dict(files=shas,measurements=proof['measurements'])))
