from cross_receipts import *
from decisionio import write_event
import hashlib,re,os
file,=f.glob('verified/0020*.json')
for x in jload(file)['items']:
 rep=D.parent/x['proof'];assert lp.hashfile(rep)==x['sha256']
 add(x['id'],5,dict(independent_stage=x['state'],technical_review=x['asof'],technical_review_open=x['open'],phase_review='integrated_stock_only',integration='integrated_stock',blocker=x['open']),[file,rep])
p=D/'capture-01';src=f/'routes1223/appearances.csv';m=f/'field1223/match-index.json'
ref=next(t for t in jload(m)['proof']if t['uid'].startswith('aabfd'))
debug,=(D.parent/ref['source_path']).rglob('debug.log')
assert lp.hashfile(debug)==ref['sources']['debug']
s=debug.read_text(encoding='utf-8-sig',errors='replace')
assert 'eng_capture_result target=tkm_constructionyard value=5000 kind=Yard half=Own enemy_owned=1 pass=priority success=1'in s
pts=[];paths=[src,m,debug];frames={}
for name in ['capture01-futuretech-93130-r4','capture01-team-run-93131-r2']:
 folder=D.parent/'defenses'/name;ep,=folder.glob('*evidence.json');e=jload(ep);rp=folder/'receipt.json';rc=jload(rp)
 log=Path(rc['support'])/'Logs/lua.log';assert lp.hashfile(log)==rc['lua_sha256'] and rc['exit_code']==0 and e['status']=='mechanics-verified'
 assert e['rules_hash']=='d9bca9e2fa09800d'
 raw=log.read_text(encoding='utf-8-sig').splitlines()
 paths.extend([ep,rp,log])
 for k,ls in (e.get('case_markers') or {'futuretech':e['capture_markers']}).items():
  assert all(l in raw for l in ls)
  get=lambda text:[dict(re.findall(r'(\w+)=([^ ]+)',s))for s in ls if 'event='+text+' 'in s]
  a,b=get('paid');u,=get('before');v,=get('denied');w,=get('opened');h,=get('after');y,=get('screen');c,=get('captured');hit,=get('killed');post,=get('foreign-debit')
  n=a['actor'];cost=int(a['debit']);assert a['debit']==b['debit']and hit['from']=='tkm_rifleman'and int(y['paid'])==120*int(y['count'])
  assert u['yardOwner']==v['yardOwner']==c['from']and w['yardOwner']==h['yardOwner']==c['to']!=c['from']
  assert all(t['yardHp']=='1000000'for t in [u,v,w,h])
  assert v['sourceHas']==w['defenderHas']=='false'and v['defenderHas']==w['sourceHas']=='true'
  assert int(w['supplyA'])-int(u['supplyA'])==int(u['supplyB'])-int(w['supplyB'])==100
  assert w['guards']=='0'and int(w['engineers'])==int(k=='cabal')and int(v['debit'])==cost
  assert post['id']=='tkm_powerplant'and post['debit']=='400'and int(h['debit'])==cost*2+400
  assert get('end')[0]['success']=='true'
  own=[r for r in readcsv(src)if r['id']==n and r['own']=='1']
  clean=[x for x in own if x['ready']and x['queued']and int(x['queued'])<=int(x['ready'])]
  pts.append(dict(actor=n,run=name,cost=cost,hp=a['hp'],queue=a['elapsed'],screen=y['paid'],guards=y['count'],death=hit['elapsed'],capture=c['elapsed'],left=w['engineers'],after_debit=h['debit'],matches=len(set(x['uid']for x in clean)),uid='|'.join(x['uid']for x in clean)))
  frames[n]=own
assert len(pts)==4
for k,z in [('verified',pts),('field',[x for a in frames.values()for x in a])]:
 path=p/(k+'.csv');strict(path,encode(z));paths.append(path)
paths=[str(Path(os.path.relpath(x,D)).as_posix())for x in paths];shas={k:lp.hashfile(D/k)for k in paths}
for x in pts:
 n=x['actor'];scope={
 'scrin_assimilator':'500 buys 5000 HP. Moving breaks cloak. Require natural purchase after opener and stationary concealment, bridge use and consumed building repair. Ready without a queue cannot establish ordinary procurement.',
 'cabal_engineer':'800 buys 20000 HP, reusable with 375 capture delay and separate charged repair beam. Confirm a second capture, repeat heal and bridge access. Survival alone does not prove unlimited reuse.',
 'ts_gdi_engineer':'600 buys 10000 HP. Check reusable-engineer option separately and consumed  repair of damaged structures. No automatic credit for transport.',
 'futuretech_engineer':'500 buys 5000 HP. One recorded ordinary opposing yard capture in aabfd. Confirm bridge, restoration, alternative opponent and transport before broad approval.'}[n]
 reason=f"Paid {x['cost']} in {x['queue']} ticks. {x['guards']} paid guards costing {x['screen']} deny entry at {x['death']} ticks. Fresh second purchase after screen removal captures in {x['capture']} ticks. {x['left']} engineer remains. Yard value 5000 with 100-power transfer. Foreign plant order debits 400. Placement open."
 data=dict(decision='retain',stage='operational_capture_only',technical_scope='Retain capture behavior only against an exposed or rifle-guarded TKM yard.',scope_verification='scripted_capture',reason=reason,price_basis=scope,price_status='provisional',owner_proof='confirmed',proof='|'.join(paths),evidence_hash=hashlib.sha256(jsonb(shas)).hexdigest(),integration='unchanged_base',owner_acceptance='pending',risks='Starting buildings were supplied. Script removed the guards for a second legal attempt. No return on investment claim or natural tech transfer from a debit alone.',blocker=scope,retest=scope,field_scope=f"{x['matches']} matching-seat UIDs with a queue before or at readiness. Scripted purchase and use are separate.")
 write_event(n,1,data)
strict(p/'verified-proof.json',jsonb(dict(files=shas,scope='Two scripts. Four independent pairs. 50.58s single and 55.67s triple. No transport, healing or organic capture outside separately observed FutureTech.')))
