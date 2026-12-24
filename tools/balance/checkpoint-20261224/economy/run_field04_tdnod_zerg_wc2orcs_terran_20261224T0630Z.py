from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys
root = Path("C:/BALANCE_LAB")
source = Path("C:/BUILDUSER/repo/Cameo-mod-worktrees/balance-20261224-economy")
sys.path.insert(0, str(source / "tools" / "ai"))
import run_economy_starts as economy
economy.duel.REPO_ROOT = source
economy.duel.DEFAULT_MAP = source / "mods" / "cameo" / "maps" / "Border Duel.oramap"
economy.duel.TEMPLATE_MAP = source / "mods" / "cameo" / "maps" / "ai_duel_gate_20260928"
economy.duel.UNIT_GROUP_SEARCH = (source / "mods" / "cameo" / "rules", source / "mods" / "cameo" / "ContentPacks")
runtime = root / "foreman" / "runtime-field-build-04"
runtime_proof = root / "foreman" / "field-build-04" / "runtime-proof.json"
output = root / "economy" / "field04-tdnod-zerg-wc2orcs-terran-20261224T0630Z"
planned = [
    {"index": 41, "faction": "td_nod", "opponent": "zerg", "reverse": False, "map": "Border Duel.oramap"},
    {"index": 42, "faction": "td_nod", "opponent": "zerg", "reverse": True, "map": "Border Duel.oramap"},
    {"index": 43, "faction": "wc2_orcs", "opponent": "terran", "reverse": False, "map": "Border Duel.oramap"},
    {"index": 44, "faction": "wc2_orcs", "opponent": "terran", "reverse": True, "map": "Border Duel.oramap"},
]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
if output.exists():
    raise FileExistsError(output)
output.mkdir(parents=True)
rp = json.loads(runtime_proof.read_text(encoding="utf-8"))
dll = hashlib.sha256()
for f in sorted(runtime.glob("OpenRA*.dll")):
    dll.update(f.name.encode() + b"\0" + f.read_bytes())
dll_hash = dll.hexdigest()
if dll_hash != rp.get("dll"):
    raise ValueError("field04 aggregate DLL mismatch")
manifest = {
    "classification": "natural full hard-bot reciprocal match series; assistance must be reported separately",
    "started_utc": datetime.now(timezone.utc).isoformat(),
    "source": str(source),
    "runtime": str(runtime),
    "runtime_proof": str(runtime_proof),
    "runtime_proof_sha256": sha(runtime_proof),
    "runtime_aggregate_dll_sha256": dll_hash,
    "common_dll_sha256": sha(runtime / "OpenRA.Mods.Common.dll"),
    "candidate_manifest_sha256": rp.get("manifest"),
    "map": str(economy.duel.DEFAULT_MAP),
    "map_sha256": sha(economy.duel.DEFAULT_MAP),
    "planned": planned,
    "completed": [],
    "driver_script": __file__,
    "driver_script_sha256": sha(Path(__file__)),
}
(output / "launch-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
for item in planned:
    proof = economy.run(source, runtime, output, item["faction"], item["opponent"], item["reverse"], None, item["index"], full=True)
    manifest["completed"].append(proof)
    manifest["updated_utc"] = datetime.now(timezone.utc).isoformat()
    (output / "launch-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, indent=2), flush=True)
