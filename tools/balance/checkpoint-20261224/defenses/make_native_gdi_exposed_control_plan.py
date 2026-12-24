import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
source = json.loads((here / "asset-plan-native-gdi-baseline-r2" / "plan.json").read_text(encoding="utf-8-sig"))
source.pop("sha256")

records = source["batches"][0]["records"]
if len(records) != 8 or any(r["actor_id"] != "td_gdi_guardtower" for r in records):
    raise ValueError("Expected the eight matched native GDI Guard Tower baseline cases")

for record in records:
    record["asset_defense_count"] = record["count"]
    record["count"] = 0
    record["role"] = "exposed-control"
    record["control"] = "no fixed defenses; same Barracks, attackers, orders, gaps and orientations"

source["sha256"] = hashlib.sha256(
    json.dumps(source, sort_keys=True, separators=(",", ":")).encode()
).hexdigest()

out = here / "asset-plan-native-gdi-exposed-control-r3"
out.mkdir(exist_ok=False)
(out / "plan.json").write_text(json.dumps(source, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("created matched exposed Barracks control:", len(records), "cases")
