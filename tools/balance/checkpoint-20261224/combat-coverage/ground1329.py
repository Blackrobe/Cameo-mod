from cross_receipts import *
for n,packs,claim,reason,risk in [
 ('ra1_soviets_heavytank',('08','12'),'Ground vehicle suppression, specifically scouts and lighter armor.','16/16 vs Wolverine, Light Tank, Humvee and Buggy with minimum 33.141% margin. 8/8 vs Harkonnen Combat Tank and Titan MkII. 0/16 vs Disintegrator, Rocketeer, Army Bazooka and TS Nod Rocket Infantry with minimum 34.716% enemy margin.','1 win and 1 timeout vs Battle Tank in 12. Javelin three timeouts, TD rocket leak previously. Test infantry screen, air and Hammer replacement. Do not use inferred anti-infantry label.'),
 ('harkonnen_sardaukar',('07','12'),'Ground anti-vehicle only, including both TD tank classes.','24/24 vs six vehicle opponents at minimum 56.549% margin, 0/8 vs TD GDI and Nod minigunners at least 41.369% enemy margin. Beats both launcher peers 8/8.','4/4 against TS GDI Light Infantry and four TKM rifle timeouts. Check price premium, ranks, AA and anti-line exposure. Require current typed death fix.')]:
 paths=[];rows=[];versions=[]
 for i in packs:
  p=f/('w3-'+i);pr=jload(p/'proof.json')
  for k in ('pairs','rounds'):assert lp.hashfile(p/(k+'.csv'))==pr[k]
  paths.extend(p/x for x in ['proof.json','pairs.csv','rounds.csv'])
  versions.append(pr['rules'])
  rows.extend(x for x in readcsv(p/'pairs.csv')if x['subject']==n)
 assert len(rows)==12 and all(sum(int(x[t])for t in ('won','lost','timeout','mutual'))==4 and 20*abs(int(x['spend'])-int(x['enemy_spend']))<=min(int(x['spend']),int(x['enemy_spend'])) for x in rows)
 src=f/'routes1312/appearances.csv';paths.append(src)
 z,=[v for v in readcsv(src)if v['id']==n]
 data=dict(decision='retain',stage='ground_role_only',technical_scope=claim,reason=reason,risks=risk,blocker=risk,retest=risk,scope_verification='native_verified',integration='unchanged_base',price_status='provisional',price_basis='Near-equal spend comparison only. No clearance until off-role and access risks addressed.',case_count=48,comparison_cases=0,summary_group='|'.join('w3-'+x for x in packs),validated_revision='|'.join(versions),measured='|'.join(x['target']+' W/L/T '+x['won']+'/'+x['lost']+'/'+x['timeout'] for x in rows),field_scope=f"One recorded vs {z['opponent']} {z['uid']}. Made/lost {z['created']}/{z['lost']} combat credit {z['combat_credit']}. No causal claim.")
 for role,label,k in [('intended','primary','intended'),('counter','counter','counters'),('peer','peer','peers')]:
  ns=[x['target']for x in rows if x['role']==role];data[label+'_cases']=len(ns)*4;data['tested_'+k]='|'.join(ns)
 add(n,1,data,paths)
