"""Reviewed stock is a technical recommendation, separate from acceptance and late branches."""
from risk1042 import *
from team_receipts import compare
base=FO/'stock-review'
def linkage():
 p=D.parent/'foreman/field01-image-use-21-25.json';g=jload(p);assert lp.hashfile(p).startswith('dd5d05c7efd81bd7')
 u=jload(origin/'match-index.json')['proof'];at={v['uid']:v for v in u};assert len(at)==len(u)
 meta=jload(FO/'proof.json');img=meta['field_image']
 assert field_image()==img
 assert g['build']==img['manifest']
 addons=[]
 for v in g['groups']:
  got=at[v['uid']];path=D.parent/got['source_path']
  assert path.name==v['run']and v['seed']==got['seed']and lp.hashfile(path/'proof.json')==v['source']
  script=D.parent/'economy'/v['launch']
  assert lp.hashfile(script)==v['driver'] and 'field-build-01'in script.read_text()and v['started']==jload(path/'proof.json')['started_utc']
  assert jload(path/'proof.json')['valid']and jload(path/'proof.json')['exit_code']==0
  addons.append(dict(uid=v['uid'],run=v['run'],seed=v['seed'],launch=v['launch'],driver=v['driver'],receipt=v['source'],started=v['started'],yaml=img['yaml'],dll=img['dll'],source=got['source_path'],scope='Driver identifies field-build-01. Additive chronology attribution, no per-process byte attestation.'))
 assert len(addons)==5
 base.mkdir(exist_ok=True);strict(base/'image-links.csv',encode(addons));return addons
def verdict():
 links=linkage()
 a,b=compare(1,'combined-01-field-seed-880601','combined-01-human-retry1-seed-880601',True)
 assert len(a[0])==36 and len(b[0])==12
 ids={v['uid']for v in links}
 import statistics
 sources=[]
 for mode in (a,b):
  rows=[v for v in mode[0]if v['package']=='asianalliance']
  assert len(rows)==12
  for role,pred in [('ordinary-armor',4),('ordinary-screen',1),('ordinary-td',0)]:
   group=[v for v in rows if v['profile']==role]
   assert len(group)==4 and sum(v['winner']=='A'for v in group)==pred and all(v['winner']in 'AB'for v in group)
   for r0 in group:
    gg={g['actor_id']:g for g in mode[2]if g['round']==r0['round']}
    assert {U,'asianalliance_militia'}.issubset(gg)and int(gg[U]['count'])==5
    if pred==4:assert int(gg[U]['alive'])>=4 and gg[U]['pct']>=54.35 and r0['weighted_a']>=64.70
    sources.append(dict(**r0,launchers=gg[U]['alive'],launcher_hp=gg[U]['hp'],launcher_pct=gg[U]['pct'],militia=gg['asianalliance_militia']['alive'],militia_pct=gg['asianalliance_militia']['pct'],armor=gg['td_gdi_battletank'if role=='ordinary-td'else'ts_gdi_titan']['alive']))
 assert all(x['winner']==y['winner']for x,y in zip(a[0][:12],b[0],strict=True))
 strict(base/'tankkiller-mixed.csv',encode(sources))
 history=[t for t in csvin('effect-timing')if t['actor_id']==U]
 assert len(history)==4 and sum(int(v['pre_modifier'])for v in history)==27
 eligible=[v for v in history if v['uid']in ids]
 assert len(eligible)==2 and len({v['actual_seed']for v in eligible})==len({v['home']for v in eligible})==2
 assert all(v['opponent']=='ts_gdi'and v['eligible']=='True'and v['queued']and v['ready']and int(v['pre_modifier'])>=1 for v in eligible)
 original=jload(D/'decisions'/f'{U}-005.json');assert original['price_status']=='verified'and int(original['price'])==300
 assert sum(1 for t in history if t['eligible']=='True')==4
 assert original['owner_acceptance']=='pending'
 refs=['field-1042/stock-review/image-links.csv','field-1042/stock-review/tankkiller-mixed.csv','../foreman/field01-image-use-21-25.json','combined-01/adapter.json','combined-01-human/plan.json']+['mixed-proof-01/'+n for n in ('cases.csv','units.csv','groups.csv','proof.json')]
 for arm in ['native','human']:
  ref=f'../foreman/mixed-verified-01-{arm}/proof.json';assert (D/ref).exists();refs.append(ref)
 rec=dict(stock=U,price=300,image=jload(FO/'proof.json')['field_image'],anchor=original['event'],inputs={f:lp.hashfile(D/f)for f in refs},scope='Reviewed stock in recorded field-build-01 and controlled d9bca9e2. No price edit. Mixed stock stances are separate conditions on one seed and do not cover human micro.',reopen='Changed Asian or screen rifle, TD, TS or launcher weapon or damage, technology, valid global effects, price, field-build inputs, changing comparative prices including Dune, or contradictory later native data. Both mixed overlays need affected cases replayed after any material rifle change.')
 strict(base/'tankkiller.json',jsonb(rec));refs.append('field-1042/stock-review/tankkiller.json')
 data=dict(phase_review='stock_reviewed_on_field_build_01',field_gate='field-1042/stock-review/tankkiller.json',field_recommendation='Retain the unchanged 300 stock Tank Killer on field-build-01. Direct counters, mixed teams and active ordinary games support the role.',stage='base_role_price_and_field_reviewed',integration='unchanged_stock_field_build_01',technical_scope='Native anti-armor and air support at 300. Confirmed rifle weakness, screened armor success, credible own Barracks acquisition on both homes and comparative review. No stat edit.',reason='Direct native evidence and earlier controlled roles remain distinct. Armor, aircraft and rifles hold their prior contrasts. Five Tank Killers plus six militia beat two Titans plus two light infantry 4/4 on both AI and Defend. Four or five launchers survived each armor case. A rifle-heavy screen reversed 3/4, TD 4/4, on each stance. Actual launcher HP floor 54.3553% and 56.0482%, team cost-weighted floors 65.0842% and 64.7089%. Four positive own-seat production games on two maps, including two independently seeded reciprocal homes on the known image.',field_gate_risk='Round 7 alone won the dense TS screen under both stances. Defend left one launcher with just 1.0518% of initial launcher HP, compared with two on AI at 39.9047%. Mixed arms do not isolate contingency, manual orders or weapon activation. All field games have insurance.',blocker='No stock hold for this exact image. Human acceptance, upgrades, rank and effects of later changes remain separate.',risks='Modernized and Phalanx remain separate. There are 27 pre-direct-ready observations, not 27 independent purchases. Neither match credit nor a synthetic formation proves manual use or specific upgrade state. Stance timing diverges at the first trial.',field_retest=rec['reopen'],retest=rec['reopen'],field_scope='Controlled team treatments and full-game observation. 12 AI and 12 Defend team cases separately counted. No global or player approval.',mixed_receipt='mixed-proof-01/proof.json',mixed_ai_cases=12,mixed_default_human_stance_cases=12,owner_acceptance='pending',field_owner_review='pending')
 supersede(U,5,data,refs)
 print(lp.hashfile(base/'tankkiller.json'))
if __name__=='__main__':verdict()
