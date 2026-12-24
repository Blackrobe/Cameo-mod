"""Resolve final keyed World support groups before counting passenger exposure. Keep the earlier direct count separate."""
from dune_review import *
from full_reach import all_traits
d=D/'dune-01-assessed/support'
def check():
 d.mkdir(exist_ok=True)
 f={n.split('_')[0] for n in picks}
 v=next(o for n,o in all_traits()if n=='world')
 groups={k:x for k,x in v.items()if k.startswith('StartingUnits@') and set(spl(x.get('Factions','')))&f}
 assert v['SpawnStartingUnits']['StartingUnitsClass']=='none'
 actions=[];refs={};sources={}
 for i,p in enumerate(manifest.rules):
  if 'D2k'not in p.parts or p.name!='faction.yaml':continue
  rel=p.relative_to(mc.mobile).as_posix()
  lines=p.read_text(encoding='utf-8-sig').splitlines()
  for no,l in enumerate(lines,1):
   if l.startswith('\tStartingUnits@'):key=l.strip().split(':')[0]
   if not l.startswith('\t\tSupportActors:') or key not in groups:continue
   base=mc.baseline(rel);assert mc.canon(p.read_bytes())==mc.canon(base)
   refs[rel]=mc.h(p.read_bytes())
   b=l.split(':',1)[1].strip()
   actions.append(dict(trait=key,manifest_zero_index=i,path=rel,line=no,raw=b,is_final=(b==groups[key].get('SupportActors',''))))
   sources[key]=(b,rel,no)
 assert all(groups[key]['SupportActors']==value for key,(value,p,no)in sources.items())
 assert len(groups)==15 and len(set((x['Factions'],x['Class'])for x in groups.values()))==15
 assert sum(1 for v1 in actions if not v1['is_final'] and 'ixian_rocket_raider'in v1['raw'])==4
 strict(d/'keys.csv',encode(actions))
 expose=[];expected={}
 for k,x in groups.items():
  house=x['Factions'];cl=x['Class'];unit=[n.strip()for n in x.get('SupportActors','').split(',')if n.strip()]
  assert house in f
  payload=[];rides=[]
  for n in unit:
   for name,c in A[n].items():
    if name.startswith('Cargo')and isinstance(c,dict)and c.get('InitialUnits'):
     members=[z.strip()for z in c['InitialUnits'].split(',')]
     rides.append(n);payload.extend(members)
     if n=='ixian_rocket_raider':
      assert c['EjectOnDeathDamage']=='0'and c['MaxWeight']=='5' and members.count(I)==3
      assert sum(price(p)for p in members)==price(n)==1200
  standing,loaded=unit.count(I),payload.count(I);delta=6000*(standing+loaded)
  assert (standing,loaded)==((2,3)if house=='ixian'and cl in ('light','heavy') else (0,0))
  assert all(n in A for n in unit+payload)
  expected[(house,cl)]=dict(direct=standing,initial=loaded,increment=delta)
  expose.append(dict(house=house,starting_class=cl,trait=k,actors='|'.join(unit),transports='|'.join(rides),passengers='|'.join(payload),direct=standing,cargo=loaded,pre_hp=(standing+loaded)*12000,post_hp=(standing+loaded)*18000,hp_delta=delta,direct_price=sum(price(n)for n in unit),payload_face_value=sum(price(n)for n in payload),purchase_delta=0,starting_cash_delta=0,assumption='Standard start, all support successfully placed. Excludes MCV. Cargo is bundled, not another cash payment.'))
 strict(d/'world.csv',encode(expose))
 e=Path.home()/'repo/Cameo-mod/engine'
 files=['OpenRA.Game/MiniYaml.cs','OpenRA.Mods.Common/Traits/World/SpawnStartingUnits.cs','OpenRA.Mods.Common/Traits/Cargo.cs']
 refs2={p:lp.hashfile(e/p)for p in files}
 assert 'info.InitialUnits'in (e/files[2]).read_text(encoding='utf-8-sig')
 assert 'RandomOrDefault(w.SharedRandom)'in (e/files[1]).read_text(encoding='utf-8-sig')
 steps='MiniYaml.cs 597-646 combines identical keys. SpawnStartingUnits.cs 78-83 picks one resolved class matching faction. Lines 155-195 try each SupportActor separately and can skip blocked spawns. Cargo.cs 137-168 uses RuntimeCargoInit or CargoInit first, then InitialUnits. Without an explicit override each Raider contains five. Lines 492-534 can eject without damage if ground and placement permit. No survival guarantee.'
 warn='Ixian light and heavy have 2 on foot plus 3 inside a Raider. 12000 exposed plus 18000 carried gives 30000 total additional potential HP. No cash charge. The 1200 vehicle already contains 1200 in passenger face prices. Heavy also gets the promoted carrier with one 24000 Twin and no base launchers. Both Twin and base cargo are fixed by vehicle definition. Test both independent gates for post-research production. No other effective house shares this start. Default none gets zero. Map-specific starts and forced cargo may differ.'
 strict(d/'proof.json',jsonb(dict(direct_ledger='dune-01-assessed/support-starts.csv records individual infantry only',active_override=steps,exposure=warn,engine_files=refs2,files=refs,actor_data=lp.hashfile(D/'actor-traits.json.gz'),keys=lp.hashfile(d/'keys.csv'),world=lp.hashfile(d/'world.csv'),groups=groups)))
 print(lp.hashfile(d/'proof.json'),[(z['starting_class'],z['direct_price'],z['payload_face_value'])for z in expose if z['house']=='ixian'])
 old=jload(D/'decisions/ixian_rockettrooper-003.json')
 supersede(I,3,dict(risks=warn+' '+old['risks'].split('aggregate. ')[-1],retest='On light and heavy verify 2x18k on foot and cargo 3x18k plus 2 lights. Check unlock separately for existing stock, new normal carrier, promotion replacing it with heavy carrier and Twin gate. Verify on-foot deployment in one sufficient-space and one obstructed case. No spontaneous unlock or forced conversion credit.',opening_gate='dune-01-assessed/support/proof.json'),['dune-01-assessed/support/'+k for k in ['keys.csv','world.csv','proof.json']])
if __name__=='__main__':check()
