from ledger import *
d=json.loads((D.parent/'harness/wave1-plan/plan.json').read_bytes())
recs=[r for y in d['batches']for r in y['records']if r['gap']==4 and r['orientation']==1 and r['role']!='control']
covered={r['actor_id']for r in recs}
waveD={n for n in eligible if arenas[n]=='direct'}
P={};Q={}
for a in A:
 for k,v in A[a].items():
  if not isinstance(v,dict):continue
  if 'Production'in k and 'Produces'in v:
   for pr in spl(v['Produces']):P.setdefault(pr,set()).add(a)
  if 'ProductionQueue'in k and 'Type'in v:
   for pr in spl(v['Type']):Q.setdefault(pr,set()).add(a)
O={k:set(v)|{'player'}for k,v in acq['options'].items()}
def pr(n):return set(spl(field(A[n],'Buildable','BuildAtProductionType')))or set(spl(field(A[n],'Buildable','Queue')))
def qset(n):return set(spl(field(A[n],'Buildable','Queue')))
def producers(n,f):return set().union(*(P.get(c,set())for c in pr(n)))&O[f]
def queues(n,f):return set().union(*(Q.get(c,set())for c in qset(n)))&O[f]
def fits(n):return {f for f in factions(n)if queues(n,f)and producers(n,f)}

def limit(n):return int(num(field(A[n],'Buildable','BuildLimit','0')))or 999
def capfail(r):return r['count']>limit(r['actor_id'])or r['enemy_count']>limit(r['opponent'])

labels=json.loads((D/'tooltips.json').read_bytes())['labels']
def desc(n):return labels[n]['description'].replace('\\n','\n')
def name(n):return labels[n]['name']
def info(n,p=115):
 return (n,jobs[n],price(n),name(n),desc(n).replace('\n',' ')[:p])
