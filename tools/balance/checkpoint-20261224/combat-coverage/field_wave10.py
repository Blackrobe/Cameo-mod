from wave3 import *
EL='ts_nod_elitecadre';AL='asianalliance_alligator';CV='cabal_ravager';CF='cabal_cyborgreaper';CB='cabal_rocketcyborg';CE='cabal_eliminator800';CL='cabal_dissolver';FF='ts_gdi_falconenforcer';JJ='ts_gdi_jumpjetinfantry';HM='ts_gdi_hovermlrs';FS='asianalliance_flametank';LY='asianalliance_lynxtank';TT='ts_nod_ticktank';CO='scrin_corrupter';SK='scrin_seeker';AB='tkm_abrams';IT='ixian_kodatank';FB='td_nod_flametank'
S10=[buzz,CO,EL,AL,CE,JJ,FS,CB,FB]
S11=[dev,SK,CL,CF,FF,HM,LY,TT,AB,CV]

TECH='tkm_technical';SH='scrin_shard_walker';WR='ts_gdi_wolverine';RA='ra1_allies_rifleinfantry';SOV='ra1_soviets_rifleinfantry';FL='asianalliance_flametrooper';AM='army_grunt';RH='tkm_rifleman';BR='ts_gdi_riottrooper'
def packs():
 g10=[
 (buzz,[GL,L,B,S1],[GH],[AL],'Portal-only 120 melee anti-infantry. Include partial armor launcher exposure. Humvee has one-way access by design. Structure immunity separate.'),
 (CO,[GL,L,B],[GT,S1],[CV],'1150 corrosive assault. Compare heavier CABAL plasma infantry and structure attacker. Repair remains enabled among allies. Directed buildings, direct Flame Tank role peer and repair output remain separate.'),
 (CE,[GL,L,GH,GO],[GT],[EL],'1450 anti-infantry, light and aircraft. Generalist strength across three roles is intentional. Heavy vehicle weakness. Look for actual aircraft fire, keep detection and upgrades separate.'),
 (CV,[GL,L,GH,GT],[GO],[dev],'1500 heavy plasma assault. Allow genuine overlaps against rifle, scouts and armor. Air should respond. Actual building and neutron upgrade usage separate.'),
 (AL,[GL,L,GH,WR],[GO],[AM],'300 organic bite. Both infantry and vehicle access. Air is a one-way weakness. Compare actual contact versus basic Army infantry, plus reciprocal Buzzers. Defense job needs another route.'),
 (EL,[GL,L,GH,O],[GT,dev],[],'435 radar-gated generalist. Broad Infantry, Light and air is deliberate. Keep heavy exposure separate from the untested siege weakness. No automatic price change for breadth.')]
 g11=[
 (SK,[GH,NB,WR,GO],[S1],[HM],'650 light-vehicle and air hunter. Native orders after HoldFire. Test both TD scouts, Wolverine and Orca. Detection and actual hover mobility need separate evidence.'),
 (dev,[GT,T,NL],[U,S1],[AB],'1250 uncharged anti-armor. Do not infer Tiberium activation here. Two launcher lines plus Abrams. Prior Technical and Recon results hinge on their guns and are excluded as positive controls.'),
 (HM,[GT,NL,GH,GO],[GL],[CF],'900 radar vehicle. Same Humvee and Orca as Seeker, two tanks plus real rifle decline. No claim of amphibious play.'),
 (FF,[GT,NL,GH,GO],[GL],[CE],'1322 infantry effective against vehicles and aircraft. Use two tanks, scout and aircraft. Rifle is an investigation, not a tooltip statement. No railgun or airborne assumptions.'),
 (CF,[GT,NL,GH,GO],[GL],[SK],'1100 multi-role cyborg walker. Match two armored lines, scout and air. Test self-acquisition. Do not credit crowd control from a single weapon or give infantry vulnerability credit without checking trap nets.'),
 (AB,[WR,NB,GH],[S1,G1],['harkonnen_combat_tank'],'1000 NATO armor. Check three light vehicles, two launcher counters, Harkonnen same role and reciprocal Devourer. Verify observation post and branch outside the arena.')]
 return {10:(g10,'field-assault'),11:(g11,'field-vehicle')}
def run(num,save=False):
 q,tag=packs()[num];return pack(num,q,tag,save)
if __name__=='__main__':
 for p in (10,11):run(p,'save'in sys.argv)
