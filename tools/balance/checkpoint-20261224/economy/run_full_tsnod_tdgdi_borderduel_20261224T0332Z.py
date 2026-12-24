from pathlib import Path
import sys
source=Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0,str(source/'tools'/'ai'))
import run_economy_starts as economy
economy.duel.REPO_ROOT=source
economy.duel.DEFAULT_MAP=source/'mods/cameo/maps/Border Duel.oramap'
economy.duel.TEMPLATE_MAP=source/'mods/cameo/maps/ai_duel_gate_20260928'
economy.duel.UNIT_GROUP_SEARCH=(source/'mods/cameo/rules',source/'mods/cameo/ContentPacks')
runtime=Path(r'C:/BALANCE_LAB\economy\runtime-field-build-01-private-20261224T0310Z')
output=Path(r'C:/BALANCE_LAB\economy\full-tsnod-tdgdi-borderduel-20261224T0332Z')
output.mkdir(parents=True,exist_ok=False)
proof=economy.run(source,runtime,output,'ts_nod','td_gdi',False,None,25,full=True)
print(proof,flush=True)