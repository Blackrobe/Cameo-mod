"""Run same-seed Corrino candidate with subjects on AttackAnything and trace pursuit."""
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
PLAN = HERE / "corrino-01-mixed-plan"
DEV = HERE / "corrino-01-candidate-dev-v2"
OUT = HERE / "corrino-01-candidate-pursuit-seed-880201"
SEED = 880201
RECORDS = []


def render(cases, rooms=1):
    h.require(rooms == 1, "Pursuit trace uses the locked serial owner map")
    template = (HERE / "arena_mixed_pursuit.lua").read_text(encoding="utf-8")
    h.require(template.count("FIXTURES") == 1, "Pursuit trace template changed")
    records = RECORDS
    h.require(len(cases) == len(records) == 48, "Unexpected traced Corrino cases")
    traced = []
    for case, record in zip(cases, records):
        h.require(case == m.fixture(record), "Base Corrino fixture differs from frozen plan")
        opponent_stance = "fixed" if record["enemy_kind"] in ("bld", "def") else "Defend"
        traced.append(case + ["AttackAnything", opponent_stance])
    return template.replace("FIXTURES", json.dumps(traced).replace("[", "{").replace("]", "}"))


def validate(args, original_validate):
    original_validate(args)
    setup = h.load(OUT / "setup.json")
    base = h.load(HERE / "corrino-01-baseline-seed-880201" / "setup.json")
    known_candidate = h.load(HERE / "corrino-01-candidate-seed-880201" / "setup.json")
    h.require(setup["plan_sha256"] == base["plan_sha256"], "Pursuit plan differs from same-seed baseline")
    h.require(setup["seed"] == base["seed"] == SEED, "Pursuit seed differs from baseline")
    h.require(setup["fixtures_sha256"] == base["fixtures_sha256"], "Pursuit fixtures differ from baseline")
    h.require(setup["factions"] == base["factions"], "Pursuit owner factions differ from baseline")
    h.require((setup["rules_hash"], setup["dll_hash"]) ==
              (known_candidate["rules_hash"], known_candidate["dll_hash"]),
              "Pursuit runtime differs from verified Corrino candidate")
    receipt = h.load(OUT / "receipt.json")
    log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
    native = [line for line in log.splitlines() if line.startswith("TRACE_NATIVE_STANCE ")]
    applied = [line for line in log.splitlines() if line.startswith("TRACE_STANCE ")]
    times = [line for line in log.splitlines() if line.startswith("TRACE_TIME ")]
    expected = []
    for index, record in enumerate(RECORDS, 1):
        for side, count, stance in (("A", record["count"], "AttackAnything"),
                                    ("B", record["enemy_count"],
                                     "fixed" if record["enemy_kind"] in ("bld", "def") else "Defend")):
            if stance == "fixed":
                continue
            for unit in range(1, count + 1):
                expected.append((index, side, unit, stance))
    h.require(len(native) == len(applied) == len(expected), "Incomplete stance getter receipts")
    for nline, line, (round_index, side, unit, desired) in zip(native, applied, expected):
        _, native_data = nline.split(" ", 1)
        native_index, native_side, native_unit, native_stance = native_data.split(",")
        _, data = line.split(" ", 1)
        index, got_side, got_unit, initial, actual = data.split(",")
        h.require((int(native_index), native_side, int(native_unit), native_stance) ==
                  (round_index, side, unit, initial), "Native stance getter receipt mismatch")
        h.require((int(index), got_side, int(got_unit), actual) ==
                  (round_index, side, unit, desired), "Applied stance getter mismatch")
        if desired == "AttackAnything":
            h.require(initial == desired, "Subject did not restore its native AttackAnything stance")
    h.require(len(times) >= 48, "Missing end-state trace for a Corrino round")
    print(f"same-seed pursuit trace verified: {len(applied)} unit stance receipts, "
          f"{len(times)} time samples, {setup['fixtures_sha256']}")


def main():
    global RECORDS
    locked.configure()
    base_validate = h.validate
    h.validate = lambda args: validate(args, base_validate)
    h.render = render
    plan, checksum = h.read_plan(PLAN)
    h.require(len(plan["batches"]) == 1 and len(plan["batches"][0]["records"]) == 48,
              "Unexpected Corrino matched plan")
    RECORDS = plan["batches"][0]["records"]
    h.require(not OUT.exists(), "Pursuit output exists; refusing to overwrite")
    h.arena.DEV = DEV.resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    provenance = dict(plan_sha256=checksum, batch=0, seed=SEED, runtime=str(DEV.resolve()),
                      rules_hash=rules_hash, dll_hash=dll_hash,
                      stance_subject="AttackAnything", stance_target="Defend",
                      stance_getter_asserted=True, trace="positions at first loss/end; closest pair every 25 ticks after first loss; aggregate damage tick times",
                      rng_orders_added=False)
    h.dump(OUT.with_name(OUT.name + ".provenance.json"), provenance)
    h.run(SimpleNamespace(plan=PLAN, batch=0, seed=SEED, out=OUT, rooms=1))
    receipt = h.load(OUT / "receipt.json")
    print(f"validated 48 pursuit cases; {receipt['active_seconds']} active seconds; output {OUT}")


if __name__ == "__main__":
    main()
