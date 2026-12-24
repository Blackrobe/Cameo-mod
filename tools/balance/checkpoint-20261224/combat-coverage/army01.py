from scoped import *
prefix='mods/cameo/ContentPacks/ArmyMen/yaml/'
i=prefix+'infantry.yaml';a=prefix+'aircraft.yaml';w=prefix+'weapons.yaml'
inf=text(i);air=text(a);wp=text(w)
inf=part(inf,'army_bazooka',[('Description: template_scout_infantry.description','Description: actor_e3.description')])
inf=part(inf,'army_machinegunner',[
 ('\tHealth:\n\t\tHP: 19000','\tHealth:\n\t\tHP: 36000\n\tRevealsShroud:\n\t\tRange: 7c0'),
 ('\tArmament@PRIMARY:\n\t\tWeapon: armymen_machinegunner_machinegun','\tArmament@PRIMARY:\n\t\tWeapon: armymen_machinegunner_field'),
 ('FacingTolerance: 0','FacingTolerance: 8')])
for who in ('army_biplane','army_plane'):
 air=part(air,who,[('\tInherits@eject: ^AircraftEjectOnDeath\n','\tInherits@eject: ^AircraftEjectOnDeath\n\tAutoTargetPriority@VEHICLE:\n\t\tValidTargets: Vehicle\n')])
assert wp.count('\narmymen_glass_laser:')==1 and 'armymen_machinegunner_field'not in wp
wp=wp.replace('\narmymen_glass_laser:',"""
# Field gun only. Keep the garrison's firing profile unchanged.
armymen_machinegunner_field:
	Inherits: armymen_machinegunner_machinegun
	Warhead@Bullet_Medium_Flat:
		Versus:
			None: 220
			Flak: 220
			Scout: 70
			Light: 46
			Medium: 20
			Heavy: 15
			Superheavy: 12
		PercentageVersus:
			Scout: 8
			Light: 6
			Medium: 3
			Heavy: 2
			Superheavy: 1

armymen_glass_laser:""")
save_delta('army-01',{i:inf,a:air,w:wp})
