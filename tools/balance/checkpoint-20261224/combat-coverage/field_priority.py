"""Priority for full matches, derived from field1000 without merging it into the ledger."""
from pathlib import Path
import csv,json,hashlib
from collections import Counter
D=Path(__file__).resolve().parent; src=D.parent/'foreman/field1000'; out=D/'combined-01'
def read(file):
 with file.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def once(p,b):
 if p.exists():assert p.read_bytes()==b
 else:
  with p.open('xb')as f:f.write(b)
def write(name,rows):
 import io
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);once(out/name,f.getvalue().encode())
sides=read(src/'sides.csv');rows=read(src/'actors.csv');events=read(src/'events.csv');manifest=json.loads((src/'match-index.json').read_text())
assert all(sha(src/k)==v for k,v in manifest['files'].items())
assert len(sides)==30 and len({v['uid']for v in sides})==15
assert min(int(v['spent'])for v in sides)>0 and all(v['global_final']=='False' for v in sides)
ev={(v['uid'],v['seat'],v['actor']):v for v in events}
assert len(ev)==len(events)
dct={(v['uid'],v['seat']):v for v in sides}
runs=[
 ('asianalliance','ts_gdi','A Nuclear Winter','asianalliance_tankkiller asianalliance_militia','ts_gdi_titan ts_gdi_lightinfantry ts_gdi_pitbull','Full prior bundles on separate opponents. Check front-line infantry survival and Titan losses after militia contact.'),
 ('ts_nod','td_gdi','Border Duel','ts_nod_rocketinfantry ts_nod_lightinfantry','td_gdi_battletank td_gdi_minigunner td_gdi_humvee','Rockets almost failed one adverse Titan start. Check earlier rifle pressure and original close scout behavior. TD-01 excluded.'),
 ('tkm','ts_gdi','A Nuclear Winter','tkm_rocketeer tkm_rifleman tkm_as42','ts_gdi_titan ts_gdi_lightinfantry ts_gdi_pitbull','Check marginal pursuit win against armor and impact of an AS42 escort. Exclude prior foreign captured yard.'),
 ('cabal','tkm','A Nuclear Winter','cabal_ascended cabal_devout cabal_rocketcyborg','tkm_rocketeer tkm_rifleman tkm_juggernaut','Track both promotions, first and second ready and actual enemy contact. Do not count an early ending or purely induced promotion.'),
 ('atreides','ixian','A Nuclear Winter','atreides_rockettrooper atreides_lightinfantry','ixian_rockettrooper ixian_lightinfantry ixian_kodatank','Unmodified 40k and 12k rocket troopers. Separate shared generic, twin launchers, bases, palace and anti-air support. Avoid an uncorrected Palace strike runtime.'),
 ('ordos','harkonnen','Border Duel','ordos_rockettrooper ordos_combattank','harkonnen_rockettrooper harkonnen_combat_tank harkonnen_flametank','Second cross-house pair against flame armor. Check actual troop mix, base defense kills and income before drawing comparisons.')]
queue=[];history=[]
for rank,(f,g,mp,a,b,job)in enumerate(runs,1):
 seen=[]
 for owner,ns in [(f,a),(g,b)]:
  for n in ns.split():
   rr=[v for v in rows if v['faction']==owner and v['actor']==n and v['seat_matches_roster']==v['producer_matches_roster']=='True' and v['scope']=='primary_combat']
   assert rr,(n,owner)
   cases=0
   for v in rr:
    key=v['uid'],v['seat'];s=dct[key];z=ev[(*key,n)]
    assert z['first_ready']==v['first_ready']and z['first_queued']==v['first_queued']
    ready=bool(v['first_ready']and v['first_queued'] and int(v['first_queued'])<=int(v['first_ready'])and int(v['created']))
    contact=bool(int(v['opposing_engagements'])or int(v['combat_kill_credit']) or json.loads(v['credited_attackers']))
    cases+=int(ready and contact)
    history.append(dict(priority=rank,actor=n,owner=owner,opponent=v['opponent'],uid=v['uid'],seat=v['seat'],map=s['map'],ticks=s['ticks'],ready=v['first_ready'],created=v['created'],engagements=v['opposing_engagements'],combat_credit=v['combat_kill_credit'],insurance_pct=s['insurance_pct'],ordinary_signal=ready and contact))
   if cases:seen.append(n)
 for orientation in (1,-1):
  queue.append(dict(priority=rank,orientation=orientation,seat_a=f if orientation==1 else g,seat_b=g if orientation==1 else f,map=mp,profile='hard',seed='one fixed per reciprocal pair, record actual',spawns='lock same two physical spawns, exchange factions only',real_production_and_contact='|'.join(seen),job=job,status='hold until Palace repair passes'if rank==5 else'proposed',common_blockers='spend / deployment / income and insurance / expansion / losses to defense and powers / no opponent contact / owner mismatch'))
write('field-queue.csv',queue);write('field-history.csv',history)
once(out/'field1000.json',(json.dumps(dict(index=sha(src/'match-index.json'),files={k:sha(out/k)for k in ['field-queue.csv','field-history.csv']},queue=len(queue),coverage_candidates=len({v['actor']for v in history if v['ordinary_signal']}),assumption='Prior production by each faction is an opportunity signal only. Count actual opponents, tech and timing per match. First enemy sight can predate the first paid production event. Record captures and gifts separately. All sources subsidized. Test risks without forcing the line-up.'),indent=2)+'\n').encode())
print(len(queue),len(history),len({v['actor']for v in history if v['ordinary_signal']}))
