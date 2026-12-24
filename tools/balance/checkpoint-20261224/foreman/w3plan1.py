"""Independent W3 plan check, not evidence that any game ran."""
from pathlib import Path
import json,csv,hashlib,collections as co,datetime as dt,argparse,re
base=Path(__file__).resolve().parent
src=base.parent/'combat-coverage'
def load(f):return json.loads(f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):
 with f.open(encoding='utf-8-sig',newline='')as s:return list(csv.DictReader(s))
def check(expr,msg):
 if not expr:raise ValueError(msg)
def main(tag,sources):
 check(re.fullmatch('[a-zA-Z0-9_-]+',tag) and all(re.fullmatch(r'wave3-\d\d',v)for v in sources),'tag')
 orig=base.parent/'roster-start-d3b167a46a47.csv';check(sha(orig).startswith('d3b167a46a47'),'roster')
 all_ids={r['actor_id']:r for r in read(orig)};heroes={r['actor_id']:r for r in read(src/'stance-01/roster.csv')}
 hazards={r['actor_id']for name in ['product-terrain-paths','tint-activation']for r in read(src/('hazards/'+name+'.csv'))}
 holds=set(('futuretech_cannondroid','futuretech_missiledroid','futuretech_scoutdroid','futuretech_shotgundroid','tsprobe'))
 accepted={};observed=set();repeats=[];sids=set();issues=[]
 for name in sources:
  d=src/name;file=d/'scope.json';m=load(file)
  try:
   check(m['baseline']=='d9bca9e2fa09800d'and all(sha(d/f)==t for f,t in m['files'].items()),'manifest')
   tables=[read(d/f) for f in ['pairs.csv','stances.csv','matchup.csv']]
   tt=[{(r['actor_id'],r['opponent'],r['role']):r for r in t}for t in tables]
   check(all(len(t)==len(a)==len(tables[0]) for t,a in zip(tables,tt)) and len(tt[0])<=36 and set(tt[0])==set(tt[1])==set(tt[2]),'questions')
   intended=set((d/'ids.txt').read_text(encoding='utf-8-sig').splitlines())
   check(intended=={k[0]for k in tt[0]} and len(intended)==m['actors'],'empty or extra actor')
   mincost=10**9;maxcost=0;results=[];pairset=[];prior=[]
   for k,r in tt[0].items():
    s=tt[1][k];info=tt[2][k];a,b,role=k
    check(a!=b and r['case']==s['case']=='both_ai',(a,b,'target'))
    check(r['prediction'] and r['basis'] and r['subject_hit'],(a,b,'arm'))
    for ident,tag1 in [(a,'subject'),(b,'opponent')]:
     unit=all_ids[ident];price=int(unit['cost']);count=int(r[tag1+'_count']);cap=unit['build_limit']
     check(ident not in holds|hazards,(ident,'hazard, controlled or disabled'))
     check(heroes[ident]['ai']==s[tag1+'_stance']=='AttackAnything',(ident,'stance'))
     check(0<count<=16 and (not cap.isdigit()or int(cap)==0 or count<=int(cap)),(ident,'quantity'))
     check(price==int(info[tag1+'_price']) and price>0 and count*price==int(r[tag1+'_spend'])==int(s[tag1+'_spend']),(ident,'spend'))
    l=int(r['subject_spend']);z=int(r['opponent_spend'])
    check(100*abs(l-z)<=5*min(l,z),(a,b,'gap'))
    mincost=min(mincost,l,z);maxcost=max(maxcost,l,z)
    pair=tuple(sorted([(a,l),(b,z)]));pairset.append(pair)
    if pair in observed or pairset.count(pair)>1:prior.append([name,pair])
   sids.update(intended);observed.update(pairset);repeats+=prior
   accepted[name]=dict(sha=sha(file),pairs=m['files']['pairs.csv'],stances=m['files']['stances.csv'],purpose=m['focus'],actors=len(intended),count=len(tt[0]),min_spend=mincost,max_spend=maxcost)
  except Exception as e:issues.append([name,str(e)])
 doc=dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),roster=sha(orig),sources=accepted,issues=issues,duplicates=repeats,subjects=len(sids),unique_pairs=len(observed),limit='Static scheduling check only. Price, active kit and outcomes require native checks.')
 with (base/(tag+'.json')).open('x')as s:json.dump(doc,s,indent=2)
 print(len(accepted),len(sids),len(observed),len(repeats),issues[:4])
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('tag');ap.add_argument('sources',nargs='+');main(**vars(ap.parse_args()))