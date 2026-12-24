"""Pure data for the assigned composition driver. Same stock positions, budgets and order. No runner."""
from wave3 import *
folder=D/'combined-01';dest=D/'combined-01-human'
def execute():
 source=jload(folder/'adapter.json')
 for p,v in source['files'].items():assert lp.hashfile(folder/p)==v
 cases=jload(folder/'teams.json')['cases'][:12]
 assert len(cases)==12 and all(c['package']=='asianalliance' and c['round']==i for i,c in enumerate(cases,1))
 assert Counter(c['profile']for c in cases)=={'ordinary-armor':4,'ordinary-screen':4,'ordinary-td':4}
 orders=[];ym=set()
 for c in cases:
  assert c['cap_ticks']==1750
  for side,op in [('a','b'),('b','a')]:
   team=c[side];goal=c[op][0]['x']
   for j,t in enumerate(team,1):
    n=t['id'];v=attrs(n)
    assert v['human']=='Defend' and v['ai']=='AttackAnything'
    assert int(A[n]['Health']['HP'])==t['hp']and price(n)==t['cost']
    assert c['owner_'+side]in fits(n)
    ym.add(n)
    orders.append(dict(round=c['round'],profile=c['profile'],side=side.upper(),index=j,actor_id=n,owner=c['owner_'+side],hp=t['hp'],cost=t['cost'],native_ai=v['ai'],staged='HoldFire',ai_control=v['ai'],human_order=v['human'],attack_move_x=goal,attack_move_y=48,source=r[n]['source']))
 assert ym=={U,AM,T,L,GT,GL}
 refs=readcsv(folder/'formation.csv')
 assert all((e['actor_id'],e['side'],e['round'],e['index'])==(f['id'],f['side'],int(f['round']),int(f['index'])) for e,f in zip(orders,[v for v in refs if int(v['round'])<=12],strict=True))
 dest.mkdir(exist_ok=True)
 strict(dest/'teams.json',jsonb(dict(version=1,cases=cases)))
 strict(dest/'orders.csv',encode(orders))
 strict(dest/'acceptance.csv',encode([v for v in readcsv(folder/'acceptance.csv')if int(v['round'])<=12]))
 strict(dest/'plan.json',jsonb(dict(control='Use first 12 combined-01 cases. Same active rules, slots, map, seed, positions, applied orders, owner assignments and time limit in both runs. Preserve complete owner roster from control if truncating changes map player order. If necessary run identical 12-round control and treatment.',control_source=lp.hashfile(folder/'teams.json'),data={k:lp.hashfile(dest/k)for k in ['teams.json','orders.csv','acceptance.csv']},units=len(orders),cases=12,treatment='Validate native AttackAnything for both artificial map owners. HoldFire while placing. Assert health. At release assign Defend to both sides and verify getters. One attack-move to the opposing front center as in the stock AI arm. This simulates the default stance only, never manual micro.',sample='Compare armor-heavy and screen-heavy variants against identical five Tank Killers + six Militia. Identify enemy armor remaining, rocket losses, survivor HP and cost-weighted fraction by role and time. Keep right/left and direct/adverse separate. The TD target is a different composition, not a second controlled axis.',risk='Any uncleared room, incorrect owners, HP mismatch, missing indexed deaths or end survivors, silent no-contact, or cap mismatch blocks a decision. Treat a live timeout as unresolved. Check the first drift. Shared RNG past drift prevents attributing a later individual difference to stance. A role reversal, collapse or material loss of armor contact needs an isolated opening. No human-play or full-game claim.')))
 print('human orders',len(orders),lp.hashfile(dest/'teams.json'))
if __name__=='__main__':
 from collections import Counter
 AM='asianalliance_militia'
 execute()
