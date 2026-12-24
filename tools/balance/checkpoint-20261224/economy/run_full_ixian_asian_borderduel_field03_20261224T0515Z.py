from pathlib import Path
import sys
source=Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0,str(source/'tools'/'ai'))
import run_economy_starts as economy
economy.duel.REPO_ROOT=source
economy.duel.DEFAULT_MAP=source/'mods/cameo/maps/Border Duel.oramap'
economy.duel.TEMPLATE_MAP=source/'mods/cameo/maps/ai_duel_gate_20260928'
economy.duel.UNIT_GROUP_SEARCH=(source/'mods/cameo/rules',source/'mods/cameo/ContentPacks')
root=Path(r'C:/BALANCE_LAB')
runtime=root/'foreman/runtime-field-build-03'
output=root/'economy/full-ixian-asianalliance-borderduel-pair-field03-20261224T0515Z'
output.mkdir(parents=True,exist_ok=False)
for faction,opponent,reverse,index in [('ixian','asianalliance',False,35),('ixian','asianalliance',True,36)]:
    proof=economy.run(source,runtime,output,faction,opponent,reverse,None,index,full=True)
    print({'index':index,'faction':faction,'opponent':opponent,'reverse':reverse,'proof':proof},flush=True)
