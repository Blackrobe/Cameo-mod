"""Serial driver 3. Resume verified batches; retain failures and wall time."""
import pathlib,json,subprocess,sys,os,datetime,time,argparse
p=pathlib.Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--first',type=int,default=0)
ap.add_argument('--stop',type=int,default=50)
ap.add_argument('--seed',type=int,default=92830)
args=ap.parse_args()
plan=p/'full-plan-v2'
batches=json.loads((plan/'plan.json').read_text(encoding='utf8'))['batches']
out=p/'full-runs';out.mkdir(exist_ok=True)
env=os.environ.copy();env.pop('CAMEO_DEFENSE_VARIANT',None)
fail=0
for i in range(args.first,min(args.stop,len(batches))):
 dest=out/f'b{i:03d}-s{args.seed}'
 if dest.exists():
  receipt=dest/'driver-receipt.json'
  if receipt.exists() and json.loads(receipt.read_text(encoding='utf8'))['status']=='verified':
   print('SKIP verified',i,flush=True);continue
  print('BLOCK existing failed',i,flush=True);break
 start=datetime.datetime.now(datetime.timezone.utc)
 with (out/f'b{i:03d}-s{args.seed}.log').open('x',encoding='utf8') as log:
  proc=subprocess.run([sys.executable,str(p/'powered_arena_empty.py'),'run','--plan',str(plan),'--batch',str(i),
                       '--seed',str(args.seed),'--out',str(dest)],stdout=log,stderr=subprocess.STDOUT,env=env)
 end=datetime.datetime.now(datetime.timezone.utc)
 print('BATCH',i,'exit',proc.returncode,'seconds',round((end-start).total_seconds(),1),flush=True)
 fail=fail+1 if proc.returncode else 0
 if fail>=3:print('STOP: 3 consecutive failures',flush=True);break


