"""One matched stationary-distance comparison. All units are actual native IDs. Never certify job or price from the passive arm."""
from wave3 import *
import hashlib
def main():
 folder=D/'escort-delivery-01';folder.mkdir(exist_ok=True)
 lines=(GL,TL);wv='ts_gdi_wolverine'
 escorts=[wv,gun,'ts_gdi_wolverinemkii','cabal_laserspider','ra1_soviets_gatlingtank','tkm_technical','tkm_quadtruck']
 pairs=[];modes=[];hist=[]
 for n in escorts:
  for b in lines:
   prev=[]
   for trial in (3,4,5):
    path=G/f'wave3-{trial:02}-orders/rounds.csv'
    for x in readcsv(path):
     if {x['actor_id'],x['opponent']}=={n,b} and x['gap']=='4':
      assert x['subject_stance']==x['opponent_stance']=='AttackAnything'
      prev.append((path,x))
   assert len(prev)==2 and set(int(x['orientation'])for path,x in prev)=={1,-1}
   assert attrs(n)['ai']==attrs(b)['ai']=='AttackAnything'and lock(n,b)and lock(b,n)
   assert n not in ban and b not in ban
   c=matchrow(n,b,'intended','Paired delivery. Same real rifle type and count, reversible firing condition. No role or price disposition.','both_ai','escort-delivery')
   for path,x in prev:
    fwd=x['actor_id']==n
    def team(k):return int(x[k])if fwd else int(x['enemy_'+k])
    q=team('count');r0=int(x['enemy_count']if fwd else x['count'])
    assert (q,r0)==(int(c['subject_count']),int(c['opponent_count'])),(n,b,q,r0,c)
    hist.append(dict(actor_id=n,opponent=b,source=path.relative_to(D).as_posix(),sha256=lp.hashfile(path),old_round=x['round'],old_seed=x['seed'],old_firing_side='A'if fwd else'B',old_orientation=x['orientation'],subject_count=q,opponent_count=r0,spend=q*price(n),enemy_spend=r0*price(b),old_remaining_escort_pct=x['hp_pct']if fwd else x['enemy_hp_pct'],old_remaining_line_pct=x['enemy_hp_pct']if fwd else x['hp_pct'],old_ticks=x['ticks']))
   for role,mode,stance in [('intended','both_ai','AttackAnything'),('peer','passive_delivery','HoldFire')]:
    z=dict(c,case=mode,role=role)
    if stance=='HoldFire':z['prediction']='Transport key peer identifies the same real rifle in HoldFire only. Delivery diagnostic with identical orders. No independent opponent, peer, role, price or field credit.'
    pairs.append(z)
    modes.append(dict(actor_id=n,opponent=b,role=role,case=mode,subject_stance='AttackAnything',opponent_stance=stance,baseline='matched_active_same_pack',rounds=','.join(x['round']for path,x in prev),control_sha256=lp.hashfile(prev[0][0]),control_seed=prev[0][1]['seed'],subject_spend=z['subject_spend'],opponent_spend=z['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
 assert len(hist)==len(modes)==len(pairs)==28
 casefile(folder,pairs)
 strict(folder/'stances.csv',encode(modes));strict(folder/'history.csv',encode(hist))
 strict(folder/'order.json',jsonb(dict(files={f:lp.hashfile(folder/f)for f in ['pairs.csv','stances.csv','ids.txt','history.csv']},rounds=56,gap=[4],orientation=[1,-1],cap_ticks=1250,stance='Verify native AttackAnything with getter on every actor. Stage under HoldFire. At release apply the stance CSV and verify all getters. Both sides use the existing single attack-move in both conditions. A HoldFire line can move. No artificial dummy or weapon patch.',transport='Only role intended is the firing control, peer labels the exact same opponent held passive for a second condition in the existing three-part case key. No peer or independent role credit. Filter gap 4 only before the final pack hash. Preserve true per-unit owners and mirrored formations. Controls are also linked to historical four-cell starts.',reject='Reject passive controls on any return damage, unaudited stance, delayed pre-order hit, wrong owner or state leak. Require first and last damage, elapsed ticks, survivors, positions, HP and full cleanup. Validate true target availability before interpreting a miss. Timeouts, move-through or loss of contact are not measured pressure.',question='If same escorts remove the same rifle count rapidly under passive orders but collapse on first return, inspect rifle armor interactions first. A long pass even without return fire points to fire rate, target selection, under-delivery or weapon. W3-04 or W3-05 outcomes are a separate baseline, not a matched seed. Report endpoint, per-price throughput and projectile or range gaps separately.')))
 print(lp.hashfile(folder/'order.json'))
if __name__=='__main__':main()
