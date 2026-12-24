"""Run a frozen Wave 3 pack with captured native AttackAnything stances."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
DEV = HERE / "lean-baseline"
EXPECTED_RULES_HASH = "d9bca9e2fa09800d"
RECORDS = []
PLAN_SHA = ""
RUN_SEED = 0


def render(cases, rooms=1):
    h.require(rooms == 1, "Wave 3 native-order trace uses one serial owner map")
    h.require(len(cases) == len(RECORDS) > 0, "Unexpected native-order round count")
    traced = []
    for case, record in zip(cases, RECORDS):
        h.require(case == m.fixture(record), "Base fixture differs from frozen Wave 3 plan")
        h.require(record["subject_stance"] == record["opponent_stance"] == "AttackAnything",
                  "Wave 3 plan requests non-native stance")
        traced.append(case + ["AttackAnything", "AttackAnything"])
    template = (HERE / "arena_mixed_pursuit.lua").read_text(encoding="utf-8")
    h.require(template.count("FIXTURES") == 1, "Native stance trace template changed")
    return template.replace("FIXTURES", json.dumps(traced).replace("[", "{").replace("]", "}"))


def validate(args, original_validate):
    original_validate(args)
    setup = h.load(args.out / "setup.json")
    receipt = h.load(args.out / "receipt.json")
    h.require(setup["plan_sha256"] == PLAN_SHA, "Unexpected Wave 3 plan")
    h.require(setup["seed"] == RUN_SEED, "Unexpected Wave 3 seed")
    h.require(setup["rules_hash"] == EXPECTED_RULES_HASH, "Wave 3 runtime rules changed")
    log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
    native = [line for line in log.splitlines() if line.startswith("TRACE_NATIVE_STANCE ")]
    applied = [line for line in log.splitlines() if line.startswith("TRACE_STANCE ")]
    times = [line for line in log.splitlines() if line.startswith("TRACE_TIME ")]
    expected = []
    for index, record in enumerate(RECORDS, 1):
        for side, count in (("A", record["count"]), ("B", record["enemy_count"])):
            for unit in range(1, count + 1):
                expected.append((index, side, unit))
    h.require(len(native) == len(applied) == len(expected), "Incomplete native stance proof")
    for native_line, applied_line, (round_index, side, unit) in zip(native, applied, expected):
        _, native_data = native_line.split(" ", 1)
        native_index, native_side, native_unit, native_stance = native_data.split(",")
        _, applied_data = applied_line.split(" ", 1)
        index, got_side, got_unit, captured, actual = applied_data.split(",")
        key = (round_index, side, unit)
        h.require((int(native_index), native_side, int(native_unit)) == key and
                  (int(index), got_side, int(got_unit)) == key, "Stance trace order mismatch")
        h.require(native_stance == captured == actual == "AttackAnything",
                  f"Native AttackAnything assertion failed at {key}: {native_stance}/{captured}/{actual}")
    h.require(len(times) >= len(RECORDS), "Missing Wave 3 end-state trace")
    h.dump(args.out / "stance-validation.json", dict(
        status="verified", plan_sha256=PLAN_SHA, seed=RUN_SEED,
        native_applied_unit_receipts=len(native), end_state_samples=len(times),
        stance="AttackAnything", factions=setup["factions"],
        rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"]))
    print(f"native AttackAnything verified: {len(native)} units, {len(times)} end-state samples")


def main():
    global RECORDS, PLAN_SHA, RUN_SEED, EXPECTED_RULES_HASH
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="Frozen plan directory name")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, default=DEV,
                        help="Private DEV runtime; defaults to the frozen baseline")
    parser.add_argument("--rules-hash", default="d9bca9e2fa09800d",
                        help="Expected rules fingerprint for this runtime")
    args = parser.parse_args()
    locked.configure()
    base_validate = h.validate
    h.validate = lambda run_args: validate(run_args, base_validate)
    h.render = render
    plan_dir = (HERE / args.plan).resolve()
    plan, PLAN_SHA = h.read_plan(plan_dir)
    h.require(len(plan["batches"]) == 1, "Expected one Wave 3 mixed-owner batch")
    RECORDS = plan["batches"][0]["records"]
    h.require(len(RECORDS) > 0, "Expected a nonempty native-order plan")
    RUN_SEED = args.seed
    out = args.out.resolve()
    h.require(not out.exists(), f"Output exists; refusing to overwrite: {out}")
    runtime = args.runtime.resolve()
    h.arena.DEV = runtime
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash == args.rules_hash, "Wave 3 runtime rules differ from expected fingerprint")
    EXPECTED_RULES_HASH = args.rules_hash
    h.dump(out.with_name(out.name + ".provenance.json"), dict(
        plan_dir=str(plan_dir), plan_sha256=PLAN_SHA, seed=args.seed, runtime=str(runtime),
        rules_hash=rules_hash, dll_hash=dll_hash, rounds=len(RECORDS),
        stance="captured and restored native AttackAnything on both sides", rng_orders_added=False))
    h.run(SimpleNamespace(plan=plan_dir, batch=0, seed=args.seed, out=out, rooms=1))
    receipt = h.load(out / "receipt.json")
    print(f"validated {len(RECORDS)} native-order cases; {receipt['active_seconds']} active seconds; output {out}")


if __name__ == "__main__":
    main()
