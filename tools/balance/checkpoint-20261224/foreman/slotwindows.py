import pathlib as pl, json, os, zipfile, hashlib, subprocess as sp, re, collections as co,csv,datetime as dt,shutil,sys
p=pl.Path;home=p.home();repos=home/'repo';root=repos/'Cameo-mod';wts=repos/'Cameo-mod-worktrees';eng=repos/'OpenRA';h=home/'BALANCE_LAB';ev=h/'main-integration-20261224-0710';f=ev/'foreman';cd=ev/'combat-coverage';hh=ev/'harness';eco=ev/'economy';defe=ev/'defenses'
def git(d,*args,bin=False):
 r=sp.check_output(['git','-c','core.safecrlf=false','-C',str(d),*args]); return r if bin else r.decode('utf-8').strip('\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def state(d):return {s[3:]:s[:2] for s in git(d,'status','--porcelain=v1','--untracked-files=all','-z').split('\0') if s}
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 with z.open('x',encoding='utf-8')as oo:json.dump(x,oo,indent=2)
 assert read(z)==x
 return dig(z)
def snapshot(name):
 folder=f/name;d=read(folder/'proof.json')
 for u in ('rounds','pairs'):assert d[u]==dig(folder/(u+'.csv'))
 return rows(folder/'pairs.csv')
def issue_record(seq,what,proofname,payload,items):
 out=f/proofname
 at=dt.datetime.now(dt.timezone.utc).isoformat()
 body=dict(at=at,**payload)
 encoded=json.loads(json.dumps(body))
 sign=write_one(out,encoded);records=[]
 for roster_kind,actor,status,conditions in items:
  assert status in ('role','technical','integrated','open') and actor==actor.lower()and conditions.strip()and actor in scope_rows
  records.append(dict(id=actor,kind=roster_kind,state=status,asof=at,proof=out.relative_to(ev).as_posix(),sha256=sign,open=conditions))
 new=f/'verified'/('%04d-%s.json'%(seq,what))
 print(out.name,sign,new.name,write_one(new,{'items':records}))
scope_rows={r['actor_id']:r for r in rows(ev/'roster-start-d3b167a46a47.csv')}

old,new=sys.argv[1:];assert all(re.fullmatch('[a-z0-9-]+',v)for v in [old,new])
prev=read(f/old/'summary.json');dst=f/new;cur=read(dst/'summary.json');clock=read(dst/'rate-projections.json');v=read(dst/'spans.json')
zero,last=v['range'];start=dt.datetime.fromisoformat(prev['until']).timestamp();pause=[dt.datetime.fromisoformat(s).timestamp()for s in ['2026-12-24T12:33:59+07:00','2026-12-24T12:35:11+07:00']]
assert pause[1]-pause[0]==72 and zero<start<last
def clip(rows,a,b):
 ans=[]
 for x,y in sorted(rows):
  x=max(x,a);y=min(y,b)
  if y<=x:continue
  if ans and x<=ans[-1][1]:ans[-1][1]=max(y,ans[-1][1])
  else:ans.append([x,y])
 return ans
def length(arr):return sum(y-x for x,y in arr)
def calc(a,b):
 rem=length(clip([pause],a,b));H=b-a;obs=ok=0;parts={}
 for k,entries in v['owners'].items():
  C=clip(entries['complete'],a,b);P=clip(entries['verified'],a,b)
  assert length(clip(C+P,a,b))-length(C)<1e-5
  covered=length(C);verified=length(P);obs+=covered;ok+=verified
  holes=([x[0]-y[1] for x,y in zip(C[1:],C)] +[C[0][0]-a,b-C[-1][1]]) if C else [H]
  parts[k]=dict(finished=round(covered,1),observed_pct=round(100*covered/H,1),rejected_or_unverified=round(covered-verified,1),unclassified_or_live=round(H-covered,1),longest_gap_including_edges=round(max(holes),1),unclassified_segments_over_180s=sum(n>180 for n in holes),fraction_of_unclassified_over_180s=round(sum(n for n in holes if n>180)/sum(holes),3)if sum(holes)else 0)
 return dict(hours=round(H/3600,5),active_hour_est=round((H-rem)/3600,5),pause_seconds=rem,capacity=round(H*len(parts),1),completed=round(obs,1),completed_pct=round(100*obs/(H*len(parts)),2),unusable_or_pending=round(obs-ok,1),unclassified_or_live=round(H*len(parts)-obs,1),owners=parts)
whole=calc(zero,last);interval=calc(start,last);prior=calc(zero,start)
assert abs(whole['completed']-cur['slot_seconds']['finished_run_occupancy'])<0.7
trials=read(dst/'trials.json')
tt={p(x['path']).name:x for x in trials}
seq=[tt[f'wave3-{j}-seed-{880503+j}']for j in range(14,19)]
assert all(x['rounds']==144 and not x['held_rounds']and x['phase']=='role trial' and not x['flags'] for x in seq)
def timing(x):return dt.datetime.fromisoformat(x).timestamp()
gaps=[timing(x['start_utc'])-timing(y['end_utc'])for x,y in zip(seq[1:],seq)];duration=timing(seq[-1]['end_utc'])-timing(seq[0]['start_utc']);secs=sum(t['seconds']for t in seq)
packed=dict(games=5,rounds=720,span=duration,active_seconds=round(secs,1),gaps=gaps,within_block_pct=round(100*secs/duration,2),cases_per_hour=round(720*3600/duration,1))
mob=clock['categories']['primary_combat'];rates={}
for key in ('all','since'):
 rate=mob['integrated'][key]['net']/(whole if key=='all'else interval)['active_hour_est']
 rates[key]=dict(calendar=mob['integrated'][key],net_per_active_hour=round(rate,4),required_ratio_3d=round(mob['actual_needed_72']/rate,3)if rate else None,required_ratio_7d=round(mob['actual_needed_168']/rate,3)if rate else None)
data=dict(asof=cur['until'],prior_snapshot=dig(f/old/'summary.json'),summary=dig(dst/'summary.json'),source=dig(dst/'spans.json'),projections=dig(dst/'rate-projections.json'),gross=whole,interval=interval,prior=prior,packed=packed,rates=rates,scope='Receipt windows are lower bounds. Unknown time includes script preparation, review, launch gaps, open jobs, the 72-second manual pause and gaps in receipts. Verified inputs include controlled diagnostic evidence with no balance credit. Calendar rate is official. Active rate only removes the declared 72-second restart, with no deadline extension. Pack throughput does not convert directly to finished units.')
print(write_one(dst/'utilization.json',data))
print('previous',prior['completed_pct'],'packed',packed)
print('interval',interval);print('overall',whole['completed_pct'],'active rates',rates)
