"""Record fixed-target fixture and order safeguards for curated batches."""
import hashlib
import json
from pathlib import Path

import mixed_batch as m
import arena_batch as h

HERE = Path(__file__).resolve().parent


def main():
    plan_dir = HERE / "calibration-02-mixed-plan"
    plan, checksum = h.read_plan(plan_dir)
    targets = []
    for batch in plan["batches"]:
        for record in batch["records"]:
            if record["actor_id"] == "terran_marauder" and record["opponent"] == "ts_gdi_powerplant":
                fixture = m.fixture(record)
                h.require(fixture[7] == "fixed", f"Power plant is not fixed in Lua fixture: {fixture}")
                targets.append(dict(batch=batch["index"], record=record, fixture=fixture))
    h.require(len(targets) == 4, f"Expected four mirrored power plant cases, found {len(targets)}")
    lua = (HERE / "arena_mixed.lua").read_text(encoding="utf-8")
    h.require('local space=(kind=="fixed" and 4 or 1)' in lua,
              "Fixed fixture does not receive 4-cell row spacing")
    h.require('if c[8]~="fixed" then for _,u in ipairs(right) do if not u.IsDead then u.AttackMove' in lua,
              "Fixed target AttackMove guard is missing")
    h.require('if c[7]~="fixed" then for _,u in ipairs(left) do if not u.IsDead then u.AttackMove' in lua,
              "Attacker AttackMove rule is missing")
    result = dict(status="verified", plan_sha256=checksum, fixed_target="ts_gdi_powerplant",
                  cases=targets, lua_sha256=hashlib.sha256(lua.encode()).hexdigest(),
                  fixture_kind="fixed", fixed_spacing_cells=4,
                  fixed_target_attackmove="suppressed", attacker_attackmove="issued")
    path = HERE / "calibration-02-fixed-target-preflight.json"
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"verified {len(targets)} fixed-target cases; plan {checksum}")


if __name__ == "__main__":
    main()
