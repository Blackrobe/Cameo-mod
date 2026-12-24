from pathlib import Path
import sys
source=Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0,str(source/'tools'/'ai'))
import run_economy_starts as economy
economy.duel.REPO_ROOT=source
economy.duel.DEFAULT_MAP=source/'mods/cameo/maps/_ra_a-nuclear-winter.oramap'
economy.duel.TEMPLATE_MAP=source/'mods/cameo/maps/ai_duel_gate_20260928'
economy.duel.UNIT_GROUP_SEARCH=(source/'mods/cameo/rules',source/'mods/cameo/ContentPacks')
root=Path(r'C:/BALANCE_LAB')
runtime=root/'economy/runtime-op2-private-20261224T0318Z'
output=root/'economy/full-plymouth-eden-op2-candidate-20261224T0354Z'
output.mkdir(parents=True,exist_ok=False)
proof=economy.run(source,runtime,output,'plymouth','eden',False,None,18,full=True)
print(proof,flush=True)