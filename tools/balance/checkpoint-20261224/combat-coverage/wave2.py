"""Conservative advertised-role tests. No ranking or decisions based on heuristics."""
from role_pairs import *
actors={r['actor_id']:r for r in readcsv(D/'actors.csv')}
def words(a,w):
 m=re.search(r'\b'+w+r'\s+(?:vs\.?|against|versus)\s+([^\n]+)',desc(a),re.I)
 return m[1].lower().rstrip('.')if m else ''
def auto(a,b):
 masks=targets(b)
 return any(isinstance(p,dict)and (vs(p.get('ValidTargets'))&masks) and not (vs(p.get('InvalidTargets'))&masks)for p in vals(A[a],'AutoTargetPriority'))
def flags(a):
 words0=desc(a).lower()
 return bool(re.search(r'\b(deploy|deploys|deployed|infiltrate|garrison|transport|cloak|cloaked|hero|stealth|stasis|cargo|underground|decoy|amphibious|ambush|suicide|siege|sacrifice|summon|mind|hijack|jam|radar|support|spy|explodes|carrier|overload|artillery|drone carrier|teleport|burrow|emp)\b',words0))
def propose(a):
 if a in ('schwarzermond_lunarrocket','td_nod_reconbike','td_nod_chemicalattackbike','ts_nod_attackcycle'):return
 if a.startswith(('army_','scrin_')) or actors[a]['test_route']!='direct' or flags(a) or not fmtok(a):return
 strength=words(a,'strong');weak=words(a,'weak')
 if not strength:return
 i='infantr'in strength
 v=bool(re.search('vehicle|tank|heavy armor|armor(ed)? vehicle',strength))and 'light vehicle'not in strength
 aa=bool(re.search('aircraft|\\bair\\b',strength))
 if 'everything'in strength or 'all'in strength or 'ground'in strength or i and v:return
 if i:
  if price(a)<=175 and kind(a)=='inf':return ('rifle_screen',I,C,'Basic rifle screen against rockets, checked against a gun vehicle.')
  if 'light armor'in strength or 'light vehicle'in strength: return ('infantry_light',F,H,'Anti-personnel first, light armor handled separately.')
  return ('infantry',F,H if kind(a)=='veh' or 'vehicle'in weak else C,'Strong vs infantry. Heavy tanks or anti-personnel scouts should answer.')
 if v:
  if kind(a)=='inf':return ('rocket'if aa else 'antitank',H,F,'Ground armor pressure with rifle vulnerability. Air is independent.')
  if re.search('infantry',weak):return ('vehicle_slayer',M,I,'Armored exchange and vulnerability to anti-vehicle infantry.')
  if re.search('air',weak):return ('anti_ground',H,A1,'Ground role, exposed to airborne fire.')
  return ('armor',M,I,'Vehicle damage and exposed rocket infantry response.')
 if aa and kind(a)!='air':return ('anti_air',A1,H,'Attack a genuine airborne target. Avoid an armored push.')
def fmtok(a):
 return limit(a)>1 and price(a)>0 and kind(a)in ('inf','veh') and a in waveD and field(A[a],'Buildable','Queue')
def picks(a,group,claim,why,case,cat,num=2):
 choices=[];fs=set()
 for b in group.split():
  if b not in actors or not disjoint(a,b)or factions(b)[0]in fs:continue
  if not ((harms(a,b)and auto(a,b))if claim=='intended'else (harms(b,a)and auto(b,a))):continue
  v=matchrow(a,b,claim,why,case,cat)
  if not v:continue
  choices.append(v);fs.add(factions(b)[0])
  if len(choices)==num:break
 return choices
def aligned(n,targets0,side):
 d=actors[n]
 preferred=factions(n)[0] if factions(n)else ''
 return ' '.join(sorted(targets0.split(),key=lambda x:0 if x.startswith('td_'+side+'_')else 1))
def run():
 ready=[];rest=[];holds=[]
 for a in sorted(waveD):
  pred=propose(a)
  if not pred:continue
  cat,yt,nt,why=pred
  side='nod'if factions(a)[0]=='td_gdi'else 'gdi'
  yes=picks(a,aligned(a,yt,side),'intended',why,'role',cat)
  no=picks(a,aligned(a,nt,side),'counter',why,'counter',cat)
  if not yes or not no:
   holds.append(dict(actor_id=a,issue='target'if not yes else 'counter',declared=words(a,'strong'),weak=words(a,'weak'),projection=cat));continue
  ready+=[yes[0],no[0]]
  rest+=yes[1:]+no[1:]
 for tag,rows in [('primary',ready),('confirmation',rest),('deferred',holds)]:
  if not rows:continue
  rows.sort(key=lambda r:(factions(r['actor_id'])[0],r['actor_id'],r.get('role','')))
  ids=sorted({r['actor_id']for r in rows})
  save(D/('wave2-'+tag+'.csv'),encode(rows))
  save(D/('wave2-'+tag+'.ids'),('\n'.join(ids)+'\n').encode())
  print(tag,len(rows),len(ids),len(set(factions(k)[0]for k in ids)),collections.Counter(x.get('category')for x in rows))
 print('coverage',collections.Counter(factions(x['actor_id'])[0]for x in ready))
if __name__=='__main__':run()
