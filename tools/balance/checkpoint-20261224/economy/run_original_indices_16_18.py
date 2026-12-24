from pathlib import Path
import sys
source = Path(r"C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy")
sys.path.insert(0, str(source / "tools" / "ai"))
import run_economy_starts as economy
economy.duel.REPO_ROOT = source
economy.duel.DEFAULT_MAP = source / "mods/cameo/maps/_ra_a-nuclear-winter.oramap"
economy.duel.TEMPLATE_MAP = source / "mods/cameo/maps/ai_duel_gate_20260928"
economy.duel.UNIT_GROUP_SEARCH = (source / "mods/cameo/rules", source / "mods/cameo/ContentPacks")
runtime = Path(r"C:/BALANCE_LAB\economy\runtime-lean")
output = Path(r"C:/BALANCE_LAB\economy\full-paired-indices16-18-20261224T0156Z")
output.mkdir(parents=True, exist_ok=True)
pairs = [(16, "protoss", "zerg"), (17, "wc2_humans", "wc2_orcs"), (18, "plymouth", "eden")]
for index, faction, opponent in pairs:
    try:
        economy.run(source, runtime, output, faction, opponent, False, None, index, full=True)
    except Exception as error:
        print(f"FAILED index={index} faction={faction} opponent={opponent} error={type(error).__name__}: {error}", flush=True)
print("Finished original paired indices 16-18", flush=True)