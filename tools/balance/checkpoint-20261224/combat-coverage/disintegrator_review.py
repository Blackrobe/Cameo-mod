"""Native role verdict using two explicit building orders and actual cost windows. Never a siege unit price formula."""
from risk1042 import *
from collections import Counter
from hashlib import sha256
srcR=D.parent/'defenses';out=D/'disintegrator-01';fd=D/'field-1114'
def compare_images():
 # Full map package differs. Compare only non-map rules and the actual shipped assemblies.
 readings=[]
 for root0 in (srcR/'runtime-lean-paired',R/'lean-baseline'):
  t=root0/'mods/cameo';h=sha256();dll=sha256();q=sorted(f for f in t.rglob('*.yaml')if f.relative_to(t).parts[0]!='maps')
  for f in q:h.update(f.relative_to(t).as_posix().encode()+b'\0'+f.read_bytes())
  ds=sorted(root0.glob('OpenRA*.dll'))
  for f in ds:dll.update(f.name.encode()+b'\0'+f.read_bytes())
  readings.append((len(q),h.hexdigest(),len(ds),dll.hexdigest()))
 assert readings[0]==readings[1]and readings[0][0]==779 and readings[0][1].startswith('d9bca9e2fa09800d')and readings[0][2]==15
 return readings[0]
def verify():
 out.mkdir(exist_ok=True);refs=[];rows=[]
 native=readcsv(G/'wave3-01-orders/pairs.csv');pricebase=readcsv(G/'dune-01-stock-orders/pairs.csv')
 engine=compare_images()
 fix=srcR/'direct-siege-powerplant-metadata-correction.json';fdiff=jload(fix)
 assert fdiff['corrected_actor_kind']=='inf'
 for nm in ('powerplant-93120-r2','weaponsfactory-93120'):
  a=srcR/('direct-siege-'+nm);p=a/'variants/cameo_unit_arena'
  setup=jload(a/'setup.json');rc=jload(a/'receipt.json');drv=jload(a/'driver-receipt.json')
  fx=jload(a/'fixtures.json');sr=jload(a/'siege-receipts.json');log=Path(rc['support'])/'Logs/lua.log'
  assert log.resolve().is_relative_to(a.resolve())and lp.hashfile(log)==rc['lua_sha256']
  assert all(lp.hashfile(p/f)==h for f,h in setup['map_hashes'].items())
  assert setup['fixtures_sha256']==sha256(json.dumps(fx,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  assert setup['dll_hash']==engine[-1]and setup['rules_hash']=='60346f3b0002576c'and setup['seed']==drv['seed']==93120
  assert rc['status']=='ok'and rc['exit_code']==0 and drv['direct_attack']and drv['target_health_monotonic']and drv['status']=='verified'
  assert drv['plan_sha256']==setup['plan_sha256']and len(fx)==len(sr)==4
  assert [(f[4],f[5])for f in fx]==[(4,1),(4,-1),(12,1),(12,-1)]
  code=(p/'test.lua').read_text(encoding='utf-8-sig');assert 'local cases = '+json.dumps(fx).replace('[','{').replace(']','}')in code
  for phrase in ['u.Attack(target,true,true)','Actor.Create(name,true,','u.Stance="HoldFire"','u.Stance="Defend"','Actor.Create(c[3],true,','Map.ActorsInWorld','u.Stop()','u.Destroy()','local targetX=x2']:assert phrase in code,phrase
  assert 'c[7]'not in code and 'AttackMove('not in code
  if nm.startswith('power'):
   assert fdiff['old_plan_sha256']==setup['plan_sha256']
   for name,ref in fdiff['runtime_byte_comparison'].items():
    alt=srcR/'direct-siege-powerplant-equivalence/variants/cameo_unit_arena'/name
    assert lp.hashfile(alt)==lp.hashfile(p/name)==ref['corrected_sha256']==ref['old_sha256']and ref['identical']
  orient=setup['factions'];assert 'scrin'==orient[0]
  loglines=log.read_text(encoding='utf-8-sig').splitlines();it=iter(loglines)
  assert next(it)=='SIEGE_FACTION '+','.join(orient)
  last=-1
  def clean(idx,prev):
   title,payload=next(it).split();x,t,z,left,right=map(int,payload.split(','))
   assert title=='BATCH_CLEAN'and x==idx and t>prev and z==t+5 and left==right==0
   return z
  for i,(fx0,rr)in enumerate(zip(fx,sr,strict=True),1):
   n,ct,b,c,g,s,kind,_=fx0;assert n==dis and c==1 and rr['actor_id']==n and rr['opponent']==b
   a_hp=ct*int(A[n]['Health']['HP']);b_hp=int(A[b]['Health']['HP']);ar=field(A[b],'Armor','Type');priceB=int(A[b]['Valued']['Cost'])
   assert a_hp==rr['attacker_hp_end'] and rr['attacker_survivors']==ct and rr['enemy_cost']==priceB and price(n)==rr['cost']==150
   assert abs(ct*150-priceB)*20<=min(ct*150,priceB)
   assert (g,s)==(rr['gap'],rr['orientation']) and rr['order_tick']==0 and rr['target_hp_end']==0
   t=rr['target_first_damage_ticks'];z=rr['target_destroyed_tick'];h=rr['target_hp_after_first_damage'];assert 0<t<z==rr['elapsed_ticks']
   packet=2450*int(W['ScrinDisintegratorBeam']['Warhead@1Dam']['Versus'][ar])//100
   assert (b_hp-h)%packet==0 and 1<=(b_hp-h)//packet<=ct
   last=clean(i,last)
   for receipt in [f'BATCH_INIT {i},{ct},{a_hp},1,{b_hp},0,0',f'SIEGE_ORDER {i},{n},{b},{ct},{b},{b_hp},{48+g*s//2},48',f'SIEGE_FIRST_DAMAGE {i},{t},{b_hp},{h}',f'SIEGE_RESULT {i},{b},{b_hp},0,{t},{z},{ct},{ct},{a_hp},{z}',f'BATCH_END {i},{z},{ct},{a_hp},0,0,-1,{t},-1,{z}']:
    line=next(it);assert line==receipt,(line,receipt)
   rows.append(dict(actor_id=n,target=b,owner=orient[0],enemy=orient[1],count=ct,credits=ct*price(n),objective_price=priceB,attacker_type=r[n]['kind'],fixture_token=kind,origin_gap=g,orientation=s,armor=ar,start=b_hp,first=t,first_damage=b_hp-h,center=packet,eliminated=z,after_first=z-t,attacker_hp=a_hp,log=rc['lua_sha256'],plan=setup['plan_sha256']))
  clean(5,last);assert next(it,None)is None
  refs.extend([a/f for f in ('setup.json','receipt.json','driver-receipt.json','fixtures.json','siege-receipts.json')]+[p/'test.lua',log])
 strict(out/'structures.csv',encode(rows))
 comps=[x for x in native+pricebase if x['actor_id']in (dis,shock,'atreides_rockettrooper') and x['opponent']in (GT,NL,T,GL,L)]
 assert len([x for x in comps if x['actor_id']==dis])==10//2
 assert all(x['wins']==('0'if x['opponent']in (GL,L)else'4')for x in comps if x['actor_id']==dis)
 strict(out/'shared-objectives.csv',encode([{k:v[k]for k in ('actor_id','opponent','owner','opponent_owner','unit_price','count','enemy_count','spend','enemy_spend','gap_pct','wins','own_min_win_pct','enemy_min_win_pct','min_ticks','max_ticks','seed','rules_hash','raw_sha256')}for v in comps]))
 observed=[v for v in readcsv(fd/'chronology.csv')if v['actor_id']==dis];uid={x['uid']for x in observed}
 assert len(observed)==5 and len(uid)==4 and all(x['ordered_more_than_starters']=='True'and x['direct_gate_observed'].startswith('scrin_portal@')for x in observed)
 assert sum(int(v['created'])for v in observed)==372 and sum(int(v['lost'])for v in observed)==344
 credited=[v for v in readcsv(fd/'credit.csv')if v['actor_id']==dis]
 def sumcredit(relation):return sum(int(v['value'])for v in credited if v['relation']==relation)
 assert sumcredit('target')==18860 and sumcredit('attacker')==51600
 assert sum(int(v['value'])for v in credited if v['relation']=='target'and v['other']in ('ts_nod_tiberiumrefinery','ts_nod_servicedepot'))==3800
 fieldmeta=jload(fd/'proof.json');assert all(lp.hashfile(D.parent/f)==s for f,s in fieldmeta['raw'].items())
 refs+=[fix,fd/'proof.json',fd/'credit.csv',fd/'chronology.csv',fd/'upgrade-windows.csv',G/'wave3-01-orders/pairs.csv',G/'dune-01-stock-orders/pairs.csv',out/'structures.csv',out/'shared-objectives.csv']
 strict(out/'proof.json',jsonb(dict(evidence={p.relative_to(D.parent).as_posix():lp.hashfile(p)for p in refs},runtime_nonmap_and_assemblies=engine,limit='Both starts face the target. Structure origin gap is not range to the footprint. Four explicit orders per target, enemy passive. Defend assigned without per-actor stance getters. Plant fixture used veh, an unused ground label. Corrected metadata generates identical input bytes. Exact attacker ID and real infantry HP verified. Structure demolition only. Distinct matches, not matching individual unit lifetimes. No manual or bot assault inference.')))
 return rows
def decide():
 rows=verify()
 own='Rapid Portal unit at 150, 18750 HP, speed 68, 3.5 cells and no AA. 75% build duration modifier. No promotion required. Close exposure buys a stronger rush than the 400 Shock, which attacks from 7 cells after Stasis Chamber with 44000 HP. Versus two Titans at 1950 this unit kept at least 52.814%, compared with 21.583% at 2800 against three Titans for Shock. Both lose to rifle lines. Atreides at 200 has more HP and air utility, retaining 79.469% at 2800 against three Titans. Group sizes and prices differ. Do not use these comparisons as a direct discount formula.'
 risk='372 created and 344 lost across five own seats, one mirror counted as one game. All observed on A Nuclear Winter with insurance. Loss credits include Elite Cadre 8700, Gun Walker 8250 and Attack Buggy 8100. 18860 total kill credit is not damage or net value. Passive objectives cannot prove penetration of a defended base.'
 test='Keep price at the technical tier. Verify a second map with first reinforcement and armor or building pressure behind a screen. Test the same approach with and without an ordinary anti-infantry defense. Recheck against changed rifles and TS Attack Buggy.'
 change=dict(decision='retain',technical_scope='Keep the 150 base close anti-armor and explicit demolition roles with rifle weakness.',stage='base_job_and_price_verified',price_status='verified',price_basis=own,reason='W3 direct 12/12 against armor and 0/8 rifles. Native first hit damage matches Wood and Concrete. All 8 directed objectives destroyed, including 4 at cost 600 vs 600 and 4 at 1950 vs 2000. After first damage, plant took 220 ticks and factory took 200 to 252. Actual TS Nod refinery and service depot credit supports use of the secondary role.',risks=risk,blocker='One field map and no matched defended approach. Automatic engagement and live bot access remain distinct from explicit direct orders.',retest=test,phase_review='field_review_siege_defense_open',field_gate='disintegrator-01/proof.json',field_games=4,field_opponents=3,field_maps=1,field_recommendation='Retain 150 at controlled stock tier. No edit. Require a credible second field context.',field_gate_risk=risk,field_retest=test,field_owner_review='pending',field_evidence='Paid-order signals, ready and above-starter observations in four UIDs across three opposing factions. Two Scrin mirror seats. Refinery and depot worth 3800 credited.',field_scope='Undefended demolition separate from mobile role and full games.',objective_cases=8,objective_owners='scrin vs ts_nod and td_gdi',objective_status='explicit_attack_only',price_controls='scrin_shock_trooper|atreides_rockettrooper|tkm_rocketeer')
 supersede(dis,1,change,['disintegrator-01/'+n for n in ['proof.json','structures.csv','shared-objectives.csv']]+['field-1114/'+n for n in ['proof.json','credit.csv','chronology.csv']])
 print('proof',lp.hashfile(out/'proof.json'))
if __name__=='__main__':decide()
