"""One guarded plant receipt and its scoped, independently accepted stock decision."""
from cross_receipts import *
def check():
 base=D.parent/'defenses/direct-siege-screen-93121-r3';n='scrin_disintegrator'
 boss=f/'verified/0015-scrin-disintegrator.json';i,=jload(boss)['items'];report=D.parent/i['proof'];rep=jload(report)
 assert i['id']==n and i['state']=='integrated'and lp.hashfile(report)==i['sha256']
 src=D/'decisions/scrin_disintegrator-005.json';prev=jload(src)
 fp=f/'siege-screen-93121-verified.json';prior=jload(fp)
 assert rep['lead']==lp.hashfile(src)and rep['guarded']==lp.hashfile(fp)
 assert prior['path']==r'defenses/direct-siege-screen-93121-r3'
 files=[base/q for q in ['receipt.json','setup.json','actor_receipts.json','fixtures.json','siege-screen-evidence-r3.json']]
 rec,st,receipts,fx,sc=map(jload,files)
 assert rec['exit_code']==0 and rec['status']=='ok' and st['seed']==93121 and st['rules_hash']=='d9bca9e2fa09800d'
 assert sc['status']=='mechanics-verified' and sc['dll_hash']==st['dll_hash']==prior['engine'] and sc['plan_sha256']==st['plan_sha256']==prior['plan']
 log=Path(rec['support'])/'Logs/lua.log';assert log.resolve().is_relative_to(base.resolve())and lp.hashfile(log)==rec['lua_sha256']==prior['raw']
 assert lp.hashfile(files[1])==prior['setup']and lp.hashfile(files[2])==prior['actors']
 for k,h in st['map_hashes'].items():
  p=base/'variants/cameo_unit_arena'/k;assert lp.hashfile(p)==h;files.append(p)
 lines=log.read_text(encoding='utf-8-sig').splitlines()
 assert lines.pop(0)=='SIEGE_BASE_FACTION scrin,ts_nod'
 def pop(tag):
  v=lines.pop(0);assert v.startswith(tag+' '),v
  return v.split(' ',1)[1]
 def clean(j):
  a,b,c,d,e=[int(t)for t in pop('BATCH_CLEAN').split(',')]
  assert a==j and b<c and d==e==0
 out=[]
 for j,(t,evidence,row) in enumerate(zip(fx,receipts,sc['rounds'],strict=True),1):
  h=5 if j>4 else 0;case='screen'if h else'open'
  assert t==[n,8,'ts_nod_powerplant',1,[4,4,12,12][(j-1)%4],[1,-1][(j-1)%2],'inf','fixed','ArenaA_scrin','ArenaB_ts_nod','scrin','ts_nod',case,h,120000,16000,18750]
  assert evidence['cost']==150 and evidence['enemy_cost']==600 and evidence['screen_actor']=='ts_nod_lightinfantry'and evidence['screen_spend']==120*h and not evidence['repair']and not evidence['replacement']
  clean(j);assert pop('OWNER_OK')==f'{j},scrin,ts_nod'
  assert pop('BATCH_INIT')==f'{j},8,150000,1,120000,0,0'
  assert pop('SIEGE_PRE')==str(j)+',120000'+',18750'*8+'|'+','.join(['16000']*h)
  pos=pop('SIEGE_POS_PRE');assert pos==row['start_positions'].split(' ',1)[1]
  assert pop('SIEGE_STANCE_OK')==f'{j},Defend,8,{h},HoldFire->Defend'
  assert pop('SIEGE_ORDER').split(',')==row['order']and row['direct_orders']==8
  hit=pop('SIEGE_FIRST_TARGET').split(',');assert hit[:3]==[str(j),str(row['first_target_damage_tick']),'120000']
  hp=[int(v)for v in pop('SIEGE_ATTACKER_HP').split(',')[1:]]
  guard=[int(v)for v in pop('SIEGE_SCREEN_HP').split(',')[1:]if v]
  assert hp==row['attacker_hp_end']and guard==row['screen_hp_end']==[16000]*h
  assert pop('SIEGE_POS_END')==row['end_positions'].split(' ',1)[1]
  res=pop('SIEGE_RESULT').split(',');b=pop('BATCH_END').split(',')
  assert res[:4]==[str(j),case,'120000',str(row['target_hp_end'])]
  assert [int(v)for v in res[4:]]==[int(hit[1]),row['target_destroyed_tick']or -1,8,sum(v>0 for v in hp),sum(hp),h,sum(guard),row['elapsed_ticks']]
  assert [int(v)for v in b[0:6]]==[j,row['elapsed_ticks'],sum(v>0 for v in hp),sum(hp),int(row['target_hp_end']>0),row['target_hp_end']]
  out.append(dict(sequence=j,scenario=case,gap=t[4],direction=t[5],attacker_cost=1200,target_cost=600+120*h,screen_hp=sum(guard),intact_guards=h,first=int(hit[1]),duration=row['elapsed_ticks'],plant_hp=row['target_hp_end'],attackers_left=sum(v>0 for v in hp),survivor_hp=sum(hp),geometry=pos.split(':',1)[1].split('|',1)[0]+','+pos.split(',')[-1]))
 clean(9);assert not lines and len(out)==8
 assert [q['plant_hp']for q in out]==[0]*4+[1420,0,49930,12200]
 assert [q['first']for q in out]==[18,2,155,136]*2
 assert all(a['geometry']==b['geometry']for a,b in zip(out[:4],out[4:]))
 fld=D/'field-1150-early/scrin/field.csv'
 z=[x for x in readcsv(fld)if x['actor_id']==n and x['opponent']=='ts_gdi']
 assert len(z)==4 and {x['image']for x in z}=={'01','02'}and sum(int(x['created'])for x in z)==670 and sum(int(x['lost'])for x in z)==589
 assert all(x['producer_checked']=='scrin_portal'and int(x['queued'])<int(x['ready'])<int(x['above_start'])for x in z)
 dest=D/'field-1150-early/scrin/guarded-93121.csv';strict(dest,encode(out))
 scope='Retain the 150 base anti-armor and structure specialist. Direct targeting loses to a comparably priced infantry screen in three of four placements. Guarded penetration is not a promised job.'
 risks='Only R3. First hits 18/2/155/136 agree within each open-screen pairing. A 2x2 top-left origin changes approach distance between signs. Exposed target alone costs half the attack. No attack-move, repair, replacement, defensive tower, or economic causality credit. Earlier pilot direction is diagnostic only.'
 add(n,5,dict(stage='base_stock_reviewed_integrated',phase_review='integrated_stock_review',integration='integrated_stock_review_no_gameplay_change',integration_time=i['asof'],blocker=i['open'],reason=prev['reason']+' All four open plants fell to eight survivors. Five defenders for 600 kept all HP and three plants survived with 1420, 49930, 12200 of 120000 HP. Only the short negative approach broke through with three attackers alive.',technical_scope=scope,technical_review=i['asof'],technical_review_open=i['open'],field_recommendation=scope,objective_cases=16,objective_status='explicit_unprotected_and_screened',risks=risks,retest=i['open'],field_retest=i['open'],field_gate_risk=risks,owner_acceptance='pending'),[src,fp,boss,report,log,fld,dest]+files)
 print(lp.hashfile(dest))
if __name__=='__main__':check()
