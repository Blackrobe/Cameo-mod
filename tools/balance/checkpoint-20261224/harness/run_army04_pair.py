"""Run matched 36k Army-03 and 54k Army-04 native-order batches."""
import json
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
SEED = 880516
RUN_NAME = "Army-04"
COMPARISON_OUT = HERE / "army-04-comparison.json"
TREATMENT = "36k to 54k HP only; price and weapon held constant"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
ARMS = {
    "baseline": (HERE / "army-04-baseline-mixed-plan-v2", HERE / "army-04-army03-dev",
                 HERE / "army-04-baseline-seed-880516", "72cbee2a1549d190", 36000),
    "candidate": (HERE / "army-04-candidate-mixed-plan-v2", HERE / "army-04-army04-dev",
                  HERE / "army-04-candidate-seed-880516", "a6a0db4b3e510e89", 54000),
}


def parse_plan(name):
    plan_dir, runtime, out, expected, hp = ARMS[name]
    plan, plan_sha = h.read_plan(plan_dir)
    h.require(len(plan["batches"]) == 1, f"{name}: expected one owner-packed batch")
    records = plan["batches"][0]["records"]
    h.require(len(records) == 56, f"{name}: expected 56 starts")
    return plan_dir, runtime, out, expected, hp, plan, plan_sha, records


def render(cases, rooms=1):
    h.require(rooms == 1, "Army-04 comparison uses one serial owner map")
    h.require(len(cases) == len(RECORDS), "Army-04 rendered case count changed")
    traced = []
    for case, record in zip(cases, RECORDS):
        h.require(case == m.fixture(record), "Army-04 rendered fixture differs from the frozen plan")
        h.require(record["subject_stance"] == record["opponent_stance"] == "AttackAnything",
                  "Army-04 stance plan changed")
        traced.append(case + ["AttackAnything", "AttackAnything"])
    template = (HERE / "arena_mixed_pursuit.lua").read_text(encoding="utf-8")
    h.require(template.count("FIXTURES") == 1, "Native stance template changed")
    return template.replace("FIXTURES", json.dumps(traced).replace("[", "{").replace("]", "}"))


def validate(args, original_validate):
    original_validate(args)
    setup = h.load(args.out / "setup.json")
    receipt = h.load(args.out / "receipt.json")
    name = "baseline" if setup["rules_hash"] == ARMS["baseline"][3] else "candidate"
    _, _, _, expected_rules, expected_hp, plan, plan_sha, records = parse_plan(name)
    h.require(setup["plan_sha256"] == plan_sha and setup["seed"] == SEED,
              f"{name}: plan or seed mismatch")
    h.require(setup["rules_hash"] == expected_rules and setup["dll_hash"] == DLL,
              f"{name}: unexpected runtime fingerprint")
    log_path = Path(receipt["support"]) / "Logs" / "lua.log"
    lines = log_path.read_text(encoding="utf-8-sig").splitlines()
    failures = [x for x in lines if x.startswith("BATCH_FAIL ") or x.startswith("Fatal Lua Error:")]
    h.require(not failures, f"{name}: Lua setup failed: {failures[:1]}")
    expected_units = sum(r["count"] + r["enemy_count"] for r in records)
    for prefix, count in (("OWNER_OK ", 56), ("BATCH_INIT ", 56), ("BATCH_END ", 56), ("BATCH_CLEAN ", 57),
                          ("TRACE_NATIVE_STANCE ", expected_units), ("TRACE_STANCE ", expected_units)):
        h.require(sum(x.startswith(prefix) for x in lines) == count,
                  f"{name}: {prefix.strip()} expected {count} receipts")
    times = [x for x in lines if x.startswith("TRACE_TIME ")]
    h.require(len(times) >= 56, f"{name}: missing end-state time traces")
    init = [x for x in lines if x.startswith("BATCH_INIT ")]
    for round_index, (line, record) in enumerate(zip(init, records), 1):
        fields = line.split(" ", 1)[1].split(",")
        h.require(int(fields[0]) == round_index, f"{name}: BATCH_INIT order mismatch at round {round_index}")
        a_count, a_hp, b_count, b_hp = map(int, fields[1:5])
        h.require((a_count, a_hp, b_count, b_hp) ==
                  (record["count"], record["hp"] * record["count"],
                   record["enemy_count"], record["enemy_hp"] * record["enemy_count"]),
                  f"{name}: pre-order health mismatch at round {round_index}")
        h.require(record["hp"] == expected_hp, f"{name}: wrong MG HP in round {round_index}")
    stance = dict(status="verified", plan_sha256=plan_sha, seed=SEED,
        native_applied_unit_receipts=expected_units, end_state_samples=len(times),
        runtime_rules_hash=expected_rules, dll_hash=setup["dll_hash"], mg_hp=expected_hp)
    h.dump(args.out / "stance-validation.json", stance)


def main():
    global RECORDS
    locked.configure()
    stock = parse_plan("baseline")
    candidate = parse_plan("candidate")
    a, b = stock[7], candidate[7]
    shared = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation", "cost",
              "enemy_cost", "enemy_hp", "owner_factions", "subject_stance", "opponent_stance")
    h.require([tuple(r[k] for k in shared) for r in a] == [tuple(r[k] for k in shared) for r in b],
              "Army-04 plans differ beyond the intended MG HP treatment")
    h.require(all(r["hp"] == stock[4] for r in a) and all(r["hp"] == candidate[4] for r in b),
              f"{RUN_NAME} HP bracket mismatch")
    h.require(not candidate[2].exists(), "Army-04 candidate output already exists")
    base_validate = h.validate
    h.validate = lambda args: validate(args, base_validate)
    h.render = render
    results = {}
    for name, info in (("baseline", stock), ("candidate", candidate)):
        plan_dir, runtime, out, expected_rules, expected_hp, plan, plan_sha, records = info
        RECORDS = records
        h.arena.DEV = runtime
        h._fingerprint = h._stat = None
        rules, dll = h.checked_fingerprint()
        h.require(rules == expected_rules, f"{name}: runtime fingerprint changed before run")
        provenance_path = out.with_name(out.name + ".provenance.json")
        provenance = dict(plan_dir=str(plan_dir.resolve()), plan_sha256=plan_sha, seed=SEED,
            runtime=str(runtime.resolve()), rules_hash=rules, dll_hash=dll,
            expected_mg_hp=expected_hp, status="runtime bound to isolated after snapshot")
        if provenance_path.exists():
            h.require(h.load(provenance_path) == provenance, f"{name}: provenance differs from runtime")
        else:
            h.dump(provenance_path, provenance)
        args = SimpleNamespace(plan=plan_dir, batch=0, seed=SEED, out=out, rooms=1)
        if out.exists():
            h.require(name == "baseline", "Candidate output exists; refusing unreviewed reuse")
            validate(args, base_validate)
        else:
            h.run(args)
        results[name] = dict(setup=h.load(out / "setup.json"), receipt=h.load(out / "receipt.json"),
                             stance=h.load(out / "stance-validation.json"),
                             rows=h.load(out / "actor_receipts.json"), plan_sha=plan_sha, dll=dll)

    flips, groups = [], defaultdict(list)
    for old, new in zip(results["baseline"]["rows"], results["candidate"]["rows"]):
        if tuple(old[k] for k in shared) != tuple(new[k] for k in shared):
            raise ValueError(f"Army-04 fixture changed at round {old['result']['round']}")
        key = (old["actor_id"], old["opponent"], old["role"], old["gap"])
        ra, rb = old["result"], new["result"]
        sample = dict(round=ra["round"], orientation=old["orientation"], count=old["count"],
            enemy_count=old["enemy_count"], baseline_outcome=ra["outcome"], candidate_outcome=rb["outcome"],
            baseline_hp=ra["hp"], candidate_hp=rb["hp"], baseline_hp_pct=ra["hp_pct"], candidate_hp_pct=rb["hp_pct"],
            baseline_survivors=ra["survived"], candidate_survivors=rb["survived"],
            baseline_enemy_hp=ra["enemy_hp"], candidate_enemy_hp=rb["enemy_hp"],
            baseline_enemy_hp_pct=ra["enemy_hp_pct"], candidate_enemy_hp_pct=rb["enemy_hp_pct"],
            baseline_enemy_survivors=ra["enemy_survived"], candidate_enemy_survivors=rb["enemy_survived"],
            baseline_first_hurt=ra["first_hurt"], candidate_first_hurt=rb["first_hurt"],
            baseline_first_loss=ra["first_loss"], candidate_first_loss=rb["first_loss"],
            baseline_enemy_first_hurt=ra["enemy_first_hurt"], candidate_enemy_first_hurt=rb["enemy_first_hurt"],
            baseline_enemy_first_loss=ra["enemy_first_loss"], candidate_enemy_first_loss=rb["enemy_first_loss"],
            baseline_ticks=ra["ticks"], candidate_ticks=rb["ticks"])
        groups[key].append(sample)
        if ra["outcome"] != rb["outcome"]:
            flips.append(sample)
    h.require(results["baseline"]["dll"] == results["candidate"]["dll"], "Army-04 DLLs differ")
    for key in ("map.bin", "map.yaml"):
        h.require(results["baseline"]["setup"]["map_hashes"].get(key) ==
                  results["candidate"]["setup"]["map_hashes"].get(key), f"Army-04 map mismatch: {key}")
    summary = []
    for key, samples in sorted(groups.items()):
        summary.append(dict(actor_id=key[0], opponent=key[1], role=key[2], gap=key[3], samples=len(samples),
            baseline_outcomes=dict(Counter(s["baseline_outcome"] for s in samples)),
            candidate_outcomes=dict(Counter(s["candidate_outcome"] for s in samples)), rounds=samples))
    report = dict(status=f"validated matched {RUN_NAME} diagnostic", seed=SEED, rounds_per_arm=56,
        pairs=14, gap=[4, 12], orientations=[1, -1], baseline_hp=stock[4], candidate_hp=candidate[4],
        baseline_rules=stock[3], candidate_rules=candidate[3], dll_hash=results["baseline"]["dll"],
        baseline_plan_sha256=stock[6], candidate_plan_sha256=candidate[6],
        baseline_active_seconds=results["baseline"]["receipt"]["active_seconds"],
        candidate_active_seconds=results["candidate"]["receipt"]["active_seconds"],
        baseline_outcomes=dict(Counter(r["result"]["outcome"] for r in results["baseline"]["rows"])),
        candidate_outcomes=dict(Counter(r["result"]["outcome"] for r in results["candidate"]["rows"])),
        outcome_flip_count=len(flips), flips=flips, pairs_by_gap=summary,
        result_paths={name: str(info[2]) for name, info in (("baseline", stock), ("candidate", candidate))},
        changed_actor="army_machinegunner", treatment=TREATMENT)
    h.dump(COMPARISON_OUT, report)
    print(f"{RUN_NAME} matched: 56 rounds per arm, 14 pairs, {len(flips)} outcome flips")


if __name__ == "__main__":
    main()
