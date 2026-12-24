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

import itertools as it,statistics as st,time
tag,dest=sys.argv[1:];root0=f/tag;cw=f/('crosswalk'+tag);rt=f/('routes'+tag);field=f/('field'+tag);out=f/dest
guard=read(cw/'proof.json');questions=rows(cw/'questions.csv');audit=rows(rt/'review-signals.csv');assert len(audit)==len(scope_rows)==2205
deps=[cw/'proof.json',cw/'questions.csv',root0/'games.json',field/'sides.csv',field/'actors.csv',rt/'review-signals.csv',root0/'summary.json',root0/'rate-projections.json',root0/'trials.json',cd/'stance-01/roster.csv']
assert dig(cw/'questions.csv')==guard['files']['questions.csv']
summ=read(root0/'summary.json');rates=read(root0/'rate-projections.json')
base=dt.datetime.fromisoformat(summ['since']);now=dt.datetime.fromisoformat(summ['until']);left=(base+dt.timedelta(days=3)-now).total_seconds()/3600
arms={};four=[];i0=0;keyed=set()
for x in questions:
 pack=x['pack'];folder=f/pack
 if pack not in arms:
  assert dig(folder/'proof.json')==guard['arms'][pack];snapshot(pack)
  arms[pack]={(r['actor_id'],r['opponent'],r['role'],int(r['gap']),int(r['orientation'])):r for r in rows(folder/'rounds.csv')}
  assert len(arms[pack])==len(rows(folder/'rounds.csv'))
 j=(x['build'],x['who'],x['against'],x['orders'],x['spend'],x['opposing'])
 if j in keyed:continue
 keyed.add(j)
 g={pos:arms[pack][(x['who'],x['against'],x['role'],*pos)] for pos in it.product((4,12),(-1,1))}
 assert sum(o['outcome']=='won'for o in g.values())==int(x['won'])
 four.append((x,g))
def test(config,min_hp,excluded=set(),cohort='all'):
 # Stop if first results are all clear in one direction. Check omitted cases as hold-outs.
 n=early=miss=thin=bad=thin20=0;errors=[];predicted=0
 for x,g in four:
  if cohort!='all' and ((cohort=='new')!=(x['pack']>= 'w3-12' and x['pack'].startswith('w3-'))):continue
  n+=1
  chosen=[g[m]for m in config];other=[v for k,v in g.items()if k not in config]
  if x['role']in excluded:continue
  kinds=set(m['outcome']for m in chosen)
  if len(kinds)!=1 or not kinds<={'won','lost'} or any(abs(float(o['margin_pct']))<min_hp for o in chosen):continue
  early+=1;want=chosen[0]['outcome'];predicted+=int((x['role']=='intended'and want=='won')or(x['role']=='counter'and want=='lost'))
  if any(r['outcome']!=want for r in other):
   miss+=1;errors.append(f"{x['pack']} {x['who']} vs {x['against']}")
  else:
   thin+=int(any(abs(float(o['margin_pct']))<10 for o in other))
   thin20+=int(any(abs(float(o['margin_pct']))<20 for o in other))
 return dict(n=n,stops=early,fit=predicted,contradicted=miss,unseen_below10=thin,unseen_below20=thin20,upper_saving_pct=round((4-len(config))*early*25/n,2),examples=errors[:4])
ablate={}
for desc,config in [('one',[(12,1)]),('adverse',[(12,1),(12,-1)]),('diverse',[(12,1),(4,-1)]),('other_diagonal',[(4,1),(12,-1)])]:
 for cutoff in (0,25,50,70):
  k=desc+str(cutoff);ablate[k]={cohort:test(config,cutoff,cohort=cohort)for cohort in ('all','old','new')}
actual=read(root0/'games.json');live=sorted([q for q in actual if q['classification']=='decisive'],key=lambda x:x['end_utc'])
actors=rows(field/'actors.csv');sides=rows(field/'sides.csv');assert len(live)==len(sides)//2
by=co.defaultdict(list);labs=co.defaultdict(set);economy=co.defaultdict(set)
for x in actors:
 if x['scope']!='primary_combat' or x['seat_matches_roster']!='True' or x['producer_matches_roster']!='True':continue
 if not (int(x['opposing_engagements']) or int(x['combat_kill_credit']) or x['credited_attackers']!='{}'):continue
 if any(not x[n] for n in ['first_queued','first_ready','earliest_above_start_count']):continue
 if int(x['first_queued'])>=int(x['first_ready']) or int(x['first_ready'])>int(x['earliest_above_start_count']):continue
 by[x['uid']].append((x['actor'],x['opponent'],x['map']))
gameset=co.defaultdict(set)
hist=[];per=co.defaultdict(set);maps=co.defaultdict(set);double=co.Counter();all_maps=co.defaultdict(set)
for i,q in enumerate(live):
 for s in sides:
  if s['uid']==q['uid']and s['opponent']!=s['faction']:
   labs[s['faction']].add(s['opponent']);all_maps[s['faction']].add(s['map'])
 for k,r,m in by[q['uid']]:
  per[k].add(r);maps[k].add(m);gameset[k].add(q['uid'])
 hist.append(dict(i=i+1,n=len(per),two=sum(len(v)>=2 and len(gameset[k])>=2 for k,v in per.items()),diverse=sum(len(v)>=2 and len(maps[k])>=2 for k,v in per.items()),factions=sum(len(labs[k])>=2 and len(all_maps[k])>=2 for k in labs),seconds=q['seconds']))
checks=read(field/'match-index.json')['summary'];assert hist[-1]['n']==checks['post_ready_more_than_starters'] and hist[-1]['two']==checks['two_opponents_above_starters']
assert len(audit)==2205
sideplates={t for a in audit for t in a['factions'].split('|')if t and t not in ['none','neutral']}
assert len(live)==41 if tag=='1400'else len(live)>0
elapsed=sum(r['seconds']for r in live)
costs=st.mean(q['seconds']for q in live);med=st.median(q['seconds']for q in live)
needed_factions=sum(max(2-len(labs[a]),2-len(all_maps[a]),0) for a in sideplates)
demand=co.Counter(x['kind'] for x in audit)
demand['faction']=33;demand['power']=95
targets={}
for k,n in demand.items():
 t=rates['categories'][k];d=t['integrated']['all']['remaining'];assert d<=n
 targets[k]=dict(total=n,remaining=d,needed_h=round(d/left,3),observed_recent=t['integrated']['since']['rate'],observed_all=t['integrated']['all']['rate'])
perhour=sum(v['remaining'] for v in targets.values())/left;byrole=co.Counter(x['route']for x in audit if x['kind']=='primary_combat')
catalog={k:dict(n=sum(a['kind']==k for a in audit),seen=sum(a['kind']==k and int(a['presence'])>0 for a in audit),paid_or_placed_signal=sum(a['kind']==k and int(a['ordered_or_placed'])>0 for a in audit),variety=sum(a['kind']==k and int(a['different_maps'])>1 and int(a['opponents'])>1 for a in audit)) for k in demand}
baseline_stance={x['actor_id']:x for x in rows(cd/'stance-01/roster.csv')}
def stance_match(x):return all(i in baseline_stance and baseline_stance[i]['human']==j for i,j in zip((x['who'],x['against']),x['orders'].split('/')))
human={x['who']for x,q in four if stance_match(x)}
gates=dict(eligible_order_questions=len(four),matching_human_orders=sum(stance_match(x) for x,g in four),matching_human_units=len(human),explicit_defend_units=len(set(x['who'] for x,g in four if 'Defend'in x['orders'])),field_total=len(live),mean=round(costs,2),median=med,sampled_time_hours=round(elapsed/3600,3),field_opps_maps=hist[-1],teams=len(sideplates),additional_seats_at_least=needed_factions,pairs_floor=(needed_factions+1)//2,all_pairs=33*32//2,swapped_pairs_floor_hours=round(33*32*costs/3600,2),using_unique_only_unrealistic='Assumes perfect scheduling and 100 percent utilization. Faction count uses observed opponents and map variation. No claims about quality from coverage alone.',series=[hist[j-1]for j in sorted(set([10,20,30,len(hist)-10,len(hist)]))])
saved={}
for a in ['direct','air','naval','conditional']:
 saved[a]=[sum(u['kind']=='primary_combat'and u['route']==a and int(u[t])>0 for u in audit)for t in ['presence','ordered_or_placed','possible_stock_observations']]
out.mkdir()
doc=dict(data={q.relative_to(ev).as_posix():dig(q)for q in deps},until=now.isoformat(),left=left,targets=targets,perhour=perhour,seconds_per_unit=3600/perhour,catalog=catalog,combat=byrole,sampling=saved,simulation=ablate,field=gates,limits='Different scopes never pooled to claim completions. Seconds per decision is the overall pacing constraint. No prediction replaces an actual result. Downsampling compares withheld orientations and gaps. No claim of independence, cross-build validity or unobserved counter safety.')
print(write_one(out/'method.json',doc)[:16],round(perhour,3),'per hour',round(left,2),'hours',gates)
for k in ('one0','adverse0','diverse0','diverse25','diverse50','diverse70'):
 v=ablate[k];print(k,[(x['n'],x['stops'],x['contradicted'],x['unseen_below10'],x['upper_saving_pct'])for x in v.values()])
