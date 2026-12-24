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
packs={i:read(F/f'w3-{i:02}/pairs.csv')for i in [8]+list(range(12,21))}
ns=list(dict.fromkeys(r['subject']for i,rows in packs.items() if i>=12 for r in rows))
ver={}
def m(ids,job,v,note):
 for i in ids:ver[ns[i]]=job,v,note
R='retain role';P='retain base price';O='open';C='change indicated'
m([0,1,6,7],'dual launcher',O,'No reliable armor sweep. Check delivery vs moving targets. Ground cannot settle air utility.')
m([2],'frontline',P,'1450 buys 172k Heavy speed 66 vs Heavy Koda 1100/95k/58. Light Tank floor 37.335 vs Koda 3 wins, both clear Wolverine. Shorter reach 5.071 vs 5.859. Six vehicle sweeps and four launcher defeats. Battle Tank 1W2L1T limits peer claim. Exclude Hammer.')
m([3],'heavy launcher',R,'Vehicle strength holds. TS rifle and five reverse infantry victories despite declared weakness. GDI rifles stop it. Resolve Heavy exposure and AA before price.')
m([4],'frontline',R,'Buggy, Wolverine and Tiger sweeps. Improved Battle result vs Koda. Humvee and Light losses leave inconsistent upgrade value.')
m([5],'frontline',R,'Titan and Buggy sweeps. Both launchers stop it. Humvee split and Battle 1/4 limit broad claim.')
m([8],'mobile armor hunter',O,'Mongoose sweep near zero floor. Koda split. Verify value of disengagement.')
m([9],'melee',R,'TS rifles and two launcher sweeps. GDI rifle and Berserker losses. Humvee sweep raises vehicle leakage concern.')
m([10,18,34],'anti-infantry',C,'Zero wins. Prioritize contact and damage delivery before changing stats. No price inference.')
m([11,13,14],'frontline',O,'Only clears struggling Wolverine. Check actual hits into Light Tank before pricing.')
m([12],'frontline',O,'Clears cheap tank peer but loses Light and most Battle starts. Verify tank armor pressure.')
m([15],'frontline',O,'Light split, Battle defeat. TD rocket sweep contradicts TS rocket losses.')
m([16],'tank destroyer',R,'Battle and reverse Army Tank sweeps. Both launcher counters hold. Thin Battle floor and Light loss prevent decisive pricing.')
m([17,20],'anti-infantry',O,'Bazooka swept but line infantry inconsistent. Compare effective time firing vs rifles.')
m([19],'line',O,'Bazooka success, both rifle defeats, Battle Tank sweep. Investigate vehicle inversion.')
m([21,22],'line',R,'Same 150 price and common TS rifle and Bazooka sweeps. Minigunner and Walker defeats. Battle Tank sweep above 84% blocks vehicle clearance.')
m([23,24],'scout',C,'No wins even against launchers. Check actual anti-infantry delivery beyond rifle exposure.')
m([25],'anti-launcher scout',R,'Two launcher sweeps, TS rifle 3/4. Light Tank sweep reverses predicted counter. Hold price.')
m([26,27],'anti-launcher scout',R,'Both launcher sweeps and Light Tank losses. Line rifle defeats prevent broad claim. Revisit only changed Scout exposures.')
m([28],'light armor',O,'Only beats Sandbike. Check effective impact on both declared jobs.')
m([29],'raider',R,'Rifles, launcher, sniper cleared. Humvee stops it. Retain infantry use. Moving harvester access is separate.')
m([30,33],'line',R,'TS rocket sweep and majority vs TS rifles. Minigunner stops it. Humvee and Wolverine fail to reliably counter.')
m([31,32],'line',O,'TS rocket success but unreliable vs rifles. Wolverine a weak benchmark.')
m([35,36],'heavy assault',P,'15000 common forces, both 12/12. Five Reapers trade 60k aggregate HP for one range over six Annihilators. Zone wins 7/8. Ground only.')
m([37],'mobile launcher',R,'Three armor sweeps and both rifle defeats. Titan floor 1.264 vs basic 21.601. No blink or AA valuation.')
m([38],'armor hunter',O,'Pursuit or cadence? No timeout credit.')
m([39,40],'armor hunter',O,'Neither clears Light or Battle. Check delivery before stats.')
m([41,43],'line',P,'Ground only. Marine 689 and Madcap 1003 buy 59.5 and 59.8 HP per credit at speeds 61 and 60. Both launcher floors within two points across types. Both vehicle counters reliable. No AA claim.')
m([42],'sniper',R,'Good vs both launchers but loses to Madcap and cheaper Heavy Sniper. Resolve reach vs lower mobility before pricing.')
m([44],'sniper',R,'Both launcher sweeps, both vehicle losses. Outperforms Allied sniper in reverse but loses to cheaper Flak and Gatling. Air utility separate.')
m([45],'anti-infantry',R,'Beats Marine, Flak and both launchers. Walker counters. Buggy sweep and 36k HP vs Flak 10k at near-price raise dominance concern.')
m([46],'anti-infantry',R,'Both launchers and Heavy Sniper cleared. Both vehicles stop it. Ground performance below Gatling at comparable spend. Primary AA remains separate.')
m([47],'mobile generalist',O,'Light and Predator wins alone cannot price teleport. Technical and rifle defeats restrict generalist claim.')
m([48],'generalist',O,'Light floor 1.338. Technical and infantry defeats. Evaluate paint contribution before a solo damage adjustment.')
m([49],'heavy infantry',R,'Light cleared plus reverse Zone wins against 7/8 Tripods. Technical, rifle and Disintegrator losses rule out universal superiority.')
m([50],'superheavy',R,'Clears three objectives and more expensive Mammoth. Disintegrator reliable, Bazooka partial. Resolve cheaper hull advantage vs GDI before price.')
m([51],'superheavy',C,'More expensive than Soviet hull with 95k less HP. Light split and reverse Soviet sweep. Check effective weapons and recovery before changing traits.')
m([52],'siege',O,'Light cleared, mixed vs MG and Technical. No building evidence here. Avoid inferring siege price from mobile fights.')
field=read(F/'field1400/actors.csv')
out=[]
assert set(ver)==set(ns)
for n,(job,v,note) in ver.items():
 data=collections.defaultdict(list)
 refs=[]
 for i,rows in packs.items():
  for r in rows:
   if r['subject']!=n:continue
   rid=r['rounds'].split('|')
   angles={z['subject_stance']+'/'+z['opponent_stance']for z in read(F/f'w3-{i:02}/rounds.csv')if z['round']in rid}
   refs.append(str(i).zfill(2))
   data[r['role']].append(f"{i}r{rid[0]}-{rid[-1]} {r['target']} {','.join(sorted(angles))} {r['spend']}/{r['enemy_spend']} W/L/T/M {r['won']}/{r['lost']}/{r['timeout']}/{r['mutual']} margin% {r['minimum_hp_margin']}..{r['max_hp_margin']}")
 extra=[r['pack']+' '+r['who']+' W'+r['won'] for r in read(F/'crosswalk1400/questions.csv') if r['against']==n]
 uids=[r['uid'][:8]for r in field if r['actor']==n and r['first_queued']and r['first_ready']and r['earliest_above_start_count']and int(r['first_queued'])<int(r['first_ready'])<int(r['earliest_above_start_count'])and r['seat_matches_roster'].lower() in ('1','true')]
 out.append(dict(group=job,id=n,price=mt[n]['cost'],recommendation=v,reason=note,declared=cc[n]['description'],gate=cc[n]['gate'],objectives=' | '.join(data.pop('intended',[])),counters=' | '.join(data.pop('counter',[])),comparison=' | '.join(z for a in data.values()for z in a),reverse=' | '.join(extra),field_access_only='|'.join(uids),source='foreman/w3-{'+','.join(sorted(set(refs)))+'}/{pairs,rounds}.csv | foreman/field1400/actors.csv | foreman/crosswalk1400/questions.csv'+(' | foreman/tripod-price/pairs.csv' if n.endswith('_tripod') else '')))
with open('grouped-w3-12-20.csv','x',encoding='utf-8',newline='')as h:
 w=csv.DictWriter(h,fieldnames=out[0]);w.writeheader();w.writerows(sorted(out,key=lambda x:(x['group'],x['id'])))
print(collections.Counter(x['recommendation'] for x in out),sum(bool(x['field_access_only'])for x in out))

