"""Native order comparison, stock armor/air and independent line counter, 36 pairs."""
from wave3 import *
GD='td_gdi_rocketsoldier';ND='td_nod_rocketsoldier';FO='forgotten_rocketinfantry';LT='latinsyndicate_tankkiller'
IX='ixian_twinrockettrooper';OR='ordos_antiairtrooper'
spec=[
 (GD,[T,NL,O],[L],[ND,B],'GDI 450 at normal Barracks with no targeting upgrade or Sonic replacement. Shared Titan, Orca Fighter and TS rifle. Repeat adverse Light Tank under actual AI. Peer Nod 390 and Army Flak 440.'),
 (ND,[T,GT,O],[L],[J],'Nod 390 before Chemical. Compare with GDI via reciprocal, Japan 400 and same price controls. Previous Defend Battle Tank uncertainty.'),
 (FO,[T,NL,O],[L],[LT,U],'Forgotten 300, no Chemical upgrade. TS stock missile. Compare Latin 270 and Asian 300. If the firing profile or owner conditions differ, withhold equivalent credit.'),
 (LT,[T,NL,O],[L],[U],'Latin Syndicate 270 standard ground and air launcher. Reciprocal Forgotten and Asian 300. Elite and extra effects stay outside stock price.'),
 (IX,[T,GT,O],[L],[OR,cb,U],'Ixian 600 unlocked Twin. Actual two field weapons against unchanged stock objectives, not evidence the technology was bought or existing infantry transformed. Compare 600 Corrino and separate 300 base controls.'),
 (OR,[T,GT,O],[L],[B,U],'Ordos 450 unlocked anti-air trooper. Separate ground and air weapons. Compare 440 Army and Asian 300, same objectives as stock. Separate queue availability from explicit spawn.'),
 (shock,[],[],[J],'Two 400 anti-armor infantry already measured against vehicles. Peer pricing only, no claim of anti-air.')]
def run(freeze=False):
 rows=pack(9,spec,'launcher-role-price',freeze)
if __name__=='__main__':run('save'in sys.argv)
