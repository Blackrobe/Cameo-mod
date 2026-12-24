"""Run the frozen default-stance candidate with exact per-side stance receipts."""
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
PLAN = HERE / "default-01-mixed-plan-v2"
BASELINE = HERE / "default-01-baseline-seed-880301"
OUT = HERE / "default-01-candidate-seed-880301"
DEV = HERE / "lean-baseline"
SEED = 880301
RECORDS = []


def render(cases, rooms=1):
    h.require(rooms == 1, "Default stance trace requires one serial owner map")
    h.require(len(cases) == len(RECORDS) == 144, "Default stance cases changed")
    traced = []
    for case, record in zip(cases, RECORDS):
        h.require(case == m.fixture(record), "Base fixture differs from frozen plan")
        traced.append(case + [record["subject_stance"], record["opponent_stance"]])
    template = (HERE / "arena_mixed_pursuit.lua").read_text(encoding="utf-8")
    h.require(template.count("FIXTURES") == 1, "Pursuit trace template changed")
    return template.replace("FIXTURES", json.dumps(traced).replace("[", "{").replace("]", "}"))


def validate(args, original_validate):
    original_validate(args)
    out = args.out.resolve()
    setup = h.load(out / "setup.json")
    base = h.load(BASELINE / "setup.json")
    h.require(setup["plan_sha256"] == base["plan_sha256"], "Candidate plan differs from baseline")
    h.require(setup["seed"] == base["seed"] == SEED, "Candidate seed differs from baseline")
    h.require(setup["fixtures_sha256"] == base["fixtures_sha256"], "Candidate base fixtures differ")
    h.require(setup["factions"] == base["factions"], "Candidate owner factions differ")
    h.require(setup["rules_hash"] == base["rules_hash"] and setup["dll_hash"] == base["dll_hash"],
              "Candidate changed gameplay rules or engine DLLs")
    h.require({k: v for k, v in setup["map_hashes"].items() if k != "test.lua"} ==
              {k: v for k, v in base["map_hashes"].items() if k != "test.lua"},
              "Candidate map differs outside the stance script")

    receipt = h.load(out / "receipt.json")
    log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
    native_lines = [line for line in log.splitlines() if line.startswith("TRACE_NATIVE_STANCE ")]
    stance_lines = [line for line in log.splitlines() if line.startswith("TRACE_STANCE ")]
    expected_native, expected_stance = [], []
    for index, record in enumerate(RECORDS, 1):
        for side, count, desired in (("A", record["count"], record["subject_stance"]),
                                     ("B", record["enemy_count"], record["opponent_stance"])):
            if desired == "fixed":
                h.require(side == "B" and record["enemy_kind"] in ("bld", "def"),
                          f"Invalid fixed stance at round {index}")
                continue
            for unit in range(1, count + 1):
                expected_native.append((index, side, unit))
                expected_stance.append((index, side, unit, desired))

    h.require(len(native_lines) == len(expected_native), "Missing native stance getter receipts")
    h.require(len(stance_lines) == len(expected_stance), "Missing applied stance getter receipts")
    for line, (round_index, side, unit) in zip(native_lines, expected_native):
        _, data = line.split(" ", 1)
        index, got_side, got_unit, native = data.split(",")
        h.require((int(index), got_side, int(got_unit)) == (round_index, side, unit),
                  "Native stance receipts are out of order")
        h.require(native in ("AttackAnything", "Defend", "ReturnFire", "HoldFire"),
                  f"Unexpected native stance {native}")
    for line, (round_index, side, unit, desired) in zip(stance_lines, expected_stance):
        _, data = line.split(" ", 1)
        index, got_side, got_unit, native, actual = data.split(",")
        h.require((int(index), got_side, int(got_unit), actual) ==
                  (round_index, side, unit, desired), "Applied stance getter mismatch")
        if desired == "AttackAnything":
            h.require(native == "AttackAnything", "Automatic native stance was not AttackAnything")

    print(f"native/applied stance receipts verified: {len(native_lines)} units; "
          f"baseline-compatible fixtures, factions, rules and map")


def main():
    global RECORDS
    locked.configure()
    base_validate = h.validate
    h.validate = lambda args: validate(args, base_validate)
    h.render = render
    plan, checksum = h.read_plan(PLAN)
    h.require(len(plan["batches"]) == 1, "Unexpected default-stance batch count")
    RECORDS = plan["batches"][0]["records"]
    h.require(len(RECORDS) == 144, "Unexpected default-stance round count")
    h.require(not OUT.exists(), "Candidate output exists; refusing overwrite")
    base = h.load(BASELINE / "setup.json")
    h.require(base["plan_sha256"] == checksum and base["seed"] == SEED,
              "Baseline does not match this frozen plan and seed")
    h.arena.DEV = DEV.resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require((rules_hash, dll_hash) == (base["rules_hash"], base["dll_hash"]),
              "Candidate runtime does not match baseline fingerprint")
    h.dump(OUT.with_name(OUT.name + ".provenance.json"), dict(
        plan_sha256=checksum, batch=0, seed=SEED, runtime=str(DEV.resolve()),
        rules_hash=rules_hash, dll_hash=dll_hash, baseline=str(BASELINE),
        stance_source="frozen per-side stance rows; capture native getters before HoldFire",
        fixture_sha256=base["fixtures_sha256"], rng_orders_added=False))
    h.run(SimpleNamespace(plan=PLAN, batch=0, seed=SEED, out=OUT, rooms=1))
    receipt = h.load(OUT / "receipt.json")
    print(f"validated 144 stance cases; {receipt['active_seconds']} active seconds; output {OUT}")


if __name__ == "__main__":
    main()
