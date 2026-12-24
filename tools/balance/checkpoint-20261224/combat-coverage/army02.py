"""Prepare exactly one controlled iteration of the Army Men field gun. No deployment."""
from scoped import *
import csv,io
prev=ROOT/'army-01'
out=ROOT/'army-02'
rec=json.loads(read(prev/'receipt.json'))
prior={p:v['after']for p,v in rec['files'].items()}
w=next(p for p in prior if p.endswith('/weapons.yaml'))
for p in prior:
 assert h(read(pathsafe(p)))==prior[p]==h(read(prev/'after'/p))
 assert h(read(prev/'before'/p))==rec['files'][p]['before'] and canon(read(prev/'before'/p))==canon(baseline(p))
wp=part(text(w),'armymen_machinegunner_field',[
 ('\tWarhead@Bullet_Medium_Flat:\n\t\tVersus:\n\t\t\tNone: 220\n\t\t\tFlak: 220\n\t\t\tScout: 70',"""	ReloadDelay: 14
	Burst: 3
	BurstDelays: 2
	Warhead@Concrete:
		Damage: 12
	Warhead@Bullet_Medium_Flat:
		InvalidTargets: Air, Infantry
		Damage: 5160
		Versus:
			Scout: 50"""),
 ('\t\t\tSuperheavy: 1\n',"""			Superheavy: 1
	Warhead@Infantry: AreaDamage
		ValidTargets: Infantry
		InvalidTargets: Air
		ValidRelationships: Ally, Neutral, Enemy
		FriendlyFireDamage: 50
		FriendlyFireSpread: 5
		DamageTypes: Prone75Percent, TriggerProne, ExplosionDeath
		Damage: 12000
		Range: 0, 448, 736, 1088
		Falloff: 100, 100, 35, 0
		Versus:
			None: 190
			Flak: 190
			Plate: 65
			Heroic: 38
			Scout: 20
			Light: 20
			Medium: 9
			Heavy: 7
			Superheavy: 5
			CyborgLight: 63
			CyborgMedium: 50
			CyborgHeavy: 44
			CyborgHeroic: 30
			AntiAirInfantry: 75
			Shield: 65
			HAZMAT: 43
			COMPOSITE: 18
			BLAST: 29
			REFLECTOR: 30
			ARMOR: 30
""")])
save_delta('army-02',{w:wp},prior)
def proof():
 triple={};patch=b''
 for p in sorted(prior):
  stages={'base':read(prev/'before'/p),'current':read(prev/'after'/p),'candidate':read(pathsafe(p))}
  assert (stages['current']!=stages['candidate'])==(p==w)
  for name,b in stages.items():
   path=out/name/p
   path.parent.mkdir(parents=True,exist_ok=True)
   write_new(path,b)
  triple[p]={name:h(b)for name,b in stages.items()}
  patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,canon(stages['base']).splitlines(keepends=True),canon(stages['candidate']).splitlines(keepends=True),('a/'+p).encode(),('b/'+p).encode()))
 write_new(out/'base-to-02.patch',patch)
 git('apply','--check','--reverse',str(out/'base-to-02.patch'))
 entry=[z for z in csv.DictReader((prev/'pairs.csv').read_text().splitlines())if z['actor_id']=='army_machinegunner']
 assert len(entry)==8
 s=io.StringIO(newline='');wr=csv.DictWriter(s,fieldnames=list(entry[0]),lineterminator='\n');wr.writeheader();wr.writerows(entry)
 write_new(out/'pairs.csv',s.getvalue().encode())
 write_new(out/'ids.txt',b'army_machinegunner\n')
 write_new(out/'subject-overrides.csv',read(prev/'subject-overrides.csv'))
 write_new(out/'provenance.json',json.dumps(dict(files=triple,old=rec['patch'],full=h(patch),increment=h(read(out/'change.patch')),pairs=h(read(out/'pairs.csv')),changed=['army_machinegunner'],status='trial-only',checked_reverse=True),indent=2).encode())
proof()
