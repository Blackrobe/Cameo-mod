"""Finite contact response and counter challenges. No editing the live or frozen test rigs."""
from wave3 import *
from corrino_trial import ids
from price_second import R2,J
from stance_audit import attrs
name='corrino-extended-01'
out=D/name
grunt='wc2_orcs_grunt'
def trial():
 out.mkdir(exist_ok=True)
 rows=[];modes=[];probe=[]
 for n in ids:
  assert attrs(n)['ai']==attrs(n)['human']=='AttackAnything'
  for b,role,text in [(grunt,'peer','Matched conventional melee peer. Both controllers AttackAnything including the human peer.'),
                      (GT,'counter','Keep same 5400/5200 armor exposure. Extend timeout and inspect actual contact or missed pursuit.'),
                      (WL,'counter','Retest earlier unexpected result with the opposing Wolverine on its real AI default. Do not assume anti-personnel can pierce Heavy.'),
                      (R2,'counter','Doctrine-gated anti-materiel sniper can deliver a high alpha hit to Heavy infantry. Check impact, overkill, approach and casualties.'),
                      (J,'counter','Radar-gated railgun versus Heavy infantry. Stock beam and true attack response only, no charged plasma upgrade.'),
                      (L,'intended','Return to line-infantry objective with normal bot settings on both sides. Stock TS infantry are a named negative price pressure control.')]:
   assert lock(n,b)and lock(b,n)and attrs(b)['ai']=='AttackAnything'
   q=matchrow(n,b,role,text,'both_ai','extended-contact');assert q,(n,b)
   rows.append(q)
   modes.append(dict(actor_id=n,opponent=b,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',subject_human=attrs(n)['human'],opponent_human=attrs(b)['human'],subject_spend=q['subject_spend'],opponent_spend=q['opponent_spend'],max_ticks=2000,subject_gate=r[n]['prerequisites'],opponent_gate=r[b]['prerequisites']))
   if b in [grunt,GT,WL,L]:
    past=next(x for x in read_bundle('corrino-01-orders')if x['actor_id']==n and x['opponent']==b)
    assert (int(past['count']),int(past['enemy_count']))==(q['subject_count'],q['opponent_count'])
  for mode in ['natural','slow_grunt']:
   for direction in [1,-1]:
    probe.append(dict(actor_id=n,opponent=grunt,subject_count=1,opponent_count=1,subject_spend=600,opponent_spend=600,gap=4,orientation=direction,subject_stance='AttackAnything',opponent_stance='AttackAnything',treatment=mode,opponent_condition='wc2_cond_slow'if mode=='slow_grunt'else'',duration=300 if mode=='slow_grunt'else 0,cap=500,scope='Single-actor response only. Exclude from routine comparisons.'))
 assert len(rows)==12 and len(probe)==8
 assert price(grunt)==600 and field(A[grunt],'ExternalCondition@WC2SLOW','Condition')=='wc2_cond_slow'
 casefile(out,rows)
 strict(out/'stances.csv',encode(modes));strict(out/'response.csv',encode(probe))
 strict(out/'scope.json',jsonb(dict(files={k:lp.hashfile(out/k)for k in ['pairs.csv','stances.csv','ids.txt','response.csv']},rules_hash='37089fc4e67837f9',patch=lp.hashfile(D/'corrino-01/change.patch'),gameplay_cases=48,probe_cases=8,cap_ticks=2000,order='Both bot defaults. Freeze case, native getter, HP at start, first damage and loss, closest approach, ongoing damage at 1250 and final survivors. No human equivalence for human Defend controls. Two explicit contact response mechanisms, no combined price verdict.',other='Do not silently compare earlier 1250-tick Defend opponents with a changed order as a pure cap experiment. Treat final within-run extension only as evidence on 2000-tick profile.')))
 print([(x['opponent'],x['subject_spend'],x['opponent_spend'])for x in rows[:6]])
if __name__=='__main__':trial()
