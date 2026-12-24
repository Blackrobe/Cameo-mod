"""One immutable gate table per saved checkpoint. Decisions stay with their original records."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,sys,io
D=Path(__file__).resolve().parent
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def stages(tag):
 base=D/'checkpoints'/tag
 def data(s):return base.with_name(tag+'-'+s+'.csv')
 src=base.with_suffix('.json')
 cp=json.loads(src.read_bytes())
 def read(s):
  f=data(s);assert digest(f)==cp['evidence'][s+'.csv']
  with f.open(encoding='utf-8-sig',newline='')as stream:return {x['actor_id']:x for x in csv.DictReader(stream)}
 actors,ds=read('actors'),read('decisions')
 result=[]
 for n in sorted(cp['field_decisions']):
  x,y=actors[n],ds[n]
  assert x['decision']==y['decision'] and x['scope_verification']==y['scope_verification']=='native_verified'
  scoped=n in cp['price_technical_ids']
  gate='integrated stock' if (x['technical_stage']=='base_stock_reviewed_integrated' or y.get('integration')=='integrated_stock' and scoped and n in cp['independently_confirmed_ids']) else 'technical price'if scoped else 'role only'
  result.append(dict(actor_id=n,decision=x['decision'],cost=x['cost'],gate=gate,role_check=int(n in cp['independent_role_ids']),price_check=int(n in cp['independently_confirmed_ids']),actor_stage=x['technical_stage'],**{k:y.get(k,'')for k in ('price_status','price_watch','technical_scope','case_count','order_scope','field_gate','field_recommendation','integration','owner_acceptance','blocker','risks','retest','event','at_utc','evidence_hash')},receipt='decisions/'+y['event']+'.json',independent_price_proof=cp['price_proofs'].get(n,'')))
  assert (D/result[-1]['receipt']).exists()
 buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=list(result[0]),lineterminator='\n');w.writeheader();w.writerows(result)
 b=buf.getvalue().encode();p=data('stages-v2' if tag=='1400-wib' else 'stages')
 if not p.exists():
  with p.open('xb')as f:f.write(b)
 assert p.read_bytes()==b
 print(cp['wib'],digest(src)[:16],digest(p)[:16],Counter(x['gate']for x in result),cp['native_verified_counts'],len(cp['independent_role_ids']),cp['since_previous'],cp['contact']['credited_direct_cases'])
 print('partial:',[x['actor_id']for x in result if x['gate']=='role only'])
if __name__=='__main__':stages(sys.argv[1])
