from pathlib import Path
from datetime import datetime,timedelta
import argparse,hashlib,json,re
f=Path(__file__).resolve().parent
def read(file):return json.loads(file.read_bytes())
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def main(old,now,field):
 for key in (old,now,field):assert re.fullmatch('[A-Za-z0-9_-]+',key)
 prior=read(f/old/'pace.json');current=read(f/now/'pace.json');summary=read(f/now/'summary.json')
 anchor=f/field/'match-index.json';matches=read(anchor)
 assert matches['source']==sha(f/now/'games.json') and not matches['rejected']
 end=datetime.fromisoformat(current['at']);start=datetime.fromisoformat(current['start']);boundary=datetime.fromisoformat(prior['at'])
 assert start<boundary<end and prior['start']==current['start']
 def window(z):return (end-z).total_seconds()/3600
 def project(num,left,w):
  v=num/w
  return dict(net=num,hours=round(w,4),rate=round(v,4),remaining=left,days_if_continuous=round(left/v/24,3) if v>0 else None,if_continuous=(end+timedelta(hours=left/v)).isoformat(timespec='seconds')if v>0 else None)
 categories={}
 for cat,rec in current['by_kind'].items():
  before=prior['by_kind'][cat];assert rec['scope']==before['scope']
  categories[cat]=dict(scope=rec['scope'],actual_needed_72=rec['required_72h'],actual_needed_168=rec['required_168h'])
  for stage in ('role_checked','technical','integrated','accepted'):
   n=rec[stage];left=rec['scope']-n;delta=n-before.get(stage,0)
   categories[cat][stage]={'all':project(n,left,window(start)),'since':project(delta,left,window(boundary))}
 t=summary['slot_seconds'];observed=t['finished_run_occupancy'];cap=t['capacity'];assert observed<=cap
 info=dict(asof=end.isoformat(),from_checkpoint=boundary.isoformat(),since_start_hours=round(window(start),4),field=matches['summary'],evidence=sha(anchor),clock=sha(f/now/'pace.json'),previous_clock=sha(f/old/'pace.json'),categories=categories,capacity=dict(t,finished_runs_share_pct=round(100*observed/cap,1),unaccounted_or_live=round(cap-observed,1),unusable_completed_pct=round(100*t['rejected_or_unverified']/observed,1)),conversion='Completed game processes only. Technical role and price forecasts assume unchanged rate and 24-hour uninterrupted operation. The two observed windows are sensitivity cases, not confidence bounds. Earlier-stage cases do not substitute for later-stage rates or sequential gates. Zero verified end-to-end progress yields no finite forecast.',all_finish=None)
 with (f/now/'rate-projections.json').open('x')as out:json.dump(info,out,indent=2)
 combat=categories['primary_combat']
 print(info['asof'],info['since_start_hours'],info['capacity'])
 print(combat['technical'],combat['role_checked'],combat['actual_needed_72'],combat['actual_needed_168'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('old');a.add_argument('now');a.add_argument('field');main(**vars(a.parse_args()))