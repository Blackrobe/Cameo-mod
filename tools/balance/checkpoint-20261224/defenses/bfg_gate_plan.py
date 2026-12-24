import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
record = {
    "actor_id": "steelconsortium_bfg10000",
    "opponent": "td_gdi_barracks",
    "role": "intended",
    "count": 1,
    "enemy_count": 1,
    "cost": 10000,
    "enemy_cost": 2000,
    "kind": "def",
    "enemy_kind": "bld",
    "hp": 1000000,
    "enemy_hp": 200000,
    "subject_cap": 1,
    "opponent_cap": 1,
    "spend_gap_pct": 400.0,
}
plan = {
    "version": 1,
    "budget": 12000,
    "batches": [{
        "index": 0,
        "factions": ["td_gdi", "steelconsortium"],
        "terrain": "land",
        "room_safe": False,
        "records": [record],
    }],
}
plan["sha256"] = hashlib.sha256(
    json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
).hexdigest()
(here / "bfg-gate-plan" ).mkdir(exist_ok=False)
(here / "bfg-gate-plan" / "plan.json").write_text(
    json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
print("created one-case BFG gate plan")
