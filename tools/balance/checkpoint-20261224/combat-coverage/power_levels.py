"""Expand the full level dictionaries. A declared level is never counted as a proven activation."""
from decisionio import *
from collections import Counter
ctx=D/'power-evidence'
tags='Names Name Descriptions Description Prerequisites Icons Icon Conditions Actors UnitTypes DropItems SquadSizes Durations Duration LifeTime Weapons Weapon MissileWeapons ArmamentName CircleRanges TargetCircleRanges TargetCircleRange Cost Type Range'.split()
def at(o,k,i):
 v=o.get(k,'')
 if isinstance(v,dict):
  if k in ('ArmamentName','Type','Weapon','Name','Description','Range','TargetCircleRange','Cost','Duration','LifeTime'):return v.get('$','')
  return v.get(str(i),'')
 return v
def numbered(d,k):
 return {int(t)for t in d.get(k,{})if str(t).isdigit()}if isinstance(d.get(k),dict)else set()
def old(name):
 bef=ctx/(name+'.before.csv');live=D/(name+'.csv')
 if not bef.is_file():strict(bef,live.read_bytes())
 return readcsv(bef)
def excludes():
 hosts=jload(ctx/'host-resolved.json');scan=jload(ctx/'scan.json');assert not scan['unreadable']
 records=[]
 for n in ('powerproxy.parabombs','powerproxy.emp','powerproxy.sonarpulse','powerproxy.paratroopers','ra2caairp','ra2caairpv'):
  assert n in hosts
  kind='custom_or_mission_only'
  if n in ('powerproxy.parabombs','powerproxy.emp'):note='Only observed grant comes from casinocrate. Lobby spawner list at rules/world.yaml line 1379 excludes that crate. No static placement in shipped maps.'
  elif n.startswith('powerproxy.'):note='Active definition, no production, reachable grant or shipped map reference found.'
  else:note='Capturable airport and recoverable husk can grant this power on a map containing one. No literal placement found in the packaged maps or lobby production path.';kind='map_conditional'
  records.append(dict(actor_id=n,classification=kind,scope='Outside 95 acquired host traits',reason=note,reference='power-evidence/host-resolved.json|power-evidence/references.csv|power-evidence/scan.json',limit='386 shipped descriptors and scripts only. Dynamic names, custom maps and saves can expose additional hosts.'))
 strict(ctx/'exclusions.csv',encode_all(records))
def expand():
 z=json.loads(gzip.decompress((D/'utility-traits.json.gz').read_bytes()))
 p=old('powers');assert len(p)==len({x['power_id']for x in p})==95
 consumers=old('dependencies')
 li=[];refs=[];status=[];issues=Counter();wci={n.lower():n for n in W}
 for x in p:
  n=x['host_id'];trait=x['trait'];typ=trait.split('@')[0];o=z[n][trait];levels=sorted(set().union(*(numbered(o,k)for k in tags))or {1})
  problems=set();v0=[]
  for i in levels:
   v={k:at(o,k,i)for k in tags};warning=[]
   if i not in numbered(o,'Prerequisites'):warning.append('no_numbered_prerequisite')
   if i not in numbered(o,'Names'):warning.append('no_numbered_name')
   if i not in numbered(o,'Icons'):warning.append('no_numbered_icon')
   if i not in numbered(o,'Descriptions'):warning.append('no_numbered_description')
   if typ in ('AirstrikePower','ParatroopersPower'):
    for k in ('UnitTypes','SquadSizes')+ (('DropItems',)if typ=='ParatroopersPower'else ()):
     if i not in numbered(o,k):warning.append('missing_'+k)
   if typ=='SpawnActorPower'and not v['Actors']:warning.append('missing_actor')
   if typ.startswith('NukePower')and i not in numbered(o,'MissileWeapons'):warning.append('no_numbered_missile')
   if typ.startswith('DetonateWeaponPower')and i not in numbered(o,'Weapons'):warning.append('no_numbered_weapon')
   hostgun=''
   if typ=='FireArmamentPower':
    ar=v['ArmamentName']or 'superweapon'
    h=[a for a in arms(n)if ar in a.get('Name','primary')]
    if isinstance(o.get('ArmamentName'),dict):warning.append('nested_under_scalar_armament')
    hostgun=many(a['Weapon']+' ['+a.get('RequiresCondition','always')+']'for a in h)
    if not h:warning.append('unmatched_armament')
   plane_count=int(v['SquadSizes']or 0);drops=spl(v['DropItems'])
   for k in ('Actors','UnitTypes','DropItems','Weapons','Weapon','MissileWeapons')+ (('ArmamentName',)if typ=='FireArmamentPower'else ()):
    weapons='Weapon'in k or k=='ArmamentName'
    items=[a['Weapon']for a in h]if k=='ArmamentName'else spl(v[k])
    for item,c in Counter(items).items():
     ref=wci.get(item.lower())if weapons else (item.lower()if item.lower()in A else None)
     if not ref:warning.append('unresolved_'+k)
     if (typ=='AirstrikePower'and k=='UnitTypes'or typ=='ProduceActorPower'and k=='Actors')and item not in A:warning.append('case_sensitive_lookup')
     if k=='UnitTypes'and ref in A and 'Aircraft'not in traits(ref):warning.append('not_aircraft')
     count=plane_count if k=='UnitTypes' else c
     refs.append(dict(power_id=x['power_id'],host_id=n,trait=trait,level=i,field=k,raw=item,resolved=ref or '',kind='weapon'if weapons else 'actor',count=count,price_if_purchasable=price(ref) if not weapons and ref in eligible else '',primary_id=ref in fighters,source=x['source']))
   layer=dict(power_id=x['power_id'],host_id=n,trait=trait,level=i,name=v['Names']or v['Name'],description=v['Descriptions']or v['Description'],eligible_if=v['Prerequisites'],charge=x['charge'],requires=x['requires'],pause=x['pause'],units=v['UnitTypes'],planes=plane_count or '',drop_total=len(drops)or '',passengers_per_plane_max=((len(drops)+plane_count-1)//plane_count if plane_count and drops else ''),drop_items=v['DropItems'],actors=v['Actors'],weapons=v['Weapons']or v['Weapon']or v['MissileWeapons'],host_armaments=hostgun,conditions=v['Conditions'],duration=v['Durations']or v['Duration']or v['LifeTime'],radius=v['TargetCircleRanges']or v['TargetCircleRange']or v['CircleRanges']or v['Range'],cost=v['Cost'],review=many(warning),activation_status='untested',source=x['source'])
   li.append(layer);v0.append(layer);problems.update(warning)
  issues.update(problems)
  x.update(declared_levels=len(levels),level_ids=','.join(str(z)for z in levels),level_reviews=many(sorted(problems)),levels_source='power-evidence/levels.csv#'+x['power_id'],payload_source='power-evidence/payload-links.csv#'+x['power_id'],acquisition_note='Declared under an acquired provider. The host can be conditional and level availability requires separate proof.')
  x['levels_source']='power-evidence/levels-v2.csv#'+x['power_id']
  x['payload_source']='power-evidence/payload-links-v2.csv#'+x['power_id']
  if len(v0)==1:
   h=v0[0]
   for oldkey,newkey in [('prerequisites','eligible_if'),('duration','duration'),('weapon','weapons'),('cost','cost'),('grants','conditions')]:
    if not x[oldkey] and h[newkey]:x[oldkey]=h[newkey]
   if not x['delivers']:x['delivers']=many([h['actors'],h['units'],h['drop_items']])
  else:
   if not x['prerequisites']:x['prerequisites']=many('L'+str(j['level'])+' '+j['eligible_if']for j in v0 if j['eligible_if'])
 deps={(x['host'],x['child'],x['trait'])for x in consumers}
 added=[]
 for r in refs:
  child=r['resolved'];key=r['host_id'],child,r['trait']
  if r['kind']!='actor' or not child or key in deps:continue
  parent=next(x for x in p if x['power_id']==r['power_id'])
  added.append(dict(host=r['host_id'],child=child,trait=r['trait'],factions=parent['factions'],queue=field(A[child],'Buildable','Queue'),source=r['source'],primary_id=str(child in fighters)))
  deps.add(key)
 assert len({(x['power_id'],x['level'])for x in li})==len(li)
 assert sum(x['count']for x in refs if x['host_id']=='army_radio'and x['field']=='DropItems')==18
 assert not any(k.startswith('unresolved')or k.startswith('case_sensitive')for k in issues),issues
 strict(ctx/'levels-v2.csv',encode_all(li));strict(ctx/'payload-links-v2.csv',encode_all(refs))
 strict(ctx/'dependency-additions.csv',encode_all(added))
 print(len(p),len(li),len(refs),len(added),issues)
 if 'write'in sys.argv:
  for name,data in [('powers',p),('dependencies',consumers+added)]:
   f=D/(name+'.csv');raw=encode_all(data)
   assert f.read_bytes()in ((ctx/(name+'.before.csv')).read_bytes(),raw)
   save(f,raw)
if __name__=='__main__':excludes();expand()
