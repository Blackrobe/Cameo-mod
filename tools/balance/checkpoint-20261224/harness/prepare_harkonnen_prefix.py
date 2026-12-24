"""Freeze Wave2-primary index 9 rounds 1-80 for the exact-seed Harkonnen fix check."""
from pathlib import Path

import arena_batch as h
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
OUT = HERE / "harkonnen-death-01-80-plan"
SOURCE = HERE / "wave2-primary-mixed-plan"
SOURCE_INDEX = 9
RECORD_COUNT = 80
HAZARDS = {"td_nod_chemicalrocketsoldier", "td_nod_apacheattackhelicopter"}


def main():
    locked.configure()
    source, checksum = h.read_plan(SOURCE)
    original = source["batches"][SOURCE_INDEX]
    records = original["records"][:RECORD_COUNT]
    h.require(len(records) == RECORD_COUNT, "The source batch does not contain 80 cases")
    h.require(not any(r["actor_id"] in HAZARDS or r["opponent"] in HAZARDS for r in records),
              "Apache or chemical depositor appears in the first-80 comparison")
    h.require([r["orientation"] for r in records[:4]] == [1, -1, 1, -1], "Pair controls are incomplete")
    h.require(any("harkonnen" in (r["actor_id"] + r["opponent"]) for r in records[68:76]),
              "Expected Harkonnen death-trigger control is missing")
    h.require(not OUT.exists(), "Prefix plan exists; refusing to overwrite")
    batch = dict(index=0, factions=["scrin", "scrin"], terrain="mixed", room_safe=False,
                 mixed=True, records=records)
    plan = dict(version=1, budget=source["budget"], batches=[batch], skipped=[],
                source_sha256=checksum, source_batch=SOURCE_INDEX, source_records=RECORD_COUNT,
                baseline_valid_prefix=72, seed=876000 + SOURCE_INDEX)
    plan["sha256"] = h.digest(plan)
    OUT.mkdir()
    h.dump(OUT / "plan.json", plan)
    print(f"frozen {RECORD_COUNT} rounds; first Apache-free boundary 80; "
          f"seed {876000 + SOURCE_INDEX}; source {checksum}; plan {plan['sha256']}")


if __name__ == "__main__":
    main()
