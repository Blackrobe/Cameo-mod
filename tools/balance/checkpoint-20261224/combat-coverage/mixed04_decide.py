from cross_receipts import *
p=D/'mixed-proof-04';q=D/'combined-04'
proof=jload(p/'proof.json');assert proof['outcome_match']==16 and proof['first_difference']==5
for side in ['ai','human']:
 for k,sha in proof[side]['files'].items():assert lp.hashfile(D.parent/k)==sha
for k,sha in proof['outputs'].items():assert lp.hashfile(p/k)==sha
cases=readcsv(p/'cases.csv');groups=readcsv(p/'groups.csv')
ids=['scrin_buzzers','scrin_seeker','scrin_devourer_tank']
src=f/'routes1223/appearances.csv';rows=[x for x in readcsv(src)if x['ordered']=='1'and x['own']=='1' and x['id']in ids]
strict(p/'occurrence.csv',encode(rows))
res=[]
for mode in ['ai','human']:
 for package,profile in sorted(set((x['package'],x['profile'])for x in cases if x['mode']==mode)):
  xs=[x for x in cases if (x['mode'],x['package'],x['profile'])==(mode,package,profile)]
  assert len(xs)==4
  for n in ids:
   ys=[y for y in groups if y['mode']==mode and y['actor_id']==n and y['package']==package and y['profile']==profile]
   if not ys:continue
   assert len(ys)==4
   res.append(dict(stance=mode,package=package,profile=profile,unit=n,team_wins=sum(v['winner']=='A' for v in xs),team_hp_floor=min(float(v['weighted_a']) for v in xs),unit_survived=sum(int(t['alive'])for t in ys),initial=sum(int(t['count'])for t in ys),unit_hp_floor=min(float(t['pct'])for t in ys),cost=xs[0]['a'],opposition=xs[0]['b']))
strict(p/'contribution.csv',encode(res))
paths=[p/i for i in ['proof.json','occurrence.csv','contribution.csv','units.csv','groups.csv','cases.csv']]+[q/'field.json',q/'readiness.csv',q/'purchases.csv',src,f/'routes1223/review-signals.csv',D/'base-1219/technical.csv']
notes=[
('Retain 120 as a close anti-infantry specialist. Unarmored 18k at speed 126 and reach 1.5 vs 120 TS rifles 16k Flak, 60 speed and reach 3.97.','16/16 primary. Floor 25.48% against GDI rifle. At 1800 vs Army launchers 1760, floor 96.727% versus 90.483% TS Nod rifle at same budget. Zero hits against Humvee. Five Buzzers cost 600. With dry Devourer, only 2 of 20 survive four Titan-line wins in either order treatment. Against Disc line 11/20 AI and 10/20 Defend mix survive.','Do not infer individual kill credit or superior armor damage from team survival. Compare a different 600 infantry screen at identical tank composition and a screened anti-armor defense.'),
('Retain 650 as mobile Light hunter with AA. 65k Light, speed 112 and range 5 vs 400 Pitbull 27.5k Scout, speed 150 and range 6.23.','16/16 main including 4/4 Orca at 3250 vs 3400, 0/4 TS Nod launcher, loses to Reaper. At 1900 with Buzzers wins all four vs 1930 Disc screen, all eight Seekers alive in each treatment. Against 1860 Titan screen 1/4 both, no AI Seekers survive. Round 8 last AI Seeker lost 726, Titan lost 734, three Buzzers remain. No final-shot attribution. Three Seekers lose all four vs two Titans.','Check detector, real air sortie, amphibious access and screened armor. No buff from losses against heavy tanks.'),
('Retain 1250 for dry anti-armor. 126k Heavy, 60 speed and 7 range vs 1000 Abrams 120k Heavy, 80 speed and 5.54 range. Nerve required.','12/12 armor, minimum 38.459%, 0/8 launchers. With Buzzers 1850 beats 1860 Titan formation and 1930 Disc formation all eight in each stance. Every Devourer survives with at least 79.91% HP. Against Titan plus Disc alone wins 2/4, versus two Titans with Seeker 4/4. A 1900 Devourer/Seeker group splits 2/4 against screened Titan.','Investigate screen overmatch before broad clearance. Unchanged Recon pressure remains open. Hold crystal boost separate. Test credible launcher screen, then repeat same owners and formation with matched anti-infantry escort.')]
for n,(scope,reason,risk) in zip(ids,notes):
 z=[v for v in rows if v['id']==n];assert len(z)==9 and len(set(v['uid']for v in z))==8
 field=f"Nine subsidized own seats in eight games across two maps and four opponents including mirror. Created {sum(int(x['created'])for x in z)}, lost {sum(int(x['lost'])for x in z)}. These are aggregate counts, not paid-only totals, baseline modifiers or unit trades."
 add(n,4,dict(field_recommendation=scope,field_scope=field,phase_review='mixed04_scoped_retain',field_gate_risk=risk,field_gate='mixed-proof-04/proof.json',blocker=risk,risks=risk,retest=risk,mixed_result=reason,price_basis=scope+' '+reason),paths)
 print(n,field)
strict(p/'recommendations.json',jsonb(dict(notes=dict(zip(ids,notes)),limit='Different compositions and HP denominators. The human test changes stances on AI seats, not actual human play. No pure-screen comparison. First drift round 5. No owner acceptance.',proof=lp.hashfile(p/'proof.json'))))
