from mobile_changes import *
from role_pairs import matchrow
p='mods/cameo/ContentPacks/TiberianSun/CABAL/yaml/infantry.yaml';folder=ROOT/'cabal-01'
def plan():
 cases=[]
 for n in ('cabal_dissolver','cabal_rocketcyborg'):
  for v,cat in [('td_gdi_battletank','heavy'),('td_nod_lighttank','medium'),('td_gdi_minigunner','rifles'),('td_nod_minigunner','rifles'),('td_gdi_orca','air'),('td_nod_apacheattackhelicopter','air')]:
   anti=n=='cabal_rocketcyborg'
   status='counter' if cat=='rifles' or (cat=='air' and not anti) else 'intended'
   note='AttackMove. Confirm first damage on '+cat+', kill time and weakest remaining health. '
   if anti:note+='Air newly legal. Same ground weapon. Rifle screen must remain useful.'
   else:note+='Ground auto-acquisition only. Inspect healing while attacking, attack arc, dual armor and counter risk.'
   cases.append(matchrow(n,v,status,note,'base_no_upgrade',cat))
 return cases
def change():
 cases=plan();assert all(cases)
 prior=prior_hashes('army-01','army-02')
 t=text(p)
 t=part(t,'cabal_rocketcyborg',[('\tInherits@AUTOTARGET: ^AutoTargetGroundAssaultMove','\tInherits@AUTOTARGET: ^AutoTargetAllAssaultMove')])
 t=part(t,'cabal_dissolver',[('\tInherits@Template: ^HeavyInfantryTemplate\n','\tInherits@Template: ^HeavyInfantryTemplate\n\tInherits@AUTOTARGET: ^AutoTargetGroundAssaultMove\n')])
 save_delta('cabal-01',{p:t},prior)
 casefile(folder,cases)
if __name__=='__main__':change()
