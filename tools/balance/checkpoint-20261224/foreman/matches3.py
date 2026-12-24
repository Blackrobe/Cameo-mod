"""Parse match presence and named opponent evidence. Never auto-count a unit as finished."""
from pathlib import Path
import argparse,collections as co,datetime as dt,csv,hashlib,json,re,statistics
HERE=Path(__file__).resolve().parent
EV=HERE.parent
def verify(test,reason):
 if not test:raise ValueError(str(reason))
def rows(f):
 with f.open('r',encoding='utf-8-sig',newline='') as a:return list(csv.DictReader(a))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def obj(f):return json.loads(f.read_bytes())
def each(f):
 with f.open(encoding='utf-8-sig')as a:
  for line in a:
   if line.strip():yield json.loads(line)
def csvout(f,data):
 if not data:return
 with f.open('x',encoding='utf-8',newline='')as a:
  w=csv.DictWriter(a,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def one(g,root,roster):
 base=(EV/g['path']).resolve()
 verify(base.is_relative_to(EV),'path escapes')
 logs=list(base.rglob('cameo-ai-matches.jsonl'))
 verify(len(logs)==1 and sha(logs[0])==g['match_sha256'],'match drift')
 main=logs[0];d=main.parent;uid=g['uid'];matches=list(each(main));by={t['player']['seat']:t for t in matches}
 verify(len(by)==len(matches)==2 and all(x['game_uid']==uid and x['duration_ticks']==g['ticks'] and x['stats']['resources_spent']>0 for x in matches) and {x['player']['outcome']for x in matches}=={'won','lost'},'identity or outcome')
 verify(not list(d.glob('exception*.log')),'crash')
 debug=(d/'debug.log').read_text(encoding='utf-8-sig',errors='strict')
 io={n:list(map(int,v))for n,*v in re.findall(r'\[LOG-IO-CHANNEL\] writer=(\S+) produced=(\d+) accepted=(\d+) written=(\d+) failed=(\d+) dropped=(\d+)',debug)}
 sources={'match':g['match_sha256'],'debug':sha(d/'debug.log')};global_end=bool(re.search(r'\[LOG-IO-EVIDENCE\] complete=true .*final=1',debug))
 for k in ['AiMatchLogWriterDev','AiPlacementLogWriterDev','AiEngagementLogWriterDev','unit-queue','insurance']:
  x=io.get(k,[])
  verify(len(x)==5 and x[0]==x[1]==x[2] and x[3:]==[0,0],('I/O',k,x))
 def iterlog(key):
  files=list(d.glob('cameo-ai-'+key+'*.jsonl'));verify(len(files)==1,key)
  sources[key]=sha(files[0])
  for x in each(files[0]):
   verify(x['game_uid']==uid,('misidentified',key))
   yield x
 queue=co.defaultdict(list);placed=co.defaultdict(list);contact=co.defaultdict(list);loss=co.defaultdict(co.Counter);ins={};seeds=set();p=co.defaultdict(set)
 descriptors=list(base.glob('variants/**/map.yaml'));copies=list(base.glob('games/**/map.yaml'))
 verify(len(descriptors)==len(copies)==1 and sha(descriptors[0])==sha(copies[0]),'generated vs running map')
 sources['map']=sha(descriptors[0]);mp=descriptors[0].read_text(encoding='utf-8-sig')
 initial=co.Counter();seathome={v['player']['home']:seat for seat,v in by.items()}
 verify(len(seathome)==2 and all(seathome),'player start locations')
 starts=re.findall(r'(?m)^\t(Multi[01])_(base|u\d+): (\S+)\n\t\tOwner: (Multi[01])\n\t\tLocation: ([0-9]+,[0-9]+)',mp)
 verify(len(starts)==len(re.findall(r'(?m)^\t\tOwner: Multi[01]$',mp)) and sum(unit=='base'for _,unit,*_ in starts)==2,'pre-placed count or base')
 which={name:seathome[xy] for name,unit,actor,owner,xy in starts if unit=='base'}
 verify(set(which.values())==set(by),'home')
 for name,seat in which.items():
  player=re.search(r'(?m)^\tPlayerReference@'+name+r':\n((?:\t\t[^\n]*\n)+)',mp).group(1)
  verify('\t\tFaction: '+by[seat]['player']['faction'] in player.splitlines(),'owner mapping')
 for name,unit,actor,owner,xy in starts:
  verify(name==owner,'mixed initial owner'); initial[which[owner],actor.lower()]+=1
 for x in iterlog('unit-queue-'):
  verify(x['seat']in by,'seat')
  queue[x['seat'],x['type'].lower(),x['kind']].append(x['tick'])
 for x in iterlog('placements'):
  if x['kind']!='placement':continue
  verify(x['seat']in by and by[x['seat']]['player']['faction']==x['faction'],'placement owner')
  placed[x['seat'],x['actor'].lower()].append(x['placed_tick']);seeds.add(x['seed'])
 replays=list(base.rglob('*.orarep'));verify(len(replays)==1,'replay')
 payload=replays[0].read_bytes();sources['replay']=sha(replays[0])
 rng=re.findall(rb'\bRandomSeed:\s*(-?\d+)\s',payload);verify(len(rng)>=2 and len(set(rng))==1 and uid.encode() in payload and matches[0]['map_uid'].encode()in payload and (not seeds or seeds=={int(rng[0])}),'seed')
 for x in iterlog('engagements'):
  if x['record']!='engagement':continue
  verify(x['seat']in by,'engagement side');enemy=next(y for y in by if y!=x['seat'])
  for moment in ['start','end']:
   q=((x.get('truth')or{}).get(moment)or{})
   for kind,who in ((q.get('composition') or{}).get('units') or{}).items():
    if who>0:contact[enemy,kind.lower()].append((q['tick'],x['record_id'],int(who)))
 for x in iterlog('insurance-'):
  if x['kind']=='end':
   verify(x['slot']not in ins and x['complete'],'insurance end');ins[x['slot']]=x
 verify(len(ins)==2,'insurance entries')
 for seat,t in by.items():
  enemy=next(y for y in by if y!=seat)
  for x in t['arsenal']:
   for ident,value in (x.get('killed_by_victim') or{}).items():
    if value>0:loss[enemy,ident.lower()][x['type'].lower()]+=value
 subjects=[];economy=[];progress=[]
 for seat,v in by.items():
  side=v['player'];fac=side['faction'];enemy=next(y for y in by if y!=seat);other=by[enemy]['player']['faction']
  stats=v['stats'];iw=ins[int(seat.split('_')[1])-1]
  verify(iw['faction']==fac and iw['income']==stats['resources_earned'] and iw['difficulty']==side['bot_type'],'insurance mismatch')
  for ident in sorted({k for a,k,c in queue if a==seat} | {k for a,k in placed if a==seat}):
   q=queue[seat,ident,'queued'];r=queue[seat,ident,'ready'];loc=placed[seat,ident]
   progress.append(dict(uid=uid,seat=seat,faction=fac,actor=ident,first_queued=min(q,default=''),first_ready=min(r,default=''),queued_events=len(q),ready_events=len(r),first_placed=min(loc,default=''),placed=len(loc)))
  economy.append(dict(uid=uid,map=g['map'],seed=int(rng[0]),seat=seat,faction=fac,opponent=other,profile=side['bot_type'],spawn=side['spawn'],home=side['home'],handicap=side['handicap'],outcome=side['outcome'],ticks=g['ticks'],income=iw['income'],insurance=iw['cumulative'],insurance_pct=round(100*iw['income_share'],3) if iw.get('income_share')is not None else '',spent=stats['resources_spent'],global_final=global_end))
  for x in v['arsenal']:
   if not x['created']:continue
   ident=x['type'].lower();ar=roster.get(ident)or{};scope=ar.get('unit_count_scope','nonqueue')
   q=queue[seat,ident,'queued'];r=queue[seat,ident,'ready'];loc=placed[seat,ident];eng=contact[seat,ident]
   kills=co.Counter({k.lower():val for k,val in (x.get('killed_by_victim')or{}).items()if val>0})
   combat=sum(n for k,n in kills.items() if (roster.get(k)or{}).get('unit_count_scope')=='primary_combat')
   recorded=initial[seat,ident];first=min(r,default=None);subsequent=[(t,number)for t,rid,number in eng if first!=None and t>=first]
   after=min((t for t,n in subsequent),default='');excess=min((t for t,n in subsequent if n>recorded),default='')
   pre_events=len({rid for t,rid,n in eng if first is None or t<first})
   subjects.append(dict(uid=uid,home=side['home'],map_start_count=recorded,before_ready_engagements=pre_events,first_contact_after_ready=after,max_seen_after_ready=max((n for t,n in subsequent),default=0),earliest_above_start_count=excess,map=g['map'],seat=seat,faction=fac,opponent=other,actor=ident,scope=scope,seat_matches_roster=fac in ar.get('factions','').split('|'),producer_matches_roster=fac in ar.get('producer_factions','').split('|'),created=x['created'],lost=x['lost'],kill_credit=x['killed_value'],combat_kill_credit=combat,opponents_credited=json.dumps(dict(kills.most_common()),separators=(',',':')),credited_attackers=json.dumps(dict(loss[seat,ident].most_common()),separators=(',',':')),first_queued=min(q,default=''),first_ready=min(r,default=''),ready_events=len(r),first_placed=min(loc,default=''),opposing_engagements=len({k for t,k,n in eng}),first_opposing_contact=min((t for t,k,n in eng),default=''),outcome=side['outcome'],bot_insurance=iw['cumulative']))
 return subjects,economy,progress,dict(sources=sources,source_path=g['path'],uid=uid,seed=int(rng[0]),io=io,limits=g['limits'],global_final=global_end)
def main(src,tag):
 for token in (src,tag):verify(re.fullmatch(r'[a-zA-Z0-9_-]+',token),'name')
 base=HERE/src;out=HERE/tag;verify(not out.exists(),'tag exists')
 roster={r['actor_id']:r for r in rows(EV/'combat-coverage/actors.csv')};gs=[q for q in obj(base/'games.json')if q['classification']=='decisive']
 rejected=[];actors=[];economy=[];progress=[];receipts=[]
 for g in gs:
  try:a,b,c,d=one(g,base,roster)
  except Exception as e:
   rejected.append([g['uid'],g['teams'],str(e)]);continue
  actors+=a;economy+=b;progress+=c;receipts.append(d)
 out.mkdir()
 for k,ls in [('actors',actors),('sides',economy),('events',progress)]:csvout(out/(k+'.csv'),ls)
 ids=lambda r:len({x['actor']for x in r})
 fighter=[x for x in actors if x['scope']=='primary_combat']
 used=[x for x in fighter if x['first_queued']!=''and x['first_ready']!='' and x['first_queued']<=x['first_ready']]
 mixed=[x for x in used if x['opposing_engagements'] or x['combat_kill_credit']or x['credited_attackers']!='{}']
 eligible=[x for x in mixed if x['seat_matches_roster'] and x['producer_matches_roster']]
 foreign=[x for x in mixed if not x['seat_matches_roster'] or not x['producer_matches_roster']]
 sets=co.defaultdict(set);uids=co.defaultdict(set)
 for a in eligible:sets[a['actor']].add(a['opponent']);uids[a['actor']].add(a['uid'])
 csvout(out/'foreign.csv',foreign)
 bonuses=[s['insurance_pct']for s in economy if s['insurance_pct']!='']
 summary=dict(accepted_games=len(receipts),sides=len(economy),factions=len({x['faction']for x in economy}),maps=len({x['map']for x in economy}),created=ids(fighter),also_queued_and_ready=ids(used),also_combat_signal=ids(mixed),roster_seat_and_producer=ids(eligible),foreign_or_unconfirmed_rows=len(foreign),at_least_2_games=sum(len(v)>=2 for v in uids.values()),distinct_opponents_at_least_2=sum(len(v)>=2 and len(uids[k])>=2 for k,v in sets.items()),subsidized=len([a for a in economy if a['insurance']>0]),insurance_pct_min_median_max=[min(bonuses),statistics.median(bonuses),max(bonuses)]if bonuses else [],held=len(rejected))
 ordered=[x for x in eligible if x['first_contact_after_ready']!='']
 expanded=[x for x in ordered if x['earliest_above_start_count']!='']
 def multiset(seq):
  ids=co.defaultdict(set);matches=co.defaultdict(set)
  for x in seq:
   ids[x['actor']].add(x['opponent']);matches[x['actor']].add(x['uid'])
  return sum(len(v)>=2 and len(matches[k])>=2 for k,v in ids.items())
 summary.update(ordered_appearance=ids(ordered),post_ready_more_than_starters=ids(expanded),two_opponents_ordered=multiset(ordered),two_opponents_above_starters=multiset(expanded),earlier_than_ready=sum(x['before_ready_engagements']>0 for x in eligible))
 limits='Directly assigned starter counts only. Exceeding that count after a queue-ready tick is a stronger signal of reinforcements. It cannot distinguish a purchase from a transformation, capture or gift, and player contact need not mean that actor fought. Ordinary complete games with channel checks. Count coverage signals once per actor. Recorded credited value describes game statistics, not damage or causes. Queued and ready events do not identify individual purchases. Opposing contacts are from two-player truth compositions. Separate roster/producer tests exclude cross-faction acquisitions from matching-seat and multi-opponent claims. Bot insurance ratios use engine earned income. Incomplete global telemetry remains flagged. This report does not approve balance, matchups, prices or human affordability.'
 with (out/'match-index.json').open('x')as f:json.dump(dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),source=sha(base/'games.json'),method=sha(Path(__file__)),summary=summary,rejected=rejected,proof=receipts,files={x.name:sha(x)for x in out.glob('*.csv')},limits=limits),f,indent=2)
 print(summary);print(rejected[:2])
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('src');ap.add_argument('tag');main(**vars(ap.parse_args()))
