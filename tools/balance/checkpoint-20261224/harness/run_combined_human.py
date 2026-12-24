"""Run the frozen combined-team human-default stance control on the full owner roster."""
import csv
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_locked_runner as locked
import run_combined_teams as field

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "combat-coverage" / "combined-01"
COVERAGE = HERE.parent / "combat-coverage" / "combined-01-human"
PLAN_DIR = HERE / "combined-01-human-team-plan"
OUT = HERE / "combined-01-human-retry1-seed-880601"
SEED = 880601
CAP = 1750
CASE_COUNT = 12
UNIT_COUNT = 228
INPUT_HASHES = {
    "teams.json": "772e96eee9340502f48bf87e96ec53c22245d5372225eb6805f6aeb2e3585355",
    "orders.csv": "8d80e887e1cd3f30d9ff6078fc6d8358699193119ebb72700c992c1546bdb85f",
    "acceptance.csv": "aa3b8fc26bbfd29776e6fe0d2be92c9316701cf8fa990141cf74e068d7565bce",
}
BASE_TEAMS_SHA = "58dbf9f8b9ac9914add6ca2d32a49c539d4050be4b0267e6240758ee1c7a764d"
RECORDS = []
FULL_ROSTER_CASES = []
PLAN_SHA = ""
HUMAN_STANCE_BY_ACTOR = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def normalize(case, mode):
    return dict(
        case_id=f"combined01-human-{int(case['round']):02d}",
        actor_id=f"combined_{case['package']}_{case['profile']}_a",
        opponent=f"combined_{case['owner_b']}_{case['profile']}_b", role=case["profile"],
        category=mode, count=len(case["a"]), enemy_count=len(case["b"]),
        hp=int(case["hp_a"]), enemy_hp=int(case["hp_b"]), hp_a=int(case["hp_a"]), hp_b=int(case["hp_b"]),
        spend_a=int(case["spend_a"]), spend_b=int(case["spend_b"]),
        cost=int(case["spend_a"]), enemy_cost=int(case["spend_b"]), kind="mixed", enemy_kind="mixed",
        gap=int(case["gap"]), orientation=int(case["orientation"]), cap_ticks=CAP,
        owner_factions=[case["owner_a"], case["owner_b"]], team_case=dict(case, mode=mode),
        profile=case["profile"], mode=mode, package=case["package"])


def human_stance(actor_id):
    return HUMAN_STANCE_BY_ACTOR.get(actor_id, "Defend")


def human_stance_rules():
    return dict(default="Defend", **HUMAN_STANCE_BY_ACTOR)


def read_inputs():
    for name, expected in INPUT_HASHES.items():
        h.require(sha(COVERAGE / name) == expected, f"Frozen human-control input changed: {name}")
    h.require(sha(BASE / "teams.json") == BASE_TEAMS_SHA, "Frozen stock team input changed")
    base_teams = h.load(BASE / "teams.json")
    human_teams = h.load(COVERAGE / "teams.json")
    h.require(human_teams.get("version") == 1 and len(human_teams["cases"]) == CASE_COUNT,
              "Unexpected human-control team count")
    h.require(human_teams["cases"] == base_teams["cases"][:CASE_COUNT],
              f"Human control is not the first {CASE_COUNT} identical stock cases")
    manifest = h.load(COVERAGE / "plan.json")
    h.require(manifest["control_source"] == BASE_TEAMS_SHA and manifest["cases"] == CASE_COUNT and
              manifest["units"] == UNIT_COUNT,
              "Human-control manifest does not identify its stock comparison")
    h.require(all(manifest["data"].get(name) == expected for name, expected in INPUT_HASHES.items()),
              "Human-control manifest hash mismatch")

    acceptance = {int(r["round"]): r for r in read_csv(COVERAGE / "acceptance.csv")}
    orders = read_csv(COVERAGE / "orders.csv")
    h.require(len(acceptance) == CASE_COUNT and len(orders) == UNIT_COUNT,
              "Human-control acceptance/order counts changed")
    order_by_key = {(int(r["round"]), r["side"], int(r["index"])): r for r in orders}
    h.require(len(order_by_key) == len(orders), "Duplicate unit order rows")
    actor_rows = h.read_actors(HERE / "actors-d3b167a46a47.csv")
    normalized = []
    for case in human_teams["cases"]:
        round_id = int(case["round"])
        acc = acceptance[round_id]
        h.require(case["cap_ticks"] == CAP, f"Human-control cap mismatch at round {round_id}")
        h.require((case["package"], case["profile"], case["orientation"]) ==
                  (acc["package"], acc["profile"], int(acc["orientation"])),
                  f"Human-control acceptance key mismatch at round {round_id}")
        h.require((case["owner_a"], case["owner_b"]) == tuple(acc["expected_owners"].split("|")),
                  f"Human-control owner mismatch at round {round_id}")
        h.require((len(case["a"]), int(case["hp_a"]), len(case["b"]), int(case["hp_b"]),
                   int(case["spend_a"]), int(case["spend_b"])) ==
                  (int(acc["count_a"]), int(acc["hp_a"]), int(acc["count_b"]), int(acc["hp_b"]),
                   int(acc["spend_a"]), int(acc["spend_b"])), f"Human-control aggregate mismatch at {round_id}")
        for side, key, owner, enemy_key in (("A", "a", case["owner_a"], "b"),
                                             ("B", "b", case["owner_b"], "a")):
            enemy_x = int(case[enemy_key][0]["x"])
            for index, spec in enumerate(case[key], 1):
                actor = actor_rows[spec["id"]]
                h.require(owner in [x.strip().lower() for x in actor["factions"].split("|")] and
                          actor["kind"] in ("inf", "veh") and int(actor["hp"]) == int(spec["hp"]) and
                          int(actor["cost"]) == int(spec["cost"]), f"Actor snapshot mismatch at {round_id}:{side}:{index}")
                row = order_by_key[(round_id, side, index)]
                h.require((row["actor_id"], row["owner"], int(row["hp"]), int(row["cost"])) ==
                          (spec["id"], owner, int(spec["hp"]), int(spec["cost"])),
                          f"Order/formation mismatch at {round_id}:{side}:{index}")
                h.require(row["profile"] == case["profile"] and
                          (row["native_ai"], row["staged"], row["ai_control"], row["human_order"]) ==
                          ("AttackAnything", "HoldFire", "AttackAnything", human_stance(spec["id"])),
                          f"Human-control stance order mismatch at {round_id}:{side}:{index}")
                h.require((int(row["attack_move_x"]), int(row["attack_move_y"])) == (enemy_x, 48),
                          f"Human-control attack-move target mismatch at {round_id}:{side}:{index}")
        h.require(sum(int(u["hp"]) for u in case["a"]) == int(case["hp_a"]) and
                  sum(int(u["hp"]) for u in case["b"]) == int(case["hp_b"]) and
                  sum(int(u["cost"]) for u in case["a"]) == int(case["spend_a"]) and
                  sum(int(u["cost"]) for u in case["b"]) == int(case["spend_b"]),
                  f"Human-control per-unit totals mismatch at round {round_id}")
        normalized.append(normalize(case, acc["mode"]))
    return base_teams, normalized


def prepare_plan():
    base_teams, records = read_inputs()
    plan = dict(version=1, budget=3000, source_sha256=sha(COVERAGE / "teams.json"),
        control_source_sha256=sha(BASE / "teams.json"), input_hashes=INPUT_HASHES, skipped=[],
        batches=[dict(index=0, factions=["scrin", "scrin"], terrain="mixed", room_safe=False,
                      mixed=True, records=records)])
    if PLAN_DIR.exists():
        checked, checksum = h.read_plan(PLAN_DIR)
        h.require(checked == plan, "Existing human-control plan differs from frozen inputs")
    else:
        plan["sha256"] = h.digest(plan)
        PLAN_DIR.mkdir()
        h.dump(PLAN_DIR / "plan.json", plan)
        checked, checksum = h.read_plan(PLAN_DIR)
    h.require(len(checked["batches"]) == 1 and len(checked["batches"][0]["records"]) == CASE_COUNT,
              f"Human-control plan did not freeze {CASE_COUNT} cases")
    full_records = [normalize(case, "direct") for case in base_teams["cases"]]
    full_roster = []
    for record in full_records:
        full_roster.append(field.fixture(record))
    return checked, checksum, full_roster


def render(cases, rooms=1):
    h.require(rooms == 1 and len(cases) == len(RECORDS) == CASE_COUNT,
              "Human-control render count mismatch")
    for base, record in zip(cases, RECORDS):
        h.require(base == field.fixture(record), "Human-control fixture order changed")
    template = (HERE / "arena_combined_teams.lua").read_text(encoding="utf-8")
    h.require(template.count("CASES") == template.count("STANCE_TARGET") == 1,
              "Combined-team Lua template changed")
    return template.replace("CASES", field.lua([r["team_case"] for r in RECORDS])).replace(
        "STANCE_TARGET", field.lua(human_stance_rules()))


def make_map_with_full_roster(folder, factions, cases):
    h.require(len(cases) == CASE_COUNT, "Unexpected human active fixtures")
    locked.locked_make_map(folder, factions, FULL_ROSTER_CASES)


def main():
    global RECORDS, FULL_ROSTER_CASES, PLAN_SHA
    h.require(not OUT.exists(), "Human-control output exists; refusing overwrite")
    locked.configure()
    plan, PLAN_SHA, FULL_ROSTER_CASES = prepare_plan()
    RECORDS = plan["batches"][0]["records"]
    field.SEED, field.CAP = SEED, CAP
    field.PLAN_SHA, field.RECORDS = PLAN_SHA, RECORDS
    field.INPUT_HASHES, field.APPLIED_STANCE = INPUT_HASHES, human_stance_rules()
    h.fixture = field.fixture
    h.render = render
    h.parse_events = field.parse_events
    base_validate = h.validate
    h.validate = lambda args: field.validate(args, base_validate)
    h.arena.make_map = make_map_with_full_roster
    h.arena.DEV = (HERE / "lean-baseline").resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash == "d9bca9e2fa09800d", "Human-control baseline rules changed")
    cases = [field.fixture(r) for r in RECORDS]
    rendered = render(cases)
    h.require(rendered.count("UNIT_INIT") == 1 and rendered.count("TRACE_FINAL_STATUS") == 1 and
              ("local target_stance = " + field.lua(human_stance_rules())) in rendered and
              'u.Stance = "HoldFire"' in rendered,
              "Human-control treatment did not render as expected")
    h.dump(OUT.with_name(OUT.name + ".provenance.json"), dict(
        plan_sha256=PLAN_SHA, control_source_sha256=BASE_TEAMS_SHA, seed=SEED, cap_ticks=CAP,
        runtime=str(h.arena.DEV), rules_hash=rules_hash, dll_hash=dll_hash,
        cases=CASE_COUNT, unit_indices=UNIT_COUNT,
        full_owner_roster_cases=36, input_hashes=INPUT_HASHES,
        stance_treatment=dict(native="AttackAnything", staged="HoldFire",
            human_order_by_actor=human_stance_rules(), attack_move=True)))
    h.run(SimpleNamespace(plan=PLAN_DIR, batch=0, seed=SEED, out=OUT, rooms=1))
    receipt = h.load(OUT / "receipt.json")
    print(f"validated {CASE_COUNT} human-default stance cases; {receipt['active_seconds']} active seconds; output {OUT}")


if __name__ == "__main__":
    main()
