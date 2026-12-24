"""Keep both original ground stances and the naval-yard exemption exactly as authored."""
from mobile_changes import *
from cabal01 import p,plan
from split_patch import make
prior=prior_hashes('army-01','army-02','cabal-01')
c=part(text(p),'cabal_rocketcyborg',[('\tInherits@AUTOTARGET: ^AutoTargetAllAssaultMove','\tInherits@AUTOTARGET: ^AutoTargetGroundAssaultMove'),('\tArmor:\n\t\tType: Flak','\tAutoTargetPriority@AIR:\n\t\tValidTargets: Air\n\t\tInvalidTargets: NoAutoTarget\n\tArmor:\n\t\tType: Flak')])
save_delta('cabal-refinement',{p:c},prior)
folder=make('cabal-02',{p:(read(ROOT/'cabal-01'/'before'/p),read(mobile/p))},['cabal-01/resolved.json'],'Two CABAL actors only. Dissolver ground scanning and Rocket Cyborg airborne priority. Keeps both existing Rocket Cyborg ground stances. Trial, no integration.')
casefile(folder,plan())
