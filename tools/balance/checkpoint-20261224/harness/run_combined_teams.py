"""Run one owner-locked combined-team map with per-unit health and contact receipts."""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "combined-01"
PLAN_DIR = HERE / "combined-01-team-plan"
OUT = HERE / "combined-01-field-seed-880601"
SEED = 880601
CAP = 1750
CASE_COUNT = 36
UNIT_COUNT = 696
RUNTIME_DIR = HERE / "lean-baseline"
EXPECTED_RULES_HASH = "d9bca9e2fa09800d"
EXPECTED_DLL_HASH = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
RECORDS = []
PLAN_SHA = ""
APPLIED_STANCE = "AttackAnything"
INPUT_HASHES = {
    "teams.json": "58dbf9f8b9ac9914add6ca2d32a49c539d4050be4b0267e6240758ee1c7a764d",
    "formation.csv": "83ae97d886326bc8279953c9488096041e0ada903f60c932c1b7e8fc81ea37b0",
    "acceptance.csv": "2edca00068a306419c25a7d0cb48dbc3ddf0982b9b59248a6a9b6b7d0006bbc4",
    "purchases.csv": "e609e43d47c3f54433e4afae2294faa3bc11ade5a1325206d977b6fae5082b34",
    "readiness.csv": "804b9925ef87a12cebfcda6af955ce4769b025ab8ab76697a3749c1c9fc7d781",
    "challenges.csv": "ab9af1a6456b64b3602490c301f18468a5ab143b97d43aa0a611130e4d29c65a",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def list_ids(raw):
    return {x for x in re.split(r"[|,\s]+", raw.strip().lower()) if x}


def lua(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if isinstance(value, list):
        return "{" + ",".join(lua(v) for v in value) + "}"
    if isinstance(value, dict):
        return "{" + ",".join("[" + json.dumps(str(k)) + "]=" + lua(v) for k, v in value.items()) + "}"
    raise ValueError(f"Unsupported Lua value: {type(value).__name__}")


def read_inputs():
    for name, expected in INPUT_HASHES.items():
        h.require(sha(COVERAGE / name) == expected, f"Frozen combined input changed: {name}")
    adapter = h.load(COVERAGE / "adapter.json")
    h.require(all(adapter["files"].get(name) == expected for name, expected in INPUT_HASHES.items()),
              "Combined adapter manifest does not match frozen inputs")
    h.require(adapter.get("cases") == CASE_COUNT and adapter.get("actors") == UNIT_COUNT,
              "Combined adapter case/unit counts changed")
    teams = h.load(COVERAGE / "teams.json")
    h.require(teams.get("version") == 1 and len(teams["cases"]) == CASE_COUNT,
              "Unexpected combined team file")
    with (COVERAGE / "acceptance.csv").open(encoding="utf-8-sig", newline="") as f:
        acceptance = {int(r["round"]): r for r in csv.DictReader(f)}
    with (COVERAGE / "formation.csv").open(encoding="utf-8-sig", newline="") as f:
        formations = list(csv.DictReader(f))
    h.require(len(acceptance) == CASE_COUNT and len(formations) == UNIT_COUNT,
              "Acceptance or formation row count changed")
    actor_rows = h.read_actors(HERE / "actors-d3b167a46a47.csv")
    formation_by_round = defaultdict(list)
    for row in formations:
        formation_by_round[int(row["round"])].append(row)

    normalized = []
    total_units = 0
    for case in teams["cases"]:
        round_id = int(case["round"])
        acc = acceptance[round_id]
        h.require(case["cap_ticks"] == CAP, f"Unexpected cap at combined round {round_id}")
        h.require((case["package"], case["profile"], acc["mode"], case["orientation"]) ==
                  (acc["package"], acc["profile"], acc["mode"], int(acc["orientation"])),
                  f"Acceptance key mismatch at combined round {round_id}")
        h.require(case["owner_a"] == acc["expected_owners"].split("|")[0] and
                  case["owner_b"] == acc["expected_owners"].split("|")[1],
                  f"Owner mismatch at combined round {round_id}")
        h.require((len(case["a"]), int(case["hp_a"]), len(case["b"]), int(case["hp_b"]),
                   int(case["spend_a"]), int(case["spend_b"])) ==
                  (int(acc["count_a"]), int(acc["hp_a"]), int(acc["count_b"]), int(acc["hp_b"]),
                   int(acc["spend_a"]), int(acc["spend_b"])),
                  f"Aggregate team size/HP/spend mismatch at combined round {round_id}")

        expected_form = []
        positions = set()
        for side, key, owner in (("A", "a", case["owner_a"]), ("B", "b", case["owner_b"])):
            for i, spec in enumerate(case[key], 1):
                actor_id = spec["id"]
                h.require(actor_id in actor_rows, f"Unknown combined actor {actor_id}")
                actor = actor_rows[actor_id]
                h.require(int(actor["hp"]) == int(spec["hp"]) and int(actor["cost"]) == int(spec["cost"]),
                          f"Actor snapshot HP/cost mismatch for {actor_id}")
                h.require(owner in list_ids(actor["factions"]), f"{actor_id} is not in owner faction {owner}")
                h.require(actor["kind"] in ("inf", "veh"), f"Unsupported airborne or fixed unit {actor_id}")
                x, y = int(spec["x"]), int(spec["y"])
                h.require(0 <= x < 98 and 0 <= y < 98 and spec["facing"] in ("East", "West"),
                          f"Invalid formation coordinate/facing for {actor_id}")
                h.require((x, y) not in positions, f"Overlapping combined formation at {round_id}:{x},{y}")
                positions.add((x, y))
                expected_form.append((side, i, owner, actor_id, x, y, spec["facing"],
                                      int(spec["hp"]), int(spec["cost"])))
                total_units += 1
        actual_form = []
        for row in sorted(formation_by_round[round_id], key=lambda r: (r["side"], int(r["index"]))):
            actual_form.append((row["side"], int(row["index"]), row["owner"], row["id"], int(row["x"]),
                                int(row["y"]), row["facing"], int(row["hp"]), int(row["cost"])))
        h.require(actual_form == expected_form, f"Formation rows differ from teams.json at round {round_id}")
        h.require(sum(int(u["hp"]) for u in case["a"]) == int(case["hp_a"]) and
                  sum(int(u["hp"]) for u in case["b"]) == int(case["hp_b"]),
                  f"Per-unit HP does not sum to team HP at round {round_id}")
        h.require(sum(int(u["cost"]) for u in case["a"]) == int(case["spend_a"]) and
                  sum(int(u["cost"]) for u in case["b"]) == int(case["spend_b"]),
                  f"Per-unit cost does not sum to team spend at round {round_id}")

        normalized.append(dict(
            case_id=f"combined01-{round_id:02d}", actor_id=f"combined_{case['package']}_{case['profile']}_a",
            opponent=f"combined_{case['owner_b']}_{case['profile']}_b", role=case["profile"],
            category=acc["mode"], count=len(case["a"]), enemy_count=len(case["b"]),
            hp=int(case["hp_a"]), enemy_hp=int(case["hp_b"]), hp_a=int(case["hp_a"]),
            hp_b=int(case["hp_b"]), spend_a=int(case["spend_a"]), spend_b=int(case["spend_b"]),
            cost=int(case["spend_a"]), enemy_cost=int(case["spend_b"]), kind="mixed", enemy_kind="mixed",
            gap=int(case["gap"]), orientation=int(case["orientation"]), cap_ticks=CAP,
            owner_factions=[case["owner_a"], case["owner_b"]], team_case=dict(case, mode=acc["mode"]),
            profile=case["profile"], mode=acc["mode"], package=case["package"]))
    h.require(total_units == UNIT_COUNT, f"Expected {UNIT_COUNT} unit indices, found {total_units}")
    return teams, normalized


def prepare_plan():
    teams, records = read_inputs()
    plan = dict(version=1, budget=3000, source_sha256=sha(COVERAGE / "teams.json"),
        adapter_sha256=sha(COVERAGE / "adapter.json"), skipped=[],
        batches=[dict(index=0, factions=["scrin", "scrin"], terrain="mixed", room_safe=False,
                      mixed=True, records=records)])
    if PLAN_DIR.exists():
        checked, checksum = h.read_plan(PLAN_DIR)
        h.require(checked == plan, "Existing combined plan differs from verified team input")
    else:
        plan["sha256"] = h.digest(plan)
        PLAN_DIR.mkdir()
        h.dump(PLAN_DIR / "plan.json", plan)
        checked, checksum = h.read_plan(PLAN_DIR)
    h.require(len(checked["batches"]) == 1 and len(checked["batches"][0]["records"]) == CASE_COUNT,
              f"Combined plan did not freeze {CASE_COUNT} cases")
    return checked, checksum


def fixture(record):
    c = record["team_case"]
    owner_a, owner_b = c["owner_a"], c["owner_b"]
    return [record["actor_id"], record["count"], record["opponent"], record["enemy_count"],
            record["gap"], record["orientation"], "mixed", "mixed",
            "ArenaA_" + owner_a, "ArenaB_" + owner_b, owner_a, owner_b]


def render(cases, rooms=1):
    h.require(rooms == 1, "Combined-team plan uses one serial map")
    h.require(len(cases) == len(RECORDS), "Combined-team render count mismatch")
    for base, record in zip(cases, RECORDS):
        h.require(base == fixture(record), "Combined owner/fixture order changed")
    template = (HERE / "arena_combined_teams.lua").read_text(encoding="utf-8")
    h.require(template.count("CASES") == 1, "Combined team Lua template changed")
    h.require(template.count("STANCE_TARGET") == 1, "Combined team stance target changed")
    data = [record["team_case"] for record in RECORDS]
    return template.replace("CASES", lua(data)).replace("STANCE_TARGET", lua(APPLIED_STANCE))


def parse_events(log, records):
    lines = [line for line in log.splitlines() if line.startswith("BATCH_")]
    position, last = 0, -1

    def take(kind):
        nonlocal position
        h.require(position < len(lines) and lines[position].startswith(kind + " "), f"Missing {kind} at {position}")
        line = lines[position]
        position += 1
        return line[len(kind) + 1:].split(",")

    output = []
    for i in range(len(records) + 1):
        index, start, end, x, y = map(int, take("BATCH_CLEAN"))
        h.require(index == i + 1 and end - start == 5 and start > last and x == y == 0,
                  "Invalid terminal cleanup")
        last = end
        if i == len(records):
            break
        rec = records[i]
        case = rec["team_case"]
        index, n, hp, m_count, enemy_hp, z, ez = map(int, take("BATCH_INIT"))
        h.require((index, n, hp, m_count, enemy_hp) ==
                  (i + 1, len(case["a"]), rec["hp_a"], len(case["b"]), rec["hp_b"]),
                  f"Combined full-team initial HP mismatch at round {i + 1}")
        h.require(z == ez == 0, f"Unexpected air layer in ground team at round {i + 1}")
        index, ticks, alive_a, hp_a, alive_b, hp_b, hurt_a, hurt_b, loss_a, loss_b = map(int, take("BATCH_END"))
        cap = int(case["cap_ticks"])
        h.require(index == i + 1 and 0 <= ticks <= cap and
                  (not alive_a or not alive_b or ticks == cap), f"Premature combined result at round {i + 1}")
        for alive, health, count, maximum, first, killed in (
                (alive_a, hp_a, n, rec["hp_a"], hurt_a, loss_a),
                (alive_b, hp_b, m_count, rec["hp_b"], hurt_b, loss_b)):
            h.require(0 <= alive <= count and (alive > 0) == (health > 0) and
                      0 <= health <= maximum and -1 <= first <= ticks and -1 <= killed <= ticks and
                      (alive == count) == (killed == -1) and (first != -1 or health == maximum),
                      f"Invalid combined health/loss receipt at round {i + 1}")
        status = "TIMEOUT" if alive_a and alive_b and ticks == cap else "END"
        output.append(dict(round=i + 1, ticks=ticks, survived=alive_a, enemy_survived=alive_b,
            hp=hp_a, enemy_hp=hp_b, first_hurt=hurt_a, enemy_first_hurt=hurt_b,
            first_loss=loss_a, enemy_first_loss=loss_b,
            hp_pct=round(100 * hp_a / rec["hp_a"], 3),
            enemy_hp_pct=round(100 * hp_b / rec["hp_b"], 3),
            outcome="timeout" if status == "TIMEOUT" else "won" if alive_a and not alive_b else
                    "lost" if alive_b and not alive_a else "mutual",
            cap_ticks=cap, final_status=status))
    h.require(position == len(lines), "Unexpected extra combined batch events")
    return output


def read_csv_event(line, prefix):
    _, data = line.split(" ", 1)
    values = data.split(",")
    return values


def validate(args, original_validate):
    setup = h.load(args.out / "setup.json")
    receipt = h.load(args.out / "receipt.json")
    log_path = Path(receipt["support"]) / "Logs" / "lua.log"
    raw_log = log_path.read_text(encoding="utf-8-sig")
    failures = [line for line in raw_log.splitlines()
                if line.startswith("BATCH_FAIL ") or line.startswith("Fatal Lua Error:")]
    h.require(not failures, "Combined Lua reported setup failure: " + (failures[0] if failures else ""))
    original_validate(args)
    h.require(setup["seed"] == SEED and setup["rules_hash"] == EXPECTED_RULES_HASH and
              setup["dll_hash"] == EXPECTED_DLL_HASH,
              "Combined field run seed/runtime mismatch")
    log = raw_log
    init_lines = [line for line in log.splitlines() if line.startswith("UNIT_INIT ")]
    native_lines = [line for line in log.splitlines() if line.startswith("STANCE_NATIVE ")]
    applied_lines = [line for line in log.splitlines() if line.startswith("STANCE_APPLIED ")]
    end_lines = [line for line in log.splitlines() if line.startswith("UNIT_END ")]
    damage_lines = [line for line in log.splitlines() if line.startswith("UNIT_DAMAGE ")]
    death_lines = [line for line in log.splitlines() if line.startswith("UNIT_DEATH ")]
    status_lines = [line for line in log.splitlines() if line.startswith("TRACE_FINAL_STATUS ")]
    expected_units = {}
    for case_index, record in enumerate(RECORDS, 1):
        c = record["team_case"]
        for side, key, owner in (("A", "a", c["owner_a"]), ("B", "b", c["owner_b"])):
            for index, spec in enumerate(c[key], 1):
                expected_units[(case_index, side, index)] = (spec, owner)
    total = len(expected_units)
    h.require(len(init_lines) == len(native_lines) == len(applied_lines) == len(end_lines) == total,
              "Missing per-unit init/stance/end receipts")
    initialized, ended, native_seen, applied_seen = {}, {}, set(), set()
    for line in init_lines:
        vals = read_csv_event(line, "UNIT_INIT")
        idx, side, unit = int(vals[0]), vals[1], int(vals[2])
        key = (idx, side, unit)
        h.require(key in expected_units and key not in initialized, "Unexpected or duplicate unit init")
        spec, owner = expected_units[key]
        actor_id, owner_name, faction = vals[3], vals[4], vals[5]
        expected_owner_name = ("ArenaA_" if side == "A" else "ArenaB_") + owner
        planned, actual, maximum, x, y, px, py = map(int, (vals[6], vals[7], vals[8], vals[9], vals[10], vals[12], vals[13]))
        h.require(actor_id == spec["id"] and owner_name == expected_owner_name and faction == owner,
                  f"Unit owner or actor mismatch at {key}")
        h.require((planned, actual, maximum, x, y, vals[11]) ==
                  (int(spec["hp"]), int(spec["hp"]), int(spec["hp"]), int(spec["x"]), int(spec["y"]), spec["facing"]),
                  f"Unit full HP/formation mismatch at {key}")
        h.require(px // 1024 == int(spec["x"]) and py // 1024 == int(spec["y"]),
                  f"Actual cell differs from formation at {key}")
        initialized[key] = dict(round=idx, side=side, index=unit, actor_id=actor_id, owner=owner,
            x=x, y=y, facing=vals[11], hp_max=maximum, cost=int(spec["cost"]),
            center_x=px, center_y=py, native="AttackAnything")
    for prefix, lines, seen in (("STANCE_NATIVE", native_lines, native_seen), ("STANCE_APPLIED", applied_lines, applied_seen)):
        for line in lines:
            vals = read_csv_event(line, prefix)
            key = (int(vals[0]), vals[1], int(vals[2]))
            actor_id = expected_units[key][0]["id"] if key in expected_units else None
            if prefix == "STANCE_NATIVE":
                expected_stance = "AttackAnything"
            elif isinstance(APPLIED_STANCE, dict):
                expected_stance = APPLIED_STANCE.get(actor_id, APPLIED_STANCE.get("default"))
            else:
                expected_stance = APPLIED_STANCE
            h.require(key in expected_units and key not in seen and vals[3] == expected_units[key][0]["id"] and
                      vals[4] == expected_stance, f"Native/applied stance mismatch at {key}")
            seen.add(key)
    damage, death = defaultdict(list), defaultdict(list)
    for line in damage_lines:
        vals = read_csv_event(line, "UNIT_DAMAGE")
        idx, side, unit = int(vals[0]), vals[1], int(vals[2])
        key = (idx, side, unit)
        h.require(key in expected_units and vals[3] == expected_units[key][0]["id"], "Unknown damaged unit")
        tick, old, current = map(int, vals[4:7])
        h.require(0 <= tick <= CAP and 0 <= current < old, "Invalid unit damage event")
        damage[key].append((tick, old, current))
    for line in death_lines:
        vals = read_csv_event(line, "UNIT_DEATH")
        idx, side, unit = int(vals[0]), vals[1], int(vals[2])
        key = (idx, side, unit)
        h.require(key in expected_units and vals[3] == expected_units[key][0]["id"], "Unknown dead unit")
        tick = int(vals[4])
        h.require(0 <= tick <= CAP, "Invalid unit death tick")
        death[key].append(tick)
    for key, events in damage.items():
        h.require([e[0] for e in events] == sorted(e[0] for e in events), f"Damage ticks out of order for {key}")
    for line in end_lines:
        vals = read_csv_event(line, "UNIT_END")
        idx, side, unit = int(vals[0]), vals[1], int(vals[2])
        key = (idx, side, unit)
        h.require(key in expected_units and key not in ended, "Unexpected or duplicate unit end")
        spec, owner = expected_units[key]
        actor_id, alive, hp, maximum, cost = vals[3], int(vals[4]), int(vals[5]), int(vals[6]), int(vals[7])
        h.require(actor_id == spec["id"] and cost == int(spec["cost"]) and maximum == int(spec["hp"]),
                  f"Unit end identity/max HP mismatch at {key}")
        h.require((alive == 1 and 0 < hp <= maximum) or (alive == 0 and hp == 0),
                  f"Invalid living HP at {key}")
        h.require((alive == 1) == (not death.get(key)), f"Death/event mismatch at {key}")
        ended[key] = dict(initialized[key], alive=bool(alive), hp=hp,
                          first_damage_tick=min((e[0] for e in damage.get(key, [])), default=-1),
                          death_tick=min(death.get(key, []), default=-1))
    h.require(set(ended) == set(expected_units), "Missing indexed unit end receipts")
    h.require(len(status_lines) == len(RECORDS), "Missing final status per combined case")
    receipts = h.load(args.out / "actor_receipts.json")
    h.require(len(receipts) == len(RECORDS), "Missing composite case receipts")
    for i, line in enumerate(status_lines, 1):
        vals = read_csv_event(line, "TRACE_FINAL_STATUS")
        record = RECORDS[i - 1]
        result = receipts[i - 1]["result"]
        h.require((int(vals[0]), int(vals[2]), int(vals[3]), int(vals[4]), int(vals[5])) ==
                   (i, CAP, int(result["ticks"]), int(result["survived"]), int(result["enemy_survived"])),
                  f"Combined cap/status mismatch at round {i}")
        if vals[1] == "TIMEOUT":
            h.require(int(vals[4]) > 0 and int(vals[5]) > 0, "Timeout status has a dead side")
        else:
            h.require(vals[1] == "END" and (int(vals[4]) == 0 or int(vals[5]) == 0),
                      "Elimination status has two live sides")

    case_rows, type_rows, unit_rows = [], [], []
    for record, receipt_row in zip(RECORDS, receipts):
        c = record["team_case"]
        result = receipt_row["result"]
        group_rows = []
        for side, key in (("A", "a"), ("B", "b")):
            specs = c[key]
            max_x = max(int(u["x"]) for u in specs) if side == "A" else min(int(u["x"]) for u in specs)
            grouped = defaultdict(list)
            for index, spec in enumerate(specs, 1):
                unit = ended[(int(c["round"]), side, index)]
                unit["front_row"] = int(spec["x"]) == max_x if side == "A" else int(spec["x"]) == max_x
                unit["profile"], unit["package"], unit["mode"] = c["profile"], c["package"], c["mode"]
                unit["gap"], unit["orientation"] = int(c["gap"]), int(c["orientation"])
                unit_rows.append(dict(round=c["round"], package=c["package"], profile=c["profile"], mode=c["mode"],
                    orientation=c["orientation"], gap=c["gap"], owner=unit["owner"], side=side, index=index,
                    actor_id=unit["actor_id"], x=unit["x"], y=unit["y"], facing=unit["facing"],
                    initial_hp=unit["hp_max"], final_alive=unit["alive"], final_hp=unit["hp"], cost=unit["cost"],
                    front_row=unit["front_row"], first_damage_tick=unit["first_damage_tick"], death_tick=unit["death_tick"]))
                grouped[unit["actor_id"]].append(unit)
            total_start = sum(u["hp"] for u in specs)
            total_hp = sum(ended[(int(c["round"]), side, i)]["hp"] for i in range(1, len(specs) + 1))
            total_spend = sum(int(u["cost"]) for u in specs)
            front_indices = [i for i, u in enumerate(specs, 1)
                             if (int(u["x"]) == max_x if side == "A" else int(u["x"]) == max_x)]
            side_alive = sum(ended[(int(c["round"]), side, i)]["alive"] for i in range(1, len(specs) + 1))
            for actor_id, units in sorted(grouped.items()):
                start_hp = sum(u["hp_max"] for u in units)
                final_hp = sum(u["hp"] for u in units)
                spend = sum(u["cost"] for u in units)
                alive = sum(u["alive"] for u in units)
                front = sum(u["front_row"] for u in units)
                weighted = sum(u["cost"] * (u["hp"] / u["hp_max"]) for u in units)
                type_rows.append(dict(round=c["round"], package=c["package"], profile=c["profile"], mode=c["mode"],
                    orientation=c["orientation"], gap=c["gap"], owner=c["owner_a"] if side == "A" else c["owner_b"],
                    side=side, actor_id=actor_id, count=len(units), front_row_count=front,
                    alive_count=alive, starting_hp=start_hp, living_hp=final_hp,
                    hp_share_pct=round(100 * final_hp / start_hp, 3), spend=spend,
                    cost_weighted_remaining_pct=round(100 * weighted / spend, 3),
                    first_damage_tick=min((u["first_damage_tick"] for u in units), default=-1),
                    first_death_tick=min((u["death_tick"] for u in units), default=-1)))
            group_rows.append(dict(side=side, owner=c["owner_a"] if side == "A" else c["owner_b"],
                count=len(specs), alive=side_alive, start_hp=total_start, remaining_hp=total_hp,
                hp_share_pct=round(100 * total_hp / total_start, 3), spend=total_spend,
                front_row_count=len(front_indices), front_row_alive=sum(
                    ended[(int(c["round"]), side, i)]["alive"] for i in front_indices),
                cost_weighted_remaining_pct=round(100 * sum(
                    int(specs[i - 1]["cost"]) * ended[(int(c["round"]), side, i)]["hp"] /
                    int(specs[i - 1]["hp"]) for i in range(1, len(specs) + 1)) / total_spend, 3)))
        case_rows.append(dict(round=c["round"], package=c["package"], profile=c["profile"], mode=c["mode"],
            orientation=c["orientation"], gap=c["gap"], owner_a=c["owner_a"], owner_b=c["owner_b"],
            spend_a=c["spend_a"], spend_b=c["spend_b"], cap_ticks=c["cap_ticks"], outcome=result["outcome"],
            ticks=result["ticks"], hp_a=result["hp"], hp_b=result["enemy_hp"], hp_a_pct=result["hp_pct"],
            hp_b_pct=result["enemy_hp_pct"], alive_a=result["survived"], alive_b=result["enemy_survived"],
            first_hurt_a=result["first_hurt"], first_hurt_b=result["enemy_first_hurt"],
            first_loss_a=result["first_loss"], first_loss_b=result["enemy_first_loss"],
            team_a=json.dumps(group_rows[0], separators=(",", ":")),
            team_b=json.dumps(group_rows[1], separators=(",", ":"))))

    def write_csv(path, rows):
        h.require(rows, f"No rows for {path.name}")
        with path.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    unit_path, type_path, case_path = (args.out / "unit-results.csv", args.out / "type-results.csv",
                                       args.out / "case-results.csv")
    write_csv(unit_path, unit_rows)
    write_csv(type_path, type_rows)
    write_csv(case_path, case_rows)
    h.dump(args.out / "field-summary.json", dict(
        status="validated field-only mixed-team probe; production evidence remains separate",
        plan_sha256=PLAN_SHA, seed=SEED, cap_ticks=CAP, rules_hash=setup["rules_hash"],
        dll_hash=setup["dll_hash"], input_hashes=INPUT_HASHES, cases=len(case_rows), unit_indices=len(unit_rows),
        native_stance_units=len(native_lines), applied_stance=APPLIED_STANCE,
        damage_events=len(damage_lines), death_events=len(death_lines),
        case_results=str(case_path), type_results=str(type_path), unit_results=str(unit_path)))
    print(f"combined field receipts verified: {len(case_rows)} cases, {len(unit_rows)} units, "
          f"{len(damage_lines)} damage events, {len(death_lines)} deaths")


def main():
    global RECORDS, PLAN_SHA
    locked.configure()
    base_validate = h.validate
    h.validate = lambda run_args: validate(run_args, base_validate)
    h.parse_events = parse_events
    h.fixture = fixture
    h.render = render
    plan, PLAN_SHA = prepare_plan()
    RECORDS = plan["batches"][0]["records"]
    h.require(len(RECORDS) == CASE_COUNT, f"Expected {CASE_COUNT} combined cases")
    cases = [fixture(r) for r in RECORDS]
    rendered = render(cases)
    h.require(rendered.count("UNIT_INIT") == 1 and rendered.count("TRACE_FINAL_STATUS") == 1,
              "Combined team Lua does not contain required receipts")
    h.require(not OUT.exists(), "Combined output exists; refusing to overwrite")
    h.arena.DEV = RUNTIME_DIR.resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash == EXPECTED_RULES_HASH, "Combined baseline rules changed")
    h.require(dll_hash == EXPECTED_DLL_HASH, "Combined runtime DLL hash changed")
    h.dump(OUT.with_name(OUT.name + ".provenance.json"), dict(
        plan_sha256=PLAN_SHA, seed=SEED, cap_ticks=CAP, runtime=str(h.arena.DEV),
        rules_hash=rules_hash, dll_hash=dll_hash, cases=CASE_COUNT, unit_indices=UNIT_COUNT,
        input_hashes=INPUT_HASHES, evidence_scope="field only; production/readiness remains separate"))
    h.run(SimpleNamespace(plan=PLAN_DIR, batch=0, seed=SEED, out=OUT, rooms=1))
    receipt = h.load(OUT / "receipt.json")
    print(f"validated {CASE_COUNT} co-deployed team cases; {receipt['active_seconds']} active seconds; output {OUT}")


if __name__ == "__main__":
    main()
