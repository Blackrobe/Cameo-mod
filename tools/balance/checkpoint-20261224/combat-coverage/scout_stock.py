"""Field-build-01 stock evidence. Preserve old windows and keep actual orders separate from the strategy and upgrade questions."""
from risk1042 import *
from pathlib import Path
import gzip
z=D/'field-1120';o=z/'scout-review';mix=D/'mixed-proof-02';src=D.parent/'foreman/field1120'
linked=['../foreman/field01-image-use-21-25.json','../foreman/field01-image-use-26-28.json']
def link():
 image=field_image()
 assert jload(z/'proof.json')['field_image']==image
 m=jload(src/'match-index.json');q={v['uid']:v for v in m['proof']}
 assert all(lp.hashfile(src/k)==v for k,v in m['files'].items())
 assert all(lp.hashfile(D.parent/k)==v for k,v in jload(z/'proof.json')['raw'].items())
 evidence=[]
 for p in linked:
  meta=jload(D/p);assert meta['build']==image['manifest']
  for v in meta['groups']:
   game=q[v['uid']];f=D.parent/game['source_path'];log=jload(f/'proof.json')
   launch=D.parent/'economy'/v['launch']
   assert f.name==v['run']and game['seed']==v['seed'] and log['started_utc']==v['started']
   assert lp.hashfile(f/'proof.json')==v['source']and lp.hashfile(launch)==v['driver']
   assert 'field-build-01'in launch.read_text() and log['valid'] and log['exit_code']==0
   evidence.append({**v,'report':p,'content':image['yaml'],'assembly':image['dll'],'scope':'Match launch script, receipt and image. No process-level file trace.'})
 assert len({p['uid']for p in evidence})==8
 strict(o/'image-links.csv',encode(evidence));return {p['uid']for p in evidence}
def rank():
 full=gzip.decompress((D/'dune-01-ixord/traits.json.gz').read_bytes())
 d=json.loads(full);assert d['input']==lp.hashfile(D/'actor-traits.json.gz')
 rows=[]
 for n in [Y,PB,'tkm_rifleman','ts_gdi_lightinfantry','ts_nod_lightinfantry','asianalliance_militia']:
  v=d['actors'][n];ge=v['GainsExperience']
  assert 'ExperienceModifier'not in ge and not any(k.startswith(('GainsExperienceMultiplier','GivesExperienceMultiplier'))for k in v)
  price=int(v['Valued']['Cost']);first=min(int(k)for k in ge['Conditions'] if k!='$')
  assert int(v['GivesExperience'].get('ActorExperienceModifier','10000'))==10000
  def one(key):return int(v[key+'@RANK-1']['Modifier'])
  rows.append(dict(actor_id=n,cost=price,hp=v['Health']['HP'],armor=v['Armor']['Type'],speed=v['Mobile']['Speed'],first_key=first,first_xp=first*price,firepower1=one('FirepowerMultiplier'),incoming1=one('DamageMultiplier'),reload1=one('ReloadDelayMultiplier'),source='Engine GainsExperience.cs:97-99, GivesExperience.cs:20-27,62-73,99-101. Cost-scaled thresholds and damage-based XP, never a guarantee of rank.'))
 assert [v['first_xp']for v in rows[:4]]==[40000,80000,12000,24000]
 assert [v['hp']for v in rows[:4]]==['27500','27500','29000','16000']
 strict(o/'rank.csv',encode(rows))
 e=Path.home()/'repo/Cameo-mod/engine/OpenRA.Mods.Common/Traits'
 return {str(e/k):lp.hashfile(e/k) for k in ('GainsExperience.cs','GivesExperience.cs')}
def teams():
 v=jload(mix/'proof.json')
 assert v['first_difference']==3 and v['outcome_match']==16
 for key in ('ai','human'):
  assert all(lp.hashfile(D.parent/k)==s for k,s in v[key]['files'].items())
 assert all(lp.hashfile(mix/k)==s for k,s in v['outputs'].items())
 cases=readcsv(mix/'cases.csv');gg=readcsv(mix/'groups.csv')
 assert len(cases)==52 and len(readcsv(mix/'units.csv'))==440
 ff=D.parent/'foreman/combined-comparison-02.json'
 assert lp.hashfile(ff).startswith('cfcdbba3e4dc')and jload(ff)['identical_result']==16
 rows=[]
 for c in cases:
  if int(c['round'])>28:continue
  groups={r['actor_id']:r for r in gg if r['mode']==c['mode']and r['round']==c['round']}
  assert len(groups)==4 and int(c['a'])==1040 and int(c['b'])in (1040,1070,1030)
  for name,line in [(Y,'tkm_rifleman'),(PB,'ts_gdi_lightinfantry')]:
   if name not in groups:continue
   vehicle=groups[name];cover=groups[line];s=vehicle['side']
   assert s==cover['side']and vehicle['count']==cover['count']=='2'
   win=c['winner']==s;hp=int(vehicle['hp']);kept=int(vehicle['alive'])
   if c['profile']=='lynx':assert win and float(vehicle['pct'])>=60.12 and kept==2
   if c['profile']=='launcher-screen':assert not win and hp==0
   if c['profile']=='cycle-screen':assert int(groups['ts_nod_attackcycle']['hp'])==0
   rows.append(dict(actor_id=name,side=s,won=win,scout_hp=hp,survivors=kept,scout_pct=vehicle['pct'],line=line,line_pct=cover['pct'],line_hp=cover['hp'],initial_hp_line=cover['hp0'],**c))
 assert [x['scout_hp']for x in rows if x['actor_id']==Y and x['profile']=='pitbull']==[1073,0,28595,358]
 assert all(float(x['line_pct'])>=50 for x in rows if x['actor_id']==Y and x['round']in ('17','20'))
 for n in [PB,Y]:
  for cond in ('ai','human'):
   focus=[x for x in rows if x['actor_id']==n and x['mode']==cond]
   assert len(focus)==(16 if cond=='ai'else 8)
   for k,expect in [('lynx',4),('launcher-screen',0)]+([('pitbull',3 if n==Y else 1),('cycle-screen',4 if n==Y else 1)]if cond=='ai'else[]):
    a=[x for x in focus if x['profile']==k]; assert len(a)==4 and sum(x['won']for x in a)==expect
 strict(o/'mixed.csv',encode(rows))
 direct=readcsv(D/'native/wave3-02-orders/pairs.csv')
 selected=[x for x in direct if x['actor_id']in [Y,PB]or x['opponent']in [Y,PB]]
 assert len(selected)==13
 for n in [Y,PB]:
  a=[x for x in selected if x['actor_id']==n]
  assert {x['opponent'] for x in a if x['wins']=='4' and float(x['own_min_win_pct'])>60}=={'td_gdi_battletank','td_gdi_orca','td_nod_lighttank'}
  assert {x['opponent']for x in a if x['wins']=='0'}=={'ts_nod_rocketinfantry','td_gdi_minigunner'}
  assert all(x['timeouts']=='0'for x in a)
 assert any(x['actor_id']==PB and x['opponent']==Y and x['wins']=='2'and x['spend']==x['enemy_spend']=='2800'for x in selected)
 strict(o/'direct.csv',encode(selected))
def stock():
 o.mkdir(exist_ok=True);ids=link();e=rank();teams()
 timings=readcsv(z/'effect-timing.csv');credit=readcsv(z/'credit.csv')
 roster={U:(4,3,2,27,29),PB:(5,3,2,33,43),Y:(7,4,2,35,113),K:(6,4,2,3,109),B:(0,0,0,0,0),C:(2,2,2,2,16)}
 rows=[];stat={}
 for n,(g,op,mp,a,b) in roster.items():
  tech=[v for v in timings if v['actor_id']==n and v['eligible']=='True']
  assert all(x['ordered_valid']=='True'for x in tech)
  early=[x for x in tech if int(x['pre_modifier'])];linked_early=[x for x in early if x['uid']in ids]
  assert (len({x['uid']for x in tech}),len({x['opponent']for x in tech}),len({x['map']for x in tech}),sum(int(x['pre_modifier'])for x in tech),sum(int(x['observations'])for x in tech))==(g,op,mp,a,b)
  if n in [Y,PB]:
   assert all(int(x['gate'].split('@')[1])<=int(x['queued'])<=int(x['ready'])<=int(x['first_above']) and int(x['starting'])==0 for x in tech)
   assert len({x['map']for x in linked_early})==2 and len({x['opponent']for x in linked_early})>=2
   assert len(early)==(7 if n==Y else 4)
   assert any(x['uid'].startswith('ce068')for x in linked_early)
   b1=next(x for x in linked_early if x['uid'].startswith('ce068'))
   assert int(b1['combat_credit'])==(8104 if n==Y else 1220)
   assert sum(int(x['value'])for x in credit if x['uid']==b1['uid']and x['actor_id']==n and x['relation']=='target'and x['role']=='combat')==int(b1['combat_credit'])
  report=dict(actor_id=n,eligible_games=g,opponents=op,maps=mp,pre_modifier_games=len(early),pre_modifier_snaps=a,snaps=b,field01_early=len(linked_early),linked_early_uids='|'.join(x['uid']for x in linked_early),**{k:sum(int(x[k])for x in tech)for k in ['created','lost','combat_credit']})
  rows.append(report);stat[n]=report
 strict(o/'field.csv',encode(rows))
 refs=linked+['../foreman/combined-comparison-02.json','../foreman/field1120/match-index.json','native/wave3-02-orders/pairs.csv','combined-02/readiness.csv','combined-02/acceptance.csv','combined-02-human/plan.json','dune-01-ixord/traits.json.gz']+['mixed-proof-02/'+a for a in ('proof.json','groups.csv','units.csv','cases.csv')]+['field-1120/'+a for a in ('chronology.csv','proof.json','credit.csv','effect-timing.csv','effect-traits.csv','effect-orders.csv')]+['field-1120/scout-review/'+a for a in ('mixed.csv','rank.csv','direct.csv','field.csv','image-links.csv')]
 guard='Recheck on changed TD rifle or launcher counters, TS and TKM rifle line, Technical, Cycle, Asian screen, Lynx, scout, early factory, price, rank or technology. Never transfer this call to late rockets or rank-controlled comparisons.'
 note='The 1040 teams reflect the bc036 snapshots at 4584 and 4655. TKM had three rifle starters. The second rifle was ready by 2442, NATO at 3332 barred new ones before the second AS42 at 3471. The field mix was observable. No claim that both rifles were bought after NATO. First trace drift r3. Team controls inspect stance and per-index HP. They do not record source-specific XP, individual shots or human choices.'
 proof=dict(image='field-build-01',cases='Two IDs. 16 AI and eight Defend composition exposures apiece. Four AI head to heads shared, never add shared rounds twice. Direct test separately recorded.',stats=stat,limitations=note,reopen=guard,engine=e,refs={k:lp.hashfile(D/k) for k in refs})
 strict(o/'proof.json',jsonb(proof));refs.append('field-1120/scout-review/proof.json')
 print('proof',lp.hashfile(o/'proof.json'),stat[Y],stat[PB])
 for n,i in ((Y,5),(PB,3)):
  old=jload(D/'decisions'/f'{n}-{i:03}.json')
  assert old['price_status']=='verified' and int(old['price'])==400 and old['owner_acceptance']=='pending'
  label='AS42'if n==Y else'Pitbull'
  details='AS42 AI team won 3/4 against Pitbull and 4/4 against Cycle. Head-to-head wins at r17 and r20 retained only 1073 and 358 of 55000 scout HP, versus over half of the TKM rifle HP.'if n==Y else'Pitbull team lost 3/4 against AS42 and 3/4 against the Cycle line. Every Cycle died. Residual TS rifles won those three. The unscreened Cycle lost all four direct starts to Pitbull.'
  tech='35/113 pre-direct-upgrade observations across seven games. At ce068, factory 2222, queue 3932, ready 4372, first above 5581 before Twin 7780. Among all 12 produced, nine lost and 8104 combat credit, including three Titans.' if n==Y else'33/43 pre-direct-upgrade observations in four of five games. At ce068, factory 1753, queue 1771, ready 2475, first above 4965, no known direct upgrade ready. Two produced, both lost and 1220 credited including Technical and Technical Tank.'
  risk='At equal 120 each TKM rifles carry 29000 HP versus 16000 on TS, and first XP thresholds are 12000 vs 24000. AS42 reaches its first threshold at 40000 against 80000 for Pitbull with different bonuses. No attribution of a team result to a weapon or rank. Field insurance and late purchases can change outcomes.'
  rec=dict(stage='base_role_price_and_field_reviewed',integration='unchanged_stock_field_build_01',phase_review='stock_reviewed_on_field_build_01',field_gate='field-1120/scout-review/proof.json',technical_scope=f'Retain the {label} at 400 for stock vehicle pressure and anti-air support with infantry exposure.',field_recommendation='Retain 400 on field-build-01. No stat edit. Separate upgrade review and owner decision.',reason='Each scout won all 12 tank and air starts and lost all eight against rifles and launchers. Direct split 2/4 at 2800. In its 1040 team both scouts survived all eight AI and Defend Lynx tests, retaining at least 60.12% of scout HP, and lost all eight launcher screens. '+details,field_evidence=tech,field_games=stat[n]['eligible_games'],field_maps=2,field_opponents=stat[n]['opponents'],field_scope=note,field_gate_risk=risk,risks=risk+' '+('Twin, Cryo and Incendiary replace rockets. Heavy Titan plating changes incoming damage.'if n==Y else'Projectile improvements change damage and range. Field Maintenance changes speed, incoming damage and healing.'),field_retest=guard,retest=guard,blocker='No stock hold on this specific image. Rank, research, manual play, integration verification and owner acceptance remain separate.',mixed_receipt='mixed-proof-02/proof.json',mixed_ai_cases=16,mixed_default_human_stance_cases=8,owner_acceptance='pending',field_owner_review='pending',pricing_scope='Stock base unit, same-cost peer, roles, counters, mixed escort and observed own-seat field use. No upgrade pricing.')
  dest=D/'decisions'/f'{n}-{i+1:03}.json'
  if not dest.exists():supersede(n,i,rec,refs)
  assert all(str(jload(dest)[k])==str(v)for k,v in rec.items())
if __name__=='__main__':stock()
