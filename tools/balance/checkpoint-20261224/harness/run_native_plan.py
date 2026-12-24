"""Run an owner-locked plan with captured native stance getters on both sides."""
import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
RECORDS = []
PLAN_SHA = ""
RUN_SEED = 0
EXPECTED_RULES = ""
TEMPLATE_PATH = HERE / "arena_mixed_pursuit.lua"
TEMPLATE_SHA = ""


def render(cases, rooms=1):
    h.require(rooms == 1, "Native-order trace requires serial owner rooms")
    h.require(len(cases) == len(RECORDS), "Trace fixture count differs from plan")
    traced = []
    for case, record in zip(cases, RECORDS):
        h.require(case == m.fixture(record), "Base fixture differs from frozen plan")
        a = record.get("subject_stance", "AttackAnything")
        b = record.get("opponent_stance", "fixed" if record["enemy_kind"] in ("bld", "def") else "AttackAnything")
        traced.append(case + [a, b])
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    h.require(template.count("FIXTURES") == 1, "Native stance trace template changed")
    return template.replace("FIXTURES", json.dumps(traced).replace("[", "{").replace("]", "}"))


def validate(args, original_validate):
    original_validate(args)
    setup = h.load(args.out / "setup.json")
    receipt = h.load(args.out / "receipt.json")
    h.require(setup["plan_sha256"] == PLAN_SHA and setup["seed"] == RUN_SEED,
              "Native-order run differs from frozen plan or seed")
    h.require(setup["rules_hash"] == EXPECTED_RULES, "Native-order candidate rules hash mismatch")
    log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
    native = [line for line in log.splitlines() if line.startswith("TRACE_NATIVE_STANCE ")]
    applied = [line for line in log.splitlines() if line.startswith("TRACE_STANCE ")]
    unavailable = [line for line in log.splitlines() if line.startswith("TRACE_NATIVE_STANCE_UNAVAILABLE ")]
    times = [line for line in log.splitlines() if line.startswith("TRACE_TIME ")]
    expected, expected_unavailable = [], []
    for index, record in enumerate(RECORDS, 1):
        for side, count, stance in (("A", record["count"], record.get("subject_stance", "AttackAnything")),
                                    ("B", record["enemy_count"], record.get("opponent_stance",
                                     "fixed" if record["enemy_kind"] in ("bld", "def") else "AttackAnything"))):
            if stance == "fixed":
                h.require(side == "B" and record["enemy_kind"] in ("bld", "def"),
                          f"Invalid fixed target stance at round {index}")
                continue
            for unit in range(1, count + 1):
                if stance in ("missing", "unavailable"):
                    actor_id = record["actor_id"] if side == "A" else record["opponent"]
                    reason = "getter-nil" if stance == "unavailable" else "property-absent"
                    expected_unavailable.append((index, side, unit, actor_id, reason))
                else:
                    expected.append((index, side, unit, stance))
    h.require(len(native) == len(applied) == len(expected), "Incomplete native stance receipts")
    for native_line, applied_line, (round_index, side, unit, desired) in zip(native, applied, expected):
        _, native_data = native_line.split(" ", 1)
        native_index, native_side, native_unit, native_stance = native_data.split(",")
        _, applied_data = applied_line.split(" ", 1)
        index, got_side, got_unit, captured, actual = applied_data.split(",")
        key = (round_index, side, unit)
        h.require((int(native_index), native_side, int(native_unit)) == key and
                  (int(index), got_side, int(got_unit)) == key, "Native stance trace order mismatch")
        h.require(native_stance == captured and actual == desired,
                  f"Native/applied stance mismatch at {key}: {native_stance}/{captured}/{actual}")
        if desired == "AttackAnything":
            h.require(native_stance == "AttackAnything", f"Expected native AttackAnything at {key}")
    h.require(len(unavailable) == len(expected_unavailable), "Incomplete unavailable-stance receipts")
    for line, expected_key in zip(unavailable, expected_unavailable):
        _, data = line.split(" ", 1)
        index, side, unit, actor_id, reason = data.split(",")
        h.require((int(index), side, int(unit), actor_id, reason) == expected_key,
                  f"Unavailable-stance receipt mismatch at {expected_key}")
    h.require(len(times) >= len(RECORDS), "Missing end-state trace")
    h.dump(args.out / "stance-validation.json", dict(status="verified", seed=RUN_SEED,
        plan_sha256=PLAN_SHA, stance_unit_receipts=len(native), end_state_samples=len(times),
        unavailable_stance_receipts=len(unavailable),
        template_path=str(TEMPLATE_PATH), template_sha256=TEMPLATE_SHA,
        expected_rules_hash=EXPECTED_RULES, actual_rules_hash=setup["rules_hash"],
        dll_hash=setup["dll_hash"]))
    print(f"native stance verified: {len(native)} units, {len(unavailable)} explicit unavailable-getter receipts, "
          f"{len(times)} end-state samples")


def main():
    global RECORDS, PLAN_SHA, RUN_SEED, EXPECTED_RULES, TEMPLATE_PATH, TEMPLATE_SHA
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="Frozen mixed plan folder name")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dev", type=Path, required=True)
    parser.add_argument("--rules", required=True)
    parser.add_argument("--template", type=Path, default=Path("arena_mixed_pursuit.lua"),
                        help="Harness Lua template; standard template is pinned by default")
    args = parser.parse_args()
    locked.configure()
    base_validate = h.validate
    h.validate = lambda run_args: validate(run_args, base_validate)
    h.render = render
    plan_dir = (HERE / args.plan).resolve()
    plan, PLAN_SHA = h.read_plan(plan_dir)
    h.require(len(plan["batches"]) == 1, "Expected one owner-locked game")
    RECORDS = plan["batches"][0]["records"]
    h.require(RECORDS, "Plan has no records")
    RUN_SEED, EXPECTED_RULES = args.seed, args.rules
    TEMPLATE_PATH = args.template.resolve() if args.template.is_absolute() else (HERE / args.template).resolve()
    h.require(TEMPLATE_PATH.is_relative_to(HERE) and TEMPLATE_PATH.is_file(),
              "Lua template must be a file within the harness directory")
    TEMPLATE_SHA = hashlib.sha256(TEMPLATE_PATH.read_bytes()).hexdigest()
    out = args.out.resolve()
    h.require(not out.exists(), f"Output exists; refusing to overwrite: {out}")
    h.arena.DEV = args.dev.resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash == EXPECTED_RULES, "Candidate runtime fingerprint differs from requested rules")
    h.dump(out.with_name(out.name + ".provenance.json"), dict(
        plan_dir=str(plan_dir), plan_sha256=PLAN_SHA, seed=RUN_SEED,
        runtime=str(h.arena.DEV), rules_hash=rules_hash, dll_hash=dll_hash,
        rounds=len(RECORDS), native_stance=True, rng_orders_added=False,
        template_path=str(TEMPLATE_PATH), template_sha256=TEMPLATE_SHA))
    h.run(SimpleNamespace(plan=plan_dir, batch=0, seed=RUN_SEED, out=out, rooms=1))
    receipt = h.load(out / "receipt.json")
    print(f"validated {len(RECORDS)} native-order cases; {receipt['active_seconds']} active seconds; output {out}")


if __name__ == "__main__":
    main()
