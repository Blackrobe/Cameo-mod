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

special={
'cabal_rocketcyborg':'Retain 650 after acquisition repair. 2600 vs Battle Tanks floor 50%, Bazooka 2640 floor 57.744%, Ascended 2700 floor 64.517%. Orca floor 84.624%. Both rifle counters hold.',
'cabal_dissolver':'Retain 725 after acquisition repair. Same 2790 Light Tanks at 2900 vs Shock 2800, floors 36.619 vs 45.134%. Close sustain included in combat. Both lose to rifles. No AA claim.',
'cabal_cyborgreaper':'Retain 1100 missile support. 16/16 vehicle and air, 0/4 rifle. Seeker peer 4/4. Mixed06 losses restrict leading a push, consistent with rifle exposure. No net or Manticore claim.',
'cabal_ascended':'Keep 900 promoted role. In fbf0e and efa29 reinforcement follows Dark Armament. Do not infer stock contribution from upgraded use. No direct repeat.',
'scrin_annihilator_tripod':'Retain 2500. Six 260k Heavy range 7 vs five Reapers. 12/12 minimum 60.378%, Zone 0/4. Assembler 13607/14968 then ready 14989/16437, above starter 19080/17540.',
'scrin_reaper_tripod':'Retain 3000. Five 300k Heavy range 8 sacrifice 60k aggregate HP for reach at 15000. 12/12 minimum 56.075%, Zone 1/4 (+26.488%), prior two launcher counters still hold. Same gates then ready 15420/16870, above starter 20764/18897.',
'scrin_shock_trooper':'Keep armor role. Chamber and purchases observed 08361/35a13. Does Japan 0/4 peer loss reflect anti-infantry specialization or cheaper same-target pressure?',
'tkm_rocketeer':'Hold broad armor price. Heavy Koda adverse loss and 1.872% reverse floor contradict reliable specialist margin.',
'scrin_ravager':'Hold 450. Does a moving economic target fall before escape at a credible screen cost? Rifle suppression alone cannot price raiding.'}
specific=dict(capture='Can it take the priced objective before the screening unit intercepts?',sustain='How much effective allied HP is restored under pressure vs its purchase cost?',loaded_transport='Does a legal full-weight load deliver more value than equal-cost direct deployment?',deployment='Can it deploy and recover the purchase in its first legal window?',naval='Which legal sea peer and shore or naval counter actually exchange fire?',upgrade='Which paid modifier changes a tested base matchup enough to justify its price?',structure='What is the first legal paid service window and loss cost relative to the peer?',defense='Does it protect the priced objective against the intended threat at normal power?',air='Does its primary sortie reach the target before affordable AA stops it?')
v={}
for p in sorted((F/'verified').glob('00*.json')):
 for x in json.loads(p.read_bytes()).get('items',[]):v[x['id']]=x
rows=[]
for n,m in mt.items():
 x=cc.get(n,{}); y=ds.get(n,{}); route=m['test_route'];s=x.get('status',v.get(n,{}).get('state','open'))
 why=special.get(n,'');proof=x.get('proof')or v.get(n,{}).get('proof')or m['decision_record']or m['source']
 if n in special and n.startswith('cabal_'): proof+=' | foreman/field04-image-use-37-40.json | foreman/field1400/actors.csv | foreman/crosswalk1400/questions.csv'
 if n.endswith('_tripod') and n in special:proof+=' | foreman/tripod-price/pairs.csv | foreman/field1400/actors.csv'
 if n in ('cabal_rocketcyborg','cabal_dissolver','scrin_annihilator_tripod','scrin_reaper_tripod'):call='recommend base price'
 elif n=='cabal_cyborgreaper':call='recommend retain support'
 elif s=='integrated':call='retain integrated scope'
 elif s in ('technical','role'):call='retain '+s+' scope'
 else:call='open'
 if not why:
  if s=='integrated':why='Keep verified base. Reopen on material dependency change or contradictory play.'
  elif s in ('technical','role'):why=v.get(n,{}).get('open') or y.get('blocker')
  elif x.get('failed_targets'):why='Check declared job against '+x['failed_targets']+' before interpreting losses.'
  elif x.get('mixed_counter'):why='Is '+x['mixed_counter']+' an effective counter under the declared role?'
  elif x.get('clean_targets','0')!='0' and x.get('clean_counters')=='0':why='Which affordable counter stops the observed wins against '+x['targets']+'?'
  elif x.get('clean_targets','0')!='0':why='Compare same objective spend vs peer on '+x['targets']+' with '+x['counter']+' exposure.'
  else:why=specific.get(route) or 'Does the declared job hold at '+str(m['cost'])+' against a legal objective and its counter?'
 if n=='tsprobe':call='excluded probe';why='No ordinary primary credit.'
 rows.append(dict(group=route+'/'+m['job'],id=n,cost=m['cost'],signed=s,lead=call,judgment=why,scope=x.get('description')or m['prerequisites'],proof=proof))
assert len(rows)==len(mt)==2205
with open('verdicts-1415.csv','x',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(sorted(rows,key=lambda r:(r['lead']=='open',r['group'],r['id'])))
print(collections.Counter(r['lead']for r in rows))
