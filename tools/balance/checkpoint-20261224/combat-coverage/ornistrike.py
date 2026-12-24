"""Atreides palace crash. Isolate the support flight and supply its level-1 beacon."""
from mobile_changes import *
from corrino_trial import prior_names
folder='mods/cameo/ContentPacks/D2k/Atreides/yaml/'
ap=folder+'aircraft.yaml';bp=folder+'buildings.yaml'
label='ornistrike-01';base_unit='atreides_ornithopter';bomber=base_unit+'_bomber';host='atreides_palace'
flight="""# Palace flights use a scripted target and leave the map after one pass.
atreides_ornithopter_bomber:
\tInherits: ^AirstrikePlane
\tInherits@Armor: ^D2K_GeneralPurposeArmor
\tTooltip:
\t\tName: actor_atreides_ornithopter.name
\tValued:
\t\tCost: 1500
\tHealth:
\t\tHP: 50000
\tArmor:
\t\tType: Light
\tAircraft:
\t\tCruiseAltitude: 2160
\t\tSpeed: 224
\t\tTurnSpeed: 20
\t\tRepulsable: False
\tRenderSprites:
\t\tImage: ornithopter
\t\tPlayerPalette: player_rgba
\tSpawnActorOnDeath:
\t\tActor: atreides_ornithopter_husk
\tAttackBomber:
\t\tArmaments: bombs, gun
\t\tFacingTolerance: 32
\tArmament@BOMBS:
\t\tName: bombs
\t\tWeapon: OrniBomb
\t\tLocalOffset: 0,-256,-128
\tArmament@GUN:
\t\tName: gun
\t\tWeapon: OrniGun
\t\tLocalOffset: 256,0,0
\tRejectsOrders:

"""
def prepare():
 prior=prior_hashes(*prior_names,'corrino-01','op2-crate-01','td-scout-01')
 assert not set(prior)&{ap,bp}
 a=text(ap);b=text(bp)
 marker='atreides_ornithopter_husk:\n';assert a.count(marker)==1 and bomber not in a
 a=a.replace(marker,flight+marker)
 b=part(b,host,[('\t\t\t1: '+base_unit+'\n','\t\t\t1: '+bomber+'\n'),('\t\tDisplayBeacon: True\n','\t\tDisplayBeacon: True\n\t\tBeaconPosters:\n\t\t\t1: airstrike\n')])
 save_delta(label,{ap:a,bp:b},prior)
if __name__=='__main__':prepare()
