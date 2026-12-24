from check_ornistrike import *
a=overlays('ornistrike-02');b=overlays('ornistrike-03')
assert set(a.actors)==set(b.actors)and set(a.weapons)==set(b.weapons)
edits={}
ids=[n.lower()for n in b.actors if not n.startswith(('^','-','$'))]
for k in ids:
 u,v=({s.key:flat(s)for s in r.resolve(k).children}for r in [a,b])
 if u!=v:edits[k]=diff(u,v)
 if k==host:
  power=v['AirstrikePower@orni']
  for field in ['UnitTypes','SquadSizes','BeaconPosters','Names','Descriptions','Icons','Prerequisites']:assert power[field]['1']
  assert power['ClockSequence']=='clock'and power['BeaconPosters']['1']=='airstrike'
  assert v['ProduceActorPower@fremenguerilla']['Actors'].split(', ')==['atreides_fremen']*3
 if k==bomber:assert 'AttackBomber'in v
assert edits=={host:{'/AirstrikePower@orni/ClockSequence':[None,'clock']}},edits
emit('ornistrike-03',dict(parent='ornistrike-02',actors=len(ids),actor_changes=edits,scope='Full concrete actor tree comparison. Same manifest and no weapon file changed. No engine or driver launch.'))
print(edits)
