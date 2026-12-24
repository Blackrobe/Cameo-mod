import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}
q1200=F/'routes1200'
rev={x['id']:x for x in read(q1200/'review-signals.csv')}
obs=read(q1200/'appearances.csv')
def im(k):return json.loads((F/'rules-reader'/(k+'.json')).read_bytes())
ds={r['actor_id']:r for r in read('decisions.csv')};cc={r['id']:r for r in read(F/'crosswalk1400/combat.csv')}
allq=read(F/'crosswalk1400/questions.csv')
done={r['id']for r in read('grouped-w3-12-20.csv')}
ear=collections.defaultdict(list)
for r in allq:
 n=r['who']
 if n not in done and cc[n]['status'] in ('open','role'):ear[n].append(r)
ns=list(ear)
ver={}
def m(ids,job,v,note):
 for i in ids:ver[ns[i]]=job,v,note
R='retain role';P='retain base price';O='open';C='change indicated'
m([0,1],'cyborg',P,'Previously recommended on corrected acquisition. Paired 0018 plus #37-40, see verdicts-1415. No additional count.')
m([2,9,11,58,59],'tank',O,'Do not require rifle superiority. Scout pressure inverted in stock. Judge residual tank delivery on corrected scout dependency first.')
m([3,8,10,16,45],'launcher AA',R,'Orca Fighter clear, rifle counter holds. Titan unreliable. AA only. No price parity with dual performers.')
m([4,14,18],'launcher',C,'200 troop dominates more expensive launcher line and still clears armor and air. Keep rifle weakness. Review common damage delivery without touching other houses.')
m([5],'line',O,'Strong rocket suppression. Attack Buggy victory contradicts normal scout counter. Need credible counter evidence.')
m([6,36,39,40,41,42],'line',R,'Both launcher jobs hold and Gun Walker stops line. Scout inversion under intervention. Do not approve current vehicle pressure or price.')
m([34,35],'line',C,'Rifle pressure exceeds intended scout exposure. Keep anti-infantry. No requirement for a universal Heavy cut.')
m([7,17],'launcher',R,'Thin worst armor margin. Retain limited role, hold price due to adverse start. Include joint02 and reverse Koda evidence.')
m([12,30,56,57],'escort',C,'Line clearance fails. Slow passive delivery confirmed independently. Keep pricing open. Do not transfer Wolverine treatment to siblings.')
m([13],'launcher',R,'Defend evidence only. Compare same 4800/4750 Titan and 4200/4400 fighter to same-price Bazooka. Shorter effective reach and weaker floors warrant holding price.')
m([15],'specialist',P,'420 vs Bazooka 440 buys 20k None speed 40 vs 30k Flak speed 50. Titan floor 65.014 and fighter above 93 vs 57.736 and 85.744, both lose to TS rifles. Conscription gate. No individual one-shot claim.')
m([19],'launcher',R,'Defend Titan and Asian peer wins. TS rifle stops it. AA absent. Ground role only.')
m([20],'launcher',O,'Titan unreliable. Keep proposed HP change held for replacement tier inversion.')
m([21],'siege',O,'Titan success, rifle counter, plant injured but not cleared. Do not convert objective timeout to victory.')
m(range(22,30),'close assault',O,'Rifle contact failed. Battle group result cannot substitute for infantry role. Separate pursuit or failure to fire from low damage.')
m([31,32,33,52,53,54],'scout',C,'Anti-armor overperformance vs Battle Tank alongside line losses. Keep AA branches separate. Only Technical and Attack Buggy have paired joint02 split evidence.')
m([37,38],'melee',P,'Retain matched 600/120k Heavy speed 56. Matched costs across swords and axes vs TS rifles, Grunts and Tankbuster throughout paired arms. Both lose Dragunov and Battle. Wolverine weak independently. Use 2000-tick result only. Shared class power remains watch.')
m([43],'launcher',R,'Chamber observed in 08361/35a13. Three armor sweeps but Japan peer defeat. Do not attribute to chamber availability.')
m([44],'launcher',R,'Reliable dual launcher. Same price as Laser with stronger Titan and AA floors. Check sibling advantage before pricing.')
m([46,68],'launcher',R,'Battle Tank and fighter jobs clear, TS rifle stops it. Titan loss limits armor consistency. No price clearance.')
m([47],'launcher',P,'350 between TS Nod 300 and Army 440. Titan 48.79 vs 18.84 and 57.736, fighter near 90. Both rifle counters reliable. Asian launcher peer defeat is no disproof of vehicle role. Exclude Vril.')
m([48,49],'scout AA',R,'Both clear Orca Fighter and fail Titan. Army beats Recon. No broad anti-vehicle price clearance.')
m([50],'missile AA',R,'Two air sweeps, two rocket counters. Recon inconsistency limits light-vehicle claim. No direct tank inference.')
m([51],'heavy escort',R,'TS infantry and aircraft clear. Minigunner reversal and Raider loss. Hold price on ground inconsistency.')
m([55,60,62,64],'anti-launcher',R,'Launcher sweep. Rifle line failure limits broad job. Wolverine is a weak positive where present.')
m([61,63],'anti-infantry',R,'Bazooka sweep and TS line majority. Gun Walker holds. Reliable specialist margin not met.')
m([65,66,67],'frontline',O,'Wolverine alone unreliable benchmark. No full Light sweep. Exclude Javelin timeouts.')
m([69],'launcher',R,'Battle, Titan and air cleared. Titan floor below 5%. Exclude prequeue grants from paid case.')
m([70],'anti-air',R,'Orca held but armor victory and infantry losses invert stated ground profile. No generalist clearance.')
m([71],'assault',O,'Battle victory and air defeat align. Rifle losses and missing building objective block assault judgment.')
m([72],'flame counterpart',O,'GDI close loss and Army rocket adverse loss. Preserve rocket counter. Assess structure and repair separately.')
m([73],'elite anti-air',R,'Fighter clear. Heavy wins contradict weakness while rifles beat it. Hold combined price.')
m([74],'anti-infantry',O,'Wolverine alone fails to prove role. Check Grunt and rifle delivery.')
m([75],'frontline',R,'Buggy and Wolverine clear. Humvee split and one rocket reversal leave price unresolved.')
assert len(ver)==len(ns)==76
out=read('grouped-w3-12-20.csv')
field=read(F/'field1400/actors.csv')
for n,(job,v,note)in ver.items():
 group=collections.defaultdict(list)
 for r in ear[n]:
  group[r['role']].append(f"{r['pack']} r{r['first']}-{r['last']} {r['against']} {r['orders']} {r['spend']}/{r['opposing']} W/L/T/M {r['won']}/{r['lost']}/{r['timed']}/{r['both']} margin% {r['least']}..{r['best']}")
 refs=[r['uid'][:8]for r in field if r['actor']==n and r['first_queued']and r['first_ready']and r['earliest_above_start_count']and int(r['first_queued'])<int(r['first_ready'])<int(r['earliest_above_start_count'])and r['seat_matches_roster'].lower() in ('1','true')]
 out.append(dict(group=job,id=n,price=mt[n]['cost'],recommendation=v,reason=note,declared=cc[n]['description'],gate=cc[n]['gate'],objectives=' | '.join(group.pop('intended',[])),counters=' | '.join(group.pop('counter',[])),comparison=' | '.join(z for a in group.values()for z in a),reverse=' | '.join(r['pack']+' '+r['who']+' W'+r['won']for r in allq if r['against']==n),field_access_only='|'.join(refs),source='foreman/crosswalk1400/questions.csv | foreman/field1400/actors.csv'))
assert len(set(r['id']for r in out))==len(out)
with open('grouped-1425.csv','x',encoding='utf-8',newline='')as h:
 w=csv.DictWriter(h,fieldnames=out[0]);w.writeheader();w.writerows(sorted(out,key=lambda x:(x['group'],x['id'])))
print(collections.Counter(x['recommendation']for x in out))
