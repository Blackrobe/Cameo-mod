"""Prepare, preflight, run, and verify the isolated Futuretech Capture-01 pilot."""
import argparse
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
HARNESS = ROOT / "harness"
REPO = Path(r"C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-defenses")
DEV = HERE / "runtime-lean-paired"
INPUT = ROOT / "combat-coverage" / "capture-01"
INPUT_PLAN = INPUT / "plan.json"
INPUT_SCRIPT = INPUT / "capture-futuretech.lua"
EXPECTED_INPUT_PLAN = "cab3de1905902e27316b42f32b9f9328c22512495600a1505f6a4874208b0a00"
EXPECTED_INPUT_SCRIPT = "0e161e8a708280d1f71862c9f5cee2e356fd035f3d655b57bbe3f0be4179c967"
EXPECTED_RULES = "d9bca9e2fa09800d"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
VARIANT = "capture01_futuretech_r4"
SEED = 93130
PLAN = HERE / "capture01-futuretech-plan-r4"
CHECKED_SCRIPT = HERE / "capture01-futuretech-checked-r4.lua"
PREFLIGHT_MAP = HERE / "capture01-futuretech-preflight-r4"
OUTPUT = HERE / "capture01-futuretech-93130-r4"

sys.path.insert(0, str(HARNESS))
import arena_batch as h
import army_trial as arm
import unit_arena as arena

RULES = """World:
	LuaScript:
		Scripts: test.lua
	-CrateSpawner:
	-SpawnStartingUnits:
	-MapStartingLocations:
	-AdaptiveGameSpeed:
	MapOptions:
		GameSpeed: maximum
		GameSpeedDropdownLocked: True
		ShortGameCheckboxEnabled: False
Player:
	-ConquestVictoryConditions:
	Shroud:
		FogCheckboxEnabled: False
		ExploredMapCheckboxEnabled: True
	PlayerResources:
		DefaultCash: 12345
	LobbyPrerequisiteDropdown@QUEUETYPE:
		Default: multipleproductionqueues
	LobbyPrerequisiteCheckbox@REUSABLEENGINEERS:
		Enabled: False
"""

PLAYER_BLOCKS = """Players:
	PlayerReference@Neutral:
		Name: Neutral
		OwnsWorld: True
		NonCombatant: True
		Faction: Random
	PlayerReference@Creeps:
		Name: Creeps
		NonCombatant: True
		Faction: Random
		Enemies: Multi0, Multi1
	PlayerReference@Referee:
		Name: Referee
		Playable: False
		Required: False
		AllowBots: False
		NonCombatant: True
		Faction: td_gdi
		LockFaction: True
		StartingUnitsClass: empty
	PlayerReference@Multi0:
		Name: Multi0
		Playable: True
		Required: True
		AllowBots: False
		Faction: futuretech
		LockFaction: True
		LockSpawn: True
		StartingUnitsClass: empty
		Enemies: Creeps, Multi1
	PlayerReference@Multi1:
		Name: Multi1
		Playable: False
		Required: False
		AllowBots: False
		Faction: tkm
		LockFaction: True
		LockSpawn: True
		StartingUnitsClass: empty
		Enemies: Creeps, Multi0
"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_script_text():
    source = INPUT_SCRIPT.read_text(encoding="utf-8-sig")
    require(sha(INPUT_SCRIPT) == EXPECTED_INPUT_SCRIPT, "Futuretech source script hash changed")
    marker = "local function live(a) return a and a.IsInWorld and not a.IsDead end"
    extra = marker + "\nlocal function owned(pl)\n  local total = 0\n  for _, a in ipairs(Map.ActorsInWorld) do\n    if live(a) and a.Type ~= 'player' and a.Owner == pl then total = total + 1 end\n  end\n  return total\nend"
    source, n_owned = source.replace(marker, extra, 1), source.count(marker)
    require(n_owned == 1, "Could not add empty-seat witness")

    world_marker = '  oa=p.AddPrimaryObjective("Test construction yard entry")'
    world_extra = ('  if not p or not q then log("end", "success=false reason=player-resolution"); ended=true; return end\n' +
                   world_marker)
    require(source.count(world_marker) == 1, "WorldLoaded objective anchor changed")
    source = source.replace(world_marker, world_extra, 1)

    seat_marker = 'log("seat","a="..p.Faction.." b="..q.Faction.." botA="..tostring(p.IsBot).." botB="..tostring(q.IsBot)..'
    seat_extra = 'log("seat","idA="..p.InternalName.." idB="..q.InternalName.." a="..p.Faction.." b="..q.Faction.." botA="..tostring(p.IsBot).." botB="..tostring(q.IsBot)..'
    require(source.count(seat_marker) == 1, "Seat log anchor changed")
    source = source.replace(seat_marker, seat_extra, 1)

    identity_marker = 'if not need(p.Faction==spec.a and q.Faction==spec.b and not p.IsBot and not q.IsBot,"seats") then return end'
    identity_extra = 'if not need(p.InternalName=="Multi0" and q.InternalName=="Multi1" and p.Faction==spec.a and q.Faction==spec.b and not p.IsBot and not q.IsBot,"seats") then return end'
    require(source.count(identity_marker) == 1, "Seat identity anchor changed")
    source = source.replace(identity_marker, identity_extra, 1)

    fixture_marker = "    fixture(p,spec.home,13,6)"
    empty_witness = ('    local ownedA, ownedB = owned(p), owned(q)\n' +
                     '    log("empty", "sideA="..ownedA.." sideB="..ownedB)\n' +
                     '    if not need(ownedA==0 and ownedB==0,"starting-owned-actors") then return end\n' +
                     fixture_marker)
    require(source.count(fixture_marker) == 1, "Fixture creation anchor changed")
    source = source.replace(fixture_marker, empty_witness, 1)
    return source


def fixture(_record):
    return ["capture01-futuretech", "futuretech", "tkm"]


def render(cases, rooms=1):
    require(rooms == 1, "Capture-01 pilot is serial")
    require(len(cases) == 1, "Expected one capture script per clean map")
    return CHECKED_SCRIPT.read_text(encoding="utf-8-sig")


def configure():
    arena.DEV = DEV
    arena.TEMPLATE = REPO / "mods" / "cameo" / "maps" / "ai_fransbot_smoke_20260928"
    arena.VARIANT = VARIANT

    def capture_make_map(folder, factions, cases):
        require(factions == ["futuretech", "tkm"], f"Wrong capture factions: {factions}")
        folder.mkdir(parents=True)
        map_path = folder / "map.yaml"
        source = (arena.TEMPLATE / "map.yaml").read_text(encoding="utf-8-sig")
        require("MapSize: 98,98" in source and "Tileset: RA_DESERT" in source,
                "Clear arena map template changed")
        require(source.count("Players:") == 1, "Map player anchor changed")
        prefix = source[:source.index("Players:")]
        title = re.sub(r"(?m)^Title: .*?$", "Title: Capture-01 Futuretech vs TKM", prefix, count=1)
        require(title != prefix, "Map title anchor missing")
        rules_marker = "Rules: rules.yaml"
        map_text = title + PLAYER_BLOCKS + "\nActors:\n\n" + rules_marker + "\n"
        map_path.write_text(map_text, encoding="utf-8")
        (folder / "rules.yaml").write_text(RULES, encoding="utf-8")
        (folder / "map.png").write_bytes((arena.TEMPLATE / "map.png").read_bytes())
        cells = 98 * 98
        header = struct.pack("<BHHIII", 2, 98, 98, 17, 0, 17 + cells * 3)
        (folder / "map.bin").write_bytes(header + struct.pack("<HB", 255, 0) * cells + bytes(cells * 2))
        validate_map(folder)

    h.arena = arena
    h.fixture = fixture
    h.render = render
    h.validate = validate_run
    h.checked_fingerprint = lambda: arm.runtime_fingerprint(h)
    h._fingerprint = h._stat = None
    arena.make_map = capture_make_map
    rules, dll = h.checked_fingerprint()
    require(rules == EXPECTED_RULES, f"Wrong W3 rules fingerprint: {rules}")
    require(dll == EXPECTED_DLL, f"Wrong W3 DLL fingerprint: {dll}")
    require(DEV.is_dir() and arena.TEMPLATE.is_dir(), "Private runtime or map template missing")
    return rules, dll


def validate_map(folder):
    map_text = (folder / "map.yaml").read_text(encoding="utf-8-sig")
    rules_text = (folder / "rules.yaml").read_text(encoding="utf-8-sig")
    require("PlayerReference@Multi0:" in map_text and "PlayerReference@Multi1:" in map_text and
            "PlayerReference@Referee:" in map_text, "Missing named capture seats")
    require(map_text.count("Playable: True") == 1 and "PlayerReference@Referee:\n\t\tName: Referee\n\t\tPlayable: False" in map_text,
            "Capture pilot has an invalid playable/Referee configuration")
    require("Faction: futuretech" in map_text and "Faction: tkm" in map_text and
            "LockFaction: True" in map_text, "Capture factions are not locked")
    actor_block = map_text.split("Actors:", 1)[1].split("Rules: rules.yaml", 1)[0]
    require(not any(line.startswith("\t") for line in actor_block.splitlines()),
            "Capture map has preplaced actors")
    require("-SpawnStartingUnits:" in rules_text and "-MapStartingLocations:" in rules_text,
            "Starting actors or locations are enabled")
    require("DefaultCash: 12345" in rules_text and "Default: multipleproductionqueues" in rules_text and
            "Enabled: False" in rules_text, "Cash or lobby options differ from Capture-01")
    data = (folder / "map.bin").read_bytes()
    require(len(data) >= 17, "Map binary is truncated")
    _, width, height, _, _, _ = struct.unpack("<BHHIII", data[:17])
    require((width, height) == (98, 98), f"Wrong map dimensions {(width,height)}")
    cells = width * height
    require(len(data) == 17 + cells * 5, "Unexpected empty arena map binary length")
    resource_layer = data[17 + cells*3:]
    require(not any(resource_layer), "Capture map has hidden resource or height cells")
    for y in range(3, 37):
        for x in range(4, 59):
            offset = 17 + 3 * (y * width + x)
            tile, overlay = struct.unpack("<HB", data[offset:offset+3])
            require(tile == 255 and overlay == 0, f"Non-clear tile/resource at {x},{y}")


def prepare():
    require(sha(INPUT_PLAN) == EXPECTED_INPUT_PLAN, "Capture-01 source plan hash changed")
    source = load(INPUT_PLAN)
    futuretech = source["arms"][0]
    require(futuretech["a"] == "futuretech" and futuretech["b"] == "tkm" and
            futuretech["reuse"] == 0 and futuretech["price"] == 500 and
            futuretech["guards"] == 4 and futuretech["screen_price"] == 480,
            "Futuretech pilot specification changed")
    require(sha(INPUT_SCRIPT) == futuretech["sha256"] == EXPECTED_INPUT_SCRIPT,
            "Futuretech script no longer matches the frozen plan")
    require(not PLAN.exists() and not CHECKED_SCRIPT.exists() and not PREFLIGHT_MAP.exists(),
            "Capture pilot preparation already exists; refusing overwrite")
    CHECKED_SCRIPT.write_text(checked_script_text(), encoding="utf-8")
    subprocess.run(["luac", "-p", str(CHECKED_SCRIPT)], check=True)
    plan = dict(version=1, budget=10000, source_sha256=EXPECTED_INPUT_PLAN, skipped=[], batches=[dict(
        index=0, factions=["futuretech", "tkm"], terrain="clear", room_safe=False, mixed=False,
        records=[dict(actor_id="futuretech_engineer", opponent="tkm_constructionyard", role="capture",
                      count=1, hp=5000, enemy_count=1, enemy_hp=5000, kind="inf", enemy_kind="bld",
                      gap=24, orientation=1)] )])
    plan["sha256"] = h.digest(plan)
    PLAN.mkdir()
    h.dump(PLAN / "plan.json", plan)
    packed, plan_sha = h.read_plan(PLAN)
    require(len(packed["batches"][0]["records"]) == 1, "Pilot plan record count mismatch")
    map_folder = PREFLIGHT_MAP / "variants" / VARIANT
    arena.make_map(map_folder, ["futuretech", "tkm"], packed["batches"][0]["records"])
    (map_folder / "test.lua").write_text(render([fixture(packed["batches"][0]["records"][0])]), encoding="utf-8")
    validate_map(map_folder)
    h.dump(HERE / "capture01-futuretech-preflight-r4.json", dict(
        status="preflight-verified", seed=SEED, plan_sha256=plan_sha,
        capture01_plan_sha256=EXPECTED_INPUT_PLAN, source_script_sha256=EXPECTED_INPUT_SCRIPT,
        checked_script_sha256=sha(CHECKED_SCRIPT), rules_hash=EXPECTED_RULES, dll_hash=EXPECTED_DLL,
        map=VARIANT, factions=["futuretech", "tkm"], map_actor_blocks=0,
        clear_region=[4, 58, 3, 36], human_playable=["Multi0"], nonplayable=["Multi1", "Referee"],
        cash=12345, no_income=True, multi_production_queues=True, reusable_engineers=False,
        evidence="Private copy only; source plan and capture Lua remain unchanged."))
    print(f"Capture-01 Futuretech preflight passed: plan {plan_sha}, checked Lua {sha(CHECKED_SCRIPT)}")


def validate_run(args):
    plan, checksum = h.read_plan(args.plan)
    out = args.out.resolve()
    setup, receipt = load(out / "setup.json"), load(out / "receipt.json")
    require(setup["seed"] == SEED and setup["plan_sha256"] == checksum, "Wrong capture seed or plan")
    mapdir = out / "variants" / VARIANT
    require(all(sha(mapdir / name) == value for name, value in setup["map_hashes"].items()),
            "Capture map changed during launch")
    require(receipt["status"] == "ok" and receipt["exit_code"] == 0, "Capture match failed")
    logs = Path(receipt["support"]) / "Logs"
    require(not any(logs.glob("exception-*.log")), "Capture match emitted an exception")
    lua_path = logs / "lua.log"
    require(sha(lua_path) == receipt["lua_sha256"], "Capture Lua receipt hash mismatch")
    server = (logs / "server.log").read_text(encoding="utf-8-sig")
    require(set(re.findall(r"DEV SEED pinned - RandomSeed=(\d+)\b", server)) == {str(SEED)},
            "Capture seed was not pinned")
    lua = lua_path.read_text(encoding="utf-8-sig")
    markers = [line for line in lua.splitlines() if line.startswith("[CAPTURE01]")]
    require(markers, "Capture probe produced no marker records")
    seat = [x for x in markers if "event=seat " in x]
    empty = [x for x in markers if "event=empty " in x]
    require(len(seat) == 1 and "idA=Multi0 idB=Multi1" in seat[0] and
            "a=futuretech b=tkm" in seat[0] and "botA=false botB=false" in seat[0],
            "Capture seats did not resolve to the named factions without bots")
    require(len(empty) == 1 and "sideA=0 sideB=0" in empty[0],
            "Capture sides were not genuinely empty before fixture creation")
    end = [x for x in markers if "event=end " in x]
    require(len(end) == 1 and "success=true reason=complete" in end[0],
            "Futuretech capture pilot did not complete")
    for attempt in (1, 2):
        require(any(f"event=queue attempt={attempt} sent=true busy=true" in x for x in markers),
                f"Missing real engineer queue attempt {attempt}")
        require(any(f"event=paid attempt={attempt} debit=500" in x for x in markers),
                f"Missing $500 engineer debit for attempt {attempt}")
    require(sum("event=guard " in x and "stance=Defend" in x for x in markers) == 4,
            "Not all four paid guards reached Defend")
    require(any("event=screen " in x and "id=tkm_rifleman count=4 paid=480" in x for x in markers),
            "Matched guard purchase/debit was not confirmed")
    require(any("event=captured attempt=2 who=futuretech_engineer from=Multi1 to=Multi0" in x for x in markers),
            "Open purchase did not transfer the TKM yard to Futuretech")
    require(any("event=foreign-debit id=tkm_powerplant debit=400" in x and "placement=unproven" in x for x in markers),
            "Captured yard debit was not confirmed")
    h.dump(out / "capture01-futuretech-evidence.json", dict(
        status="mechanics-verified", started_utc=setup["started_utc"], ended_utc=receipt["ended_utc"],
        active_seconds=receipt["active_seconds"], seed=SEED, plan_sha256=checksum,
        source_plan_sha256=EXPECTED_INPUT_PLAN, source_script_sha256=EXPECTED_INPUT_SCRIPT,
        checked_script_sha256=sha(CHECKED_SCRIPT), rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"],
        seat_check=seat[0], empty_seat_check=empty[0], end=end[0], capture_markers=markers,
        source_placement="verified from clean private map and zero-owned-actor Lua receipt; no source actor edits"))
    print(f"Futuretech Capture-01 pilot verified in {out}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare")
    sub.add_parser("preflight")
    sub.add_parser("validate")
    q = sub.add_parser("run")
    q.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    configure()
    if args.command == "prepare":
        prepare(); return
    if args.command == "validate":
        validate_run(SimpleNamespace(plan=PLAN, out=OUTPUT)); return
    require(PLAN.is_dir() and CHECKED_SCRIPT.is_file(), "Capture pilot is not prepared")
    if args.command == "preflight":
        validate_map(PREFLIGHT_MAP / "variants" / VARIANT)
        subprocess.run(["luac", "-p", str(CHECKED_SCRIPT)], check=True)
        print("Capture-01 Futuretech clean-map/Lua preflight recheck passed")
        return
    require(not args.out.exists(), f"Refusing to overwrite {args.out}")
    h.run(SimpleNamespace(plan=PLAN, batch=0, seed=SEED, out=args.out.resolve(), rooms=1))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
