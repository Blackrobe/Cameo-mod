"""Run the frozen paid-upgrade progression probe in field-build-04."""
import argparse
import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUT = ROOT / "combat-coverage" / "progression-01"
SOURCE_PLAN = INPUT / "plan.json"
SOURCE_LUA = INPUT / "paid.lua"
EXPECTED_EVIDENCE = "89883ff67f2b8923754209d6477cb7edffd9587bd5672b837cd62c9f2a106ca8"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
EXPECTED_RULES = "809ef3a6016d2bce"
SEED = 93138
VARIANT = "progression_paid_pack_93138_r2"
PLAN = HERE / "progression-paid-plan-93138-r2"
CHECKED = HERE / "progression-paid-checked-93138-r2.lua"
PREFLIGHT = HERE / "progression-paid-preflight-93138-r2"
OUTPUT = HERE / "progression-paid-run-93138-r2"
DEV = ROOT / "foreman" / "runtime-field-build-04"
TEMPLATE_MAP = Path(
    r"C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-defenses\mods\cameo\maps\ai_fransbot_smoke_20260928"
)

RULES = """World:
\tLuaScript:
\t\tScripts: test.lua
\t-CrateSpawner:
\t-SpawnStartingUnits:
\t-MapStartingLocations:
\t-AdaptiveGameSpeed:
\tMapOptions:
\t\tGameSpeed: maximum
\t\tGameSpeedDropdownLocked: True
\t\tShortGameCheckboxEnabled: False
Player:
\t-ConquestVictoryConditions:
\tShroud:
\t\tFogCheckboxEnabled: False
\t\tExploredMapCheckboxEnabled: True
\tPlayerResources:
\t\tDefaultCash: 12345
\tLobbyPrerequisiteDropdown@QUEUETYPE:
\t\tDefault: multipleproductionqueues
\tLobbyPrerequisiteCheckbox@REUSABLEENGINEERS:
\t\tEnabled: False
"""

sys.path.insert(0, str(ROOT / "harness"))
import arena_batch as h
import army_trial as arm
import unit_arena as arena


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def frozen_inputs():
    source = load(SOURCE_PLAN)
    require(source.get("evidence") == EXPECTED_EVIDENCE, "Progression evidence identity changed")
    for name, expected in source["files"].items():
        require(sha(INPUT / name) == expected, f"Frozen progression input changed: {name}")
    with (INPUT / "players.csv").open(encoding="utf-8-sig", newline="") as f:
        players = list(csv.DictReader(f))
    require(len(players) == 6, "Expected six progression seats")
    require([p["owner"] for p in players] == [f"Multi{i}" for i in range(6)], "Unexpected seat order")
    seats = source["seats"]
    require(len(seats) == 6, "Frozen plan lost progression seats")
    for row, spec in zip(players, seats):
        for field in ("owner", "faction", "unit", "local_queue", "tech", "classic_upgrade_producer", "role"):
            require(row[field] == str(spec[field]), f"CSV/plan mismatch: {row['owner']} {field}")
        require(row["bot"].lower() == "false", f"Expected human seat: {row['owner']}")
        require(int(row["start_cash"]) == 12345 and int(row["expected_cash"]) == spec["expected_cash"],
                f"Cash plan mismatch: {row['owner']}")
    return source, seats


def configure():
    arena.DEV = DEV
    arena.TEMPLATE = TEMPLATE_MAP
    arena.VARIANT = VARIANT
    require(DEV.is_dir(), "Approved field-build-04 runtime missing")
    require(TEMPLATE_MAP.is_dir(), "Known clear arena template missing")
    h.checked_fingerprint = lambda: arm.runtime_fingerprint(h)
    h._fingerprint = h._stat = None
    h.arena = arena
    h.fixture = lambda r: [r["actor_id"], 1, r["opponent"], 1, 5, 1, r["kind"], r["enemy_kind"]]
    h.render = lambda records, rooms=1: CHECKED.read_text(encoding="utf-8-sig")
    h.validate = validate_run
    arena.make_map = make_map
    rules, dll = h.checked_fingerprint()
    require(rules == EXPECTED_RULES and dll == EXPECTED_DLL,
            f"Wrong field-build-04 fingerprint {rules}/{dll}")
    return rules, dll


def player_blocks(seats):
    enemies = {f"Multi{i}": f"Multi{i ^ 1}" for i in range(6)}
    blocks = [
        "Players:", "\tPlayerReference@Neutral:", "\t\tName: Neutral", "\t\tOwnsWorld: True",
        "\t\tNonCombatant: True", "\t\tFaction: Random", "\tPlayerReference@Creeps:",
        "\t\tName: Creeps", "\t\tNonCombatant: True", "\t\tFaction: Random",
        "\t\tEnemies: Multi0, Multi1, Multi2, Multi3, Multi4, Multi5",
        "\tPlayerReference@Referee:", "\t\tName: Referee", "\t\tPlayable: False",
        "\t\tRequired: False", "\t\tAllowBots: False", "\t\tNonCombatant: True",
        "\t\tFaction: td_gdi", "\t\tLockFaction: True", "\t\tStartingUnitsClass: empty",
    ]
    for spec in seats:
        name = spec["owner"]
        playable = name == "Multi0"
        blocks.extend([
            f"\tPlayerReference@{name}:", f"\t\tName: {name}", f"\t\tPlayable: {str(playable)}",
            f"\t\tRequired: {str(playable)}", "\t\tAllowBots: False", f"\t\tFaction: {spec['faction']}",
            "\t\tLockFaction: True", "\t\tLockSpawn: True", "\t\tStartingUnitsClass: empty",
            f"\t\tEnemies: {enemies[name]}",
        ])
    return "\n".join(blocks) + "\n"


def make_map(folder, factions, records):
    source, seats = frozen_inputs()
    expected = [x["faction"] for x in seats]
    require(factions == expected, f"Unexpected progression factions {factions}")
    folder.mkdir(parents=True)
    template = (TEMPLATE_MAP / "map.yaml").read_text(encoding="utf-8-sig")
    require("MapSize: 98,98" in template and "Tileset: RA_DESERT" in template, "Arena template changed")
    prefix = template[:template.index("Players:")]
    prefix = re.sub(r"(?m)^Title: .*?$", "Title: Paid upgrade progression, three mirrored factions", prefix, count=1)
    (folder / "map.yaml").write_text(prefix + player_blocks(seats) + "\nActors:\n\nRules: rules.yaml\n", encoding="utf-8")
    (folder / "rules.yaml").write_text(RULES, encoding="utf-8")
    (folder / "map.png").write_bytes((TEMPLATE_MAP / "map.png").read_bytes())
    cells = 98 * 98
    header = struct.pack("<BHHIII", 2, 98, 98, 17, 0, 17 + cells * 3)
    (folder / "map.bin").write_bytes(header + struct.pack("<HB", 255, 0) * cells + bytes(cells * 2))
    validate_map(folder, seats)


def validate_map(folder, seats):
    m = (folder / "map.yaml").read_text(encoding="utf-8-sig")
    rules = (folder / "rules.yaml").read_text(encoding="utf-8-sig")
    require(m.count("Playable: True") == 1, "Expected one launchable local seat")
    require("PlayerReference@Referee:\n\t\tName: Referee\n\t\tPlayable: False" in m, "Referee is playable")
    require("Actors:\n\nRules: rules.yaml" in m, "Map contains preplaced actors")
    for spec in seats:
        name = spec["owner"]
        require(m.count(f"PlayerReference@{name}:") == 1, f"Missing seat {name}")
        playable = name == "Multi0"
        expected = (f"PlayerReference@{name}:\n\t\tName: {name}\n"
                    f"\t\tPlayable: {str(playable)}\n\t\tRequired: {str(playable)}\n"
                    f"\t\tAllowBots: False\n\t\tFaction: {spec['faction']}\n\t\tLockFaction: True")
        require(expected in m, f"Wrong playable state or faction lock for {name}")
    for fragment in ("-SpawnStartingUnits:", "-MapStartingLocations:", "DefaultCash: 12345",
                     "Default: multipleproductionqueues", "Enabled: False"):
        require(fragment in rules, f"Missing map rule {fragment}")
    data = (folder / "map.bin").read_bytes()
    _, width, height, _, _, _ = struct.unpack("<BHHIII", data[:17])
    require((width, height) == (98, 98) and len(data) == 17 + width * height * 5, "Bad arena size")
    cells = width * height
    require(not any(data[17 + cells * 3:]), "Map contains resources or height values")
    for y in range(3, 96):
        for x in range(4, 60):
            offset = 17 + 3 * (y * width + x)
            tile, overlay = struct.unpack("<HB", data[offset:offset + 3])
            require(tile == 255 and overlay == 0, f"Blocked arena tile {x},{y}")


def make_plan(seats):
    records = []
    for i in range(0, 6, 2):
        unit = seats[i]["unit"]
        kind = "veh" if unit.endswith("attackbuggy") else "inf"
        records.append(dict(actor_id=unit, opponent=unit, role="control", count=1, enemy_count=1,
                            gap=5, orientation=1, kind=kind, enemy_kind=kind, hp=1, enemy_hp=1,
                            cost=1, enemy_cost=1))
    document = dict(version=1, budget=12000, skipped=[], batches=[dict(
        index=0, factions=[s["faction"] for s in seats], terrain="land", room_safe=False,
        mixed=False, records=records)])
    document["sha256"] = h.digest(document)
    PLAN.mkdir()
    h.dump(PLAN / "plan.json", document)
    checked, checksum = h.read_plan(PLAN)
    require(checked["batches"][0]["factions"] == [s["faction"] for s in seats], "Plan faction drift")
    return checksum


def prepare():
    require(not PLAN.exists() and not CHECKED.exists() and not PREFLIGHT.exists(), "Refusing to overwrite prepared artifacts")
    source, seats = frozen_inputs()
    rules, dll = configure()
    CHECKED.write_bytes(SOURCE_LUA.read_bytes())
    subprocess.run(["luac", "-p", str(CHECKED)], check=True)
    checksum = make_plan(seats)
    mapdir = PREFLIGHT / "variants" / VARIANT
    make_map(mapdir, [s["faction"] for s in seats], [])
    (mapdir / "test.lua").write_bytes(CHECKED.read_bytes())
    validate_map(mapdir, seats)
    h.dump(HERE / "progression-paid-preflight-93138-r2.json", dict(
        status="preflight-verified", seed=SEED, evidence_hash=source["evidence"], plan_sha256=checksum,
        source_lua_sha256=sha(SOURCE_LUA), checked_lua_sha256=sha(CHECKED), rules_hash=rules,
        dll_hash=dll, seats=seats, playable_seats=["Multi0"],
        nonplayable_seats=[s["owner"] for s in seats if s["owner"] != "Multi0"],
        playability_deviation="Source plan called all six seats playable. The direct launch blocked with six required human seats; r2 retains locked nonbot faction seats but uses the known launchable Multi0-only setup. Paired queue/cash results remain scripted Player.Build evidence, not five additional human orders.",
        preplaced_actor_blocks=0, runtime=str(DEV), interpretation=source["interpretation"]))
    print(f"Progression preflight passed plan={checksum} lua={sha(CHECKED)} rules={rules} seats=6")


def validate_run(args):
    plan, checksum = h.read_plan(args.plan)
    out = Path(args.out).resolve()
    setup = load(out / "setup.json")
    receipt = load(out / "receipt.json")
    source, seats = frozen_inputs()
    require(setup["seed"] == SEED and setup["plan_sha256"] == checksum, "Wrong seed or generated plan")
    require(setup["rules_hash"] == EXPECTED_RULES and setup["dll_hash"] == EXPECTED_DLL, "Wrong runtime")
    require(receipt["status"] == "ok" and receipt["exit_code"] == 0, "Match did not exit cleanly")
    logs = Path(receipt["support"]) / "Logs"
    require(not list(logs.glob("exception-*.log")), "Runtime exception log")
    pattern = re.compile(
        r"Fatal Lua Error:|Exception of type `System\.|Uncaught CLR exception|Unhandled exception|"
        r"\[PROGRESS01\].*event=fail|\[PROGRESS01BATCH\]\s+success=false|\[BATCH_FAIL\]",
        re.IGNORECASE)
    failures = []
    for path in logs.rglob("*.log"):
        body = path.read_text(encoding="utf-8-sig", errors="replace")
        if pattern.search(body):
            failures.append(path.name)
    require(not failures, "Failure marker in raw logs: " + ",".join(failures))
    lua_path = logs / "lua.log"
    require(sha(lua_path) == receipt["lua_sha256"], "Lua log receipt hash mismatch")
    server = (logs / "server.log").read_text(encoding="utf-8-sig", errors="replace")
    require(set(re.findall(r"DEV SEED pinned - RandomSeed=(\d+)\b", server)) == {str(SEED)}, "Unpinned seed")
    lua = lua_path.read_text(encoding="utf-8-sig", errors="replace")
    require(lua.count("[PROGRESS01BATCH] success=true reason=three-mirrors") == 1, "Three mirrored pairs did not finish")
    parsed = [line for line in lua.splitlines() if line.startswith("[PROGRESS01] owner=")]
    by_owner = {}
    for spec in seats:
        owner = spec["owner"]
        rows = [line for line in parsed if f"owner={owner} " in line]
        require(any("event=start " in line and f"faction={spec['faction']}" in line for line in rows),
                f"Missing verified start for {owner}")
        ends = [line for line in rows if "event=end " in line]
        require(len(ends) == 1 and f"cash={spec['expected_cash']}" in ends[0] and
                "count=2" in ends[0] and "radar=false" in ends[0], f"Bad final receipt for {owner}")
        require(sum("event=order " in line for line in rows) == 2, f"Expected two local unit orders for {owner}")
        require(sum("event=second " in line for line in rows) == 1, f"Missing second unit receipt for {owner}")
        paid = spec["role"] == "paid"
        require(sum("event=paid " in line for line in rows) == (1 if paid else 0), f"Upgrade debit mismatch for {owner}")
        require(any("event=gate " in line for line in rows), f"Missing radar gate receipt for {owner}")
        by_owner[owner] = rows
    evidence = dict(status="paid-progression-runtime-verified", started_utc=setup["started_utc"],
        ended_utc=receipt["ended_utc"], active_seconds=receipt["active_seconds"], seed=SEED,
        source_evidence_hash=source["evidence"], source_lua_sha256=sha(SOURCE_LUA),
        plan_sha256=checksum, lua_sha256=receipt["lua_sha256"], rules_hash=setup["rules_hash"],
        dll_hash=setup["dll_hash"], paid_owners=[s["owner"] for s in seats if s["role"] == "paid"],
        playable_seats=["Multi0"], nonplayable_seats=[s["owner"] for s in seats if s["owner"] != "Multi0"],
        playability_deviation="Source plan called all six seats playable. The direct launch blocked with six required human seats; r2 retains locked nonbot faction seats but uses the known launchable Multi0-only setup. Paired queue/cash results remain scripted Player.Build evidence, not five additional human orders.",
        final_cash={s["owner"]: s["expected_cash"] for s in seats}, case_markers=by_owner,
        claims="Verified queues, upgrade prerequisite/debit, unit purchases and final cash only; no weapon damage effect claim.")
    h.dump(out / "progression-paid-evidence.json", evidence)
    print(f"Progression paid-upgrade block verified in {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "preflight", "run", "validate"])
    args = parser.parse_args()
    configure()
    if args.command == "prepare":
        prepare()
        return
    require(PLAN.is_dir() and CHECKED.is_file(), "Progression pack is not prepared")
    if args.command == "preflight":
        source, seats = frozen_inputs()
        validate_map(PREFLIGHT / "variants" / VARIANT, seats)
        subprocess.run(["luac", "-p", str(CHECKED)], check=True)
        require(sha(CHECKED) == sha(SOURCE_LUA), "Checked Lua differs from frozen source")
        print("Progression map and Lua preflight recheck passed")
        return
    if args.command == "validate":
        validate_run(SimpleNamespace(plan=PLAN, out=OUTPUT))
        return
    require(not OUTPUT.exists(), f"Refusing to overwrite {OUTPUT}")
    h.run(SimpleNamespace(plan=PLAN, batch=0, seed=SEED, out=OUTPUT, rooms=1))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
