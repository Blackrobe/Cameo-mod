"""A standalone MG field trial against the integrated Bazooka-only parent."""
from mobile_changes import *
from split_patch import make
f='mods/cameo/ContentPacks/ArmyMen/yaml/'
p=f+'infantry.yaml';w=f+'weapons.yaml'
def prepare():
 prior=prior_hashes('army-01','army-02','cabal-01','cabal-refinement','harkonnen-death-01')
 original=ROOT/'army-01'/'before';current=ROOT/'army-02'/'candidate'
 old=ROOT/'army-bazooka-tooltip'/'after'/p
 integrated={p:json.loads(read(base/'foreman/intake/army-bazooka-01/applied.json'))['paths'][p]['after']}
 assert h(read(old))==integrated[p]
 assert all(read(current/q)==read(pathsafe(q))for q in (p,w))
 t=part(text(w),'armymen_machinegunner_field',[
  ('\t\t\tScout: 50\n','\t\t\tScout: 32\n'),('\t\t\tScout: 8\n','\t\t\tScout: 5\n'),
  ('\t\tFriendlyFireSpread: 5\n','\t\tFriendlyFireSpread: 4\n'),
  ('\t\tRange: 0, 448, 736, 1088\n\t\tFalloff: 100, 100, 35, 0','\t\tRange: 0, 448, 896, 1280\n\t\tFalloff: 100, 100, 60, 0'),
  ('\t\t\tNone: 190\n\t\t\tFlak: 190','\t\t\tNone: 250\n\t\t\tFlak: 250')])
 save_delta('army-03-step',{w:t},prior)
 folder=make('army-03',{p:(read(old),read(mobile/p)),w:(read(original/w),read(mobile/w))},['../foreman/intake/army-bazooka-01/applied.json','army-02/provenance.json','native/army-02-00/index.json','native/army-02-01/index.json'],'Field MG trial against the isolated integration parent after Bazooka text. No aircraft or CABAL changes. No approval to integrate.',integrated=integrated)
 hashes={}
 for q in (p,w):
  save_copy(folder,'current',q,read(current/q));save_copy(folder,'candidate',q,read(pathsafe(q)))
  hashes[q]={'base':h(read(folder/'before'/q)),'current':h(read(current/q)),'candidate':h(read(pathsafe(q)))}
 for q in ['ids.txt','pairs.csv','subject-overrides.csv']:write_new(folder/q,read(ROOT/'army-02'/q))
 write_new(folder/'from-02.patch',read(ROOT/'army-03-step/change.patch'))
 write_new(folder/'provenance.json',(json.dumps(dict(files=hashes,full=h(read(folder/'change.patch')),increment=h(read(folder/'from-02.patch')),pairs=h(read(folder/'pairs.csv')),subjects=['army_machinegunner'],test='Match previous locked 871030 GDI and 871031 Nod. 32 starts. Preserve the counter classes and record both survivor floors.',stage='trial only'),indent=2)+'\n').encode())
 assert b'army_bazooka'not in read(folder/'change.patch')and b'Description:'not in read(folder/'change.patch')
def check():
 from scoped_resolution import resolve,emit
 rs,delta=resolve('army-03',['army_bazooka','army_machinegunner'],new_weapons=['armymen_machinegunner_field'])
 pre=json.loads(read(ROOT/'army-02/resolved.json'))
 for n,v in delta['actor_changes'].items():assert v==pre['actor_changes'][n]
 assert rs.resolve('army_machinegunner').get('Armament@GARRISONED','Weapon')=='armymen_machinegunner_machinegun'
 gun=delta['additions']['armymen_machinegunner_field']
 assert gun['Warhead@Bullet_Medium_Flat']['InvalidTargets']=='Air, Infantry'
 wh=gun['Warhead@Infantry']
 assert wh['ValidTargets']=='Infantry'and wh['InvalidTargets']=='Air'
 assert wh['Versus']['None']==wh['Versus']['Flak']=='250'
 assert int(wh['Range'].split(',')[-1])*int(wh['FriendlyFireSpread'])//100==51
 delta['approved_parent_actor']=delta['actor_changes'].pop('army_bazooka')
 emit('army-03',delta)
if __name__=='__main__':
 if len(sys.argv)<2:prepare()
 check()
