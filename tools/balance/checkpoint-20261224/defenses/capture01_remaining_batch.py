"""Run TS Nod, AsianAlliance, and TKM Capture-01 pairs in one isolated game load."""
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
INPUT = ROOT / "combat-coverage" / "capture-01"
SOURCE_PLAN = INPUT / "plan.json"
TEMPLATE = INPUT / "template.lua"
EXPECTED_PLAN = "cab3de1905902e27316b42f32b9f9328c22512495600a1505f6a4874208b0a00"
EXPECTED_RULES = "d9bca9e2fa09800d"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
VARIANT = "capture01_remaining_batch_93132_r1"
SEED = 93132
PLAN = HERE / "capture01-remaining-plan-93132-r1"
CHECKED_SCRIPT = HERE / "capture01-remaining-checked-93132-r1.lua"
PREFLIGHT_MAP = HERE / "capture01-remaining-preflight-93132-r1"
OUTPUT = HERE / "capture01-remaining-run-93132-r1"

sys.path.insert(0, str(ROOT / "harness"))
import arena_batch as h
import army_trial as arm
import unit_arena as arena

DEV = HERE / "runtime-lean-paired"
TEMPLATE_MAP = Path(r"C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-defenses\mods\cameo\maps\ai_fransbot_smoke_20260928")
CASES = [
    ("ts_nod", "Multi0", "Multi1", 0),
    ("asianalliance", "Multi2", "Multi3", 30),
    ("tkm", "Multi4", "Multi5", 60),
]
PAIR_ENEMIES = {
    "Multi0": "Multi1", "Multi1": "Multi0",
    "Multi2": "Multi3", "Multi3": "Multi2",
    "Multi4": "Multi5", "Multi5": "Multi4",
}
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lua_value(value):
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "{" + ",".join(lua_value(v) for v in value) + "}"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def source_specs():
    require(sha(SOURCE_PLAN) == EXPECTED_PLAN, "Capture-01 frozen plan hash changed")
    plan = load(SOURCE_PLAN)
    require(sha(TEMPLATE) == plan["template"], "Capture-01 template no longer matches plan")
    by_faction = {x["a"]: x for x in plan["arms"]}
    selected = []
    for faction, owner, guard, yoff in CASES:
        rec = dict(by_faction[faction])
        script = INPUT / rec["script"]
        require(sha(script) == rec["sha256"], f"{faction} generated source hash changed")
        require(rec["a"] == faction and rec["price"] in (500, 600), f"Unexpected arm {faction}")
        rec.update(test_id=faction, owner=owner, guard=guard, yoff=yoff)
        selected.append(rec)
    return plan, selected


def make_script(specs):
    source = TEMPLATE.read_text(encoding="utf-8-sig")
    require(source.count("local spec = CAPTURE_SPEC") == 1, "Template spec anchor changed")
    source = source.replace("local spec = CAPTURE_SPEC\n", "", 1)

    log_old = 'print("[CAPTURE01] tick=" .. time() .. " actor=" .. spec.eng .. " event=" .. e .. " " .. m)'
    log_new = 'print("[CAPTURE01] case=" .. spec.test_id .. " tick=" .. time() .. " actor=" .. spec.eng .. " event=" .. e .. " " .. m)'
    require(source.count(log_old) == 1, "Log anchor changed")
    source = source.replace(log_old, log_new, 1)

    live_marker = "local function live(a) return a and a.IsInWorld and not a.IsDead end"
    owned_helper = (live_marker + "\nlocal function owned(pl)\n  local total=0\n  for _,a in ipairs(Map.ActorsInWorld) do\n" +
                    "    if live(a) and a.Type~='player' and a.Owner==pl then total=total+1 end\n  end\n  return total\nend")
    require(source.count(live_marker) == 1, "Live helper anchor changed")
    source = source.replace(live_marker, owned_helper, 1)

    finish_old = '''local function finish(ok,why)
  if ended then return end
  ended=true
  log("end","success="..tostring(ok).." reason="..why.." phase="..phase.." paidA="..(sourceCash-funds(p)))
  q.MarkFailedObjective(ob)
  p.MarkFailedObjective(oa)
end'''
    finish_new = '''local function finish(ok,why)
  if ended then return end
  ended=true
  passed=ok
  failure=why
  log("end","success="..tostring(ok).." reason="..why.." phase="..phase.." paidA="..(sourceCash-funds(p)))
end'''
    require(source.count(finish_old) == 1, "Finish anchor changed")
    source = source.replace(finish_old, finish_new, 1)
    source = source.replace("local captured,death,contact,sourceCash,attackerPower,defenderPower,amountAfter",
                            "local captured,death,contact,sourceCash,attackerPower,defenderPower,amountAfter\nlocal passed,failure", 1)

    world_start = source.index("WorldLoaded=function()")
    tick_start = source.index("\nTick=function()", world_start)
    world = '''local world_loaded=function()
  p=Player.GetPlayer(spec.owner)
  q=Player.GetPlayer(spec.guard)
  if not p or not q then
    print("[CAPTURE01] case="..spec.test_id.." event=identity ok=false reason=player-resolution")
    ended=true; passed=false; failure="player-resolution"; return
  end
  log("seat","idA="..p.InternalName.." idB="..q.InternalName.." a="..p.Faction.." b="..q.Faction.." botA="..tostring(p.IsBot).." botB="..tostring(q.IsBot))
  if p.InternalName~=spec.owner or q.InternalName~=spec.guard or p.Faction~=spec.a or q.Faction~=spec.b or p.IsBot or q.IsBot then
    log("identity","ok=false reason=seat-mismatch")
    ended=true; passed=false; failure="seat-mismatch"; return
  end
  local ownedA,ownedB=owned(p),owned(q)
  log("empty","sideA="..ownedA.." sideB="..ownedB)
  if ownedA~=0 or ownedB~=0 then
    log("end","success=false reason=starting-owned-actors")
    ended=true; passed=false; failure="starting-owned-actors"; return
  end
  oa=p.AddPrimaryObjective("Test construction yard entry")
  ob=q.AddPrimaryObjective("Defend the construction yard")
  sourceCash=12345
  began=time()
  enter("setup",500)
end'''
    source = source[:world_start] + world + source[tick_start:]
    source = source.replace("\nTick=function()", "\nlocal case_tick=function()", 1)

    positions = {
        "fixture(p,spec.home,13,6)": "fixture(p,spec.home,13,6+spec.yoff)",
        "fixture(p,spec.power,7,6)": "fixture(p,spec.power,7,6+spec.yoff)",
        "fixture(p,spec.producer,9,18)": "fixture(p,spec.producer,9,18+spec.yoff)",
        "fixture(q,spec.yard,38,18)": "fixture(q,spec.yard,38,18+spec.yoff)",
        "fixture(q,spec.plant,47,6)": "fixture(q,spec.plant,47,6+spec.yoff)",
        "fixture(q,spec.barracks,43,28)": "fixture(q,spec.barracks,43,28+spec.yoff)",
        "local y=19+spec.offsets[i]": "local y=19+spec.offsets[i]+spec.yoff",
        "place(subj,18,19)": "place(subj,18,19+spec.yoff)",
        "atXY(subj,18,19)": "atXY(subj,18,19+spec.yoff)",
    }
    for old, new in positions.items():
        require(source.count(old) == 1, f"Position anchor changed: {old}")
        source = source.replace(old, new, 1)

    body = "local function make_case(spec)\n" + source + '''
return {
  world=world_loaded,
  tick=case_tick,
  done=function() return ended end,
  success=function() return passed end,
  finalize=function()
    if p and oa then p.MarkFailedObjective(oa) end
    if q and ob then q.MarkFailedObjective(ob) end
  end
}
end
'''
    cases = "local specs={" + ",".join("{" + ",".join(k + "=" + lua_value(v) for k, v in s.items()) + "}" for s in specs) + "}\n"
    orchestration = '''local cases={}
for _,spec in ipairs(specs) do cases[#cases+1]=make_case(spec) end
local completed=false
WorldLoaded=function()
  for _,c in ipairs(cases) do c.world() end
end
Tick=function()
  if completed then return end
  local all=true
  for _,c in ipairs(cases) do
    if not c.done() then c.tick() end
    if not c.done() then all=false end
  end
  if all then
    completed=true
    local success=true
    for _,c in ipairs(cases) do if c.success()~=true then success=false end end
    print("[CAPTURE01BATCH] success="..tostring(success).." completed="..#cases)
    for _,c in ipairs(cases) do c.finalize() end
  end
end
'''
    return cases + body + orchestration


def player_blocks(specs):
    blocks = ["Players:", "\tPlayerReference@Neutral:", "\t\tName: Neutral", "\t\tOwnsWorld: True",
              "\t\tNonCombatant: True", "\t\tFaction: Random", "\tPlayerReference@Creeps:",
              "\t\tName: Creeps", "\t\tNonCombatant: True", "\t\tFaction: Random",
              "\t\tEnemies: Multi0, Multi1, Multi2, Multi3, Multi4, Multi5",
              "\tPlayerReference@Referee:", "\t\tName: Referee", "\t\tPlayable: False",
              "\t\tRequired: False", "\t\tAllowBots: False", "\t\tNonCombatant: True",
              "\t\tFaction: td_gdi", "\t\tLockFaction: True", "\t\tStartingUnitsClass: empty"]
    owner_info = {}
    for s in specs:
        owner_info[s["owner"]] = (s["a"], s["owner"] == "Multi0", s["guard"])
        owner_info[s["guard"]] = (s["b"], False, s["owner"])
    for idx in range(6):
        name = f"Multi{idx}"
        faction, playable, enemy = owner_info[name]
        blocks.extend([f"\tPlayerReference@{name}:", f"\t\tName: {name}",
                       f"\t\tPlayable: {str(playable)}", f"\t\tRequired: {str(playable)}",
                       "\t\tAllowBots: False", f"\t\tFaction: {faction}", "\t\tLockFaction: True",
                       "\t\tLockSpawn: True", "\t\tStartingUnitsClass: empty", f"\t\tEnemies: {enemy}"])
    return "\n".join(blocks) + "\n"


def validate_map(folder, specs):
    text = (folder / "map.yaml").read_text(encoding="utf-8-sig")
    rules = (folder / "rules.yaml").read_text(encoding="utf-8-sig")
    require(text.count("Playable: True") == 1, "Expected only Multi0 playable")
    require("PlayerReference@Referee:\n\t\tName: Referee\n\t\tPlayable: False" in text,
            "Referee is enabled")
    for s in specs:
        require(text.count(f"PlayerReference@{s['owner']}:" ) == 1 and
                text.count(f"PlayerReference@{s['guard']}:" ) == 1, "Missing case seat")
        require(f"Faction: {s['a']}" in text and f"Faction: {s['b']}" in text,
                f"Wrong factions for {s['test_id']}")
    require("Actors:\n\nRules: rules.yaml" in text, "Map has preplaced actor blocks")
    require("-SpawnStartingUnits:" in rules and "-MapStartingLocations:" in rules,
            "Map enables starting actors or locations")
    require("DefaultCash: 12345" in rules and "Default: multipleproductionqueues" in rules and
            "Enabled: False" in rules, "Wrong capture lobby settings")
    data = (folder / "map.bin").read_bytes()
    _, width, height, _, _, _ = struct.unpack("<BHHIII", data[:17])
    require((width, height) == (98, 98) and len(data) == 17 + width * height * 5,
            "Unexpected flat arena map size")
    cells = width * height
    require(not any(data[17 + cells * 3:]), "Hidden resource/height cells found")
    for y in range(3, 97):
        for x in range(4, 59):
            off = 17 + 3 * (y * width + x)
            tile, overlay = struct.unpack("<HB", data[off:off + 3])
            require(tile == 255 and overlay == 0, f"Blocked tile at {x},{y}")


def configure(specs):
    arena.DEV = DEV
    arena.TEMPLATE = TEMPLATE_MAP
    arena.VARIANT = VARIANT
    require(TEMPLATE_MAP.is_dir(), "Known clear arena template missing")

    def make_map(folder, factions, records):
        expected = [s["a"] for s in specs] + [s["b"] for s in specs]
        require(factions == expected, f"Unexpected case faction list: {factions}")
        folder.mkdir(parents=True)
        template_map = (TEMPLATE_MAP / "map.yaml").read_text(encoding="utf-8-sig")
        require("MapSize: 98,98" in template_map and "Tileset: RA_DESERT" in template_map,
                "Clear arena template changed")
        prefix = template_map[:template_map.index("Players:")]
        prefix = re.sub(r"(?m)^Title: .*?$", "Title: Capture-01 TS Nod, AsianAlliance and TKM", prefix, count=1)
        map_text = prefix + player_blocks(specs) + "\nActors:\n\nRules: rules.yaml\n"
        (folder / "map.yaml").write_text(map_text, encoding="utf-8")
        (folder / "rules.yaml").write_text(RULES, encoding="utf-8")
        (folder / "map.png").write_bytes((TEMPLATE_MAP / "map.png").read_bytes())
        cells = 98 * 98
        header = struct.pack("<BHHIII", 2, 98, 98, 17, 0, 17 + cells * 3)
        (folder / "map.bin").write_bytes(header + struct.pack("<HB", 255, 0) * cells + bytes(cells * 2))
        validate_map(folder, specs)

    h.arena = arena
    h.fixture = lambda record: [record["actor_id"], 1, record["opponent"], 1, 24, 1, "inf", "bld"]
    h.render = lambda records, rooms=1: CHECKED_SCRIPT.read_text(encoding="utf-8-sig")
    h.validate = validate_run
    h.checked_fingerprint = lambda: arm.runtime_fingerprint(h)
    h._fingerprint = h._stat = None
    arena.make_map = make_map
    rules, dll = h.checked_fingerprint()
    require(rules == EXPECTED_RULES and dll == EXPECTED_DLL, "Wrong private runtime fingerprint")
    return rules, dll


def prepare():
    source_plan, specs = source_specs()
    require(not PLAN.exists() and not CHECKED_SCRIPT.exists() and not PREFLIGHT_MAP.exists(),
            "Team batch preparation already exists; refusing overwrite")
    rules, dll = configure(specs)
    CHECKED_SCRIPT.write_text(make_script(specs), encoding="utf-8")
    subprocess.run(["luac", "-p", str(CHECKED_SCRIPT)], check=True)
    factions = [s["a"] for s in specs] + [s["b"] for s in specs]
    records = [dict(actor_id=s["eng"], opponent=s["yard"], role="capture", count=1,
                    enemy_count=1, gap=24, orientation=1, kind="inf", enemy_kind="bld") for s in specs]
    plan = dict(version=1, budget=10000, skipped=[], batches=[dict(
        index=0, factions=factions, terrain="clear", room_safe=False, mixed=False, records=records)])
    plan["sha256"] = h.digest(plan)
    PLAN.mkdir()
    h.dump(PLAN / "plan.json", plan)
    packed, checksum = h.read_plan(PLAN)
    mapdir = PREFLIGHT_MAP / "variants" / VARIANT
    arena.make_map(mapdir, packed["batches"][0]["factions"], packed["batches"][0]["records"])
    (mapdir / "test.lua").write_text(CHECKED_SCRIPT.read_text(encoding="utf-8-sig"), encoding="utf-8")
    h.dump(HERE / "capture01-remaining-preflight-93132-r1.json", dict(
        status="preflight-verified", seed=SEED, plan_sha256=checksum,
        source_plan_sha256=EXPECTED_PLAN, source_template_sha256=source_plan["template"],
        source_script_sha256={s["test_id"]: s["sha256"] for s in specs},
        checked_script_sha256=sha(CHECKED_SCRIPT), rules_hash=rules, dll_hash=dll,
        seat_factions={s["owner"]: s["a"] for s in specs} | {s["guard"]: s["b"] for s in specs},
        map_actor_blocks=0, playable=["Multi0"], map_rows=[0, 30, 60],
        engineer_costs={s["test_id"]: s["price"] for s in specs},
        guards={s["test_id"]: {"count": s["guards"], "total_cost": s["screen_price"]} for s in specs},
        note="One map load; three independent seat pairs and vertical lanes, no shared cash or yard state."))
    print(f"Capture-01 remaining three-pair preflight passed: plan {checksum}, Lua {sha(CHECKED_SCRIPT)}")


def validate_run(args):
    source_plan, specs = source_specs()
    plan, checksum = h.read_plan(args.plan)
    out = args.out.resolve()
    setup, receipt = load(out / "setup.json"), load(out / "receipt.json")
    require(setup["seed"] == SEED and setup["plan_sha256"] == checksum, "Wrong team seed or plan")
    mapdir = out / "variants" / VARIANT
    require(all(sha(mapdir / name) == value for name, value in setup["map_hashes"].items()),
            "Capture team map changed during run")
    require(receipt["status"] == "ok" and receipt["exit_code"] == 0, "Capture team match failed")
    logs = Path(receipt["support"]) / "Logs"
    require(not any(logs.glob("exception-*.log")), "Capture team match emitted exception")
    lua_path = logs / "lua.log"
    require(sha(lua_path) == receipt["lua_sha256"], "Capture team Lua receipt hash mismatch")
    server = (logs / "server.log").read_text(encoding="utf-8-sig")
    require(set(re.findall(r"DEV SEED pinned - RandomSeed=(\d+)\b", server)) == {str(SEED)},
            "Capture team seed was not pinned")
    lua = lua_path.read_text(encoding="utf-8-sig")
    markers = [line for line in lua.splitlines() if line.startswith("[CAPTURE01]")]
    batch = [line for line in lua.splitlines() if line.startswith("[CAPTURE01BATCH]")]
    require(len(batch) == 1 and "success=true completed=3" in batch[0], "Capture team batch failed")
    for s in specs:
        lines = [line for line in markers if f"case={s['test_id']} " in line]
        require(sum("event=seat " in line and f"idA={s['owner']} idB={s['guard']}" in line and
                    f"a={s['a']} b={s['b']}" in line and "botA=false botB=false" in line for line in lines) == 1,
                f"Wrong player identity for {s['test_id']}")
        require(sum("event=empty " in line and "sideA=0 sideB=0" in line for line in lines) == 1,
                f"Nonempty initial pair for {s['test_id']}")
        require(sum("event=end " in line and "success=true reason=complete" in line for line in lines) == 1,
                f"Incomplete case {s['test_id']}")
        for attempt in (1, 2):
            require(any(f"event=queue attempt={attempt} sent=true busy=true" in line for line in lines),
                    f"Missing queue attempt {attempt} for {s['test_id']}")
            require(any(f"event=paid attempt={attempt} debit={s['price']}" in line for line in lines),
                    f"Missing engineer debit {attempt} for {s['test_id']}")
        require(sum("event=guard " in line and "stance=Defend" in line for line in lines) == s["guards"],
                f"Defend stance receipt count differs for {s['test_id']}")
        require(any(f"event=screen id={s['rifle']} count={s['guards']} paid={s['screen_price']}" in line for line in lines),
                f"Paid guard screen differs for {s['test_id']}")
        require(any(f"event=captured attempt=2 who={s['eng']} from={s['guard']} to={s['owner']}" in line for line in lines),
                f"Capture transfer missing for {s['test_id']}")
        require(any(f"event=foreign-debit id={s['b']}_powerplant debit={s['bill']}" in line and
                    "placement=unproven" in line for line in lines), f"Captured production debit missing for {s['test_id']}")
    h.dump(out / "capture01-team-evidence.json", dict(
        status="mechanics-verified", started_utc=setup["started_utc"], ended_utc=receipt["ended_utc"],
        active_seconds=receipt["active_seconds"], seed=SEED, plan_sha256=checksum,
        source_plan_sha256=EXPECTED_PLAN, source_template_sha256=source_plan["template"],
        source_script_sha256={s["test_id"]: s["sha256"] for s in specs},
        checked_script_sha256=sha(CHECKED_SCRIPT), rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"],
        batch_marker=batch[0], case_markers={s["test_id"]: [x for x in markers if f"case={s['test_id']} " in x] for s in specs},
        note="One game; each case used distinct attacker and TKM guard seats plus a separate lane. Captured power-plant queue debit is verified; placement remains unproven."))
    print(f"Capture-01 remaining three-pair batch verified in {out}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare")
    sub.add_parser("preflight")
    sub.add_parser("validate")
    sub.add_parser("run")
    args = parser.parse_args()
    source_plan, specs = source_specs()
    configure(specs)
    if args.command == "prepare":
        prepare(); return
    require(PLAN.is_dir() and CHECKED_SCRIPT.is_file(), "Capture team pilot is not prepared")
    if args.command == "preflight":
        validate_map(PREFLIGHT_MAP / "variants" / VARIANT, specs)
        subprocess.run(["luac", "-p", str(CHECKED_SCRIPT)], check=True)
        print("Capture-01 remaining map/Lua preflight recheck passed")
        return
    if args.command == "validate":
        validate_run(SimpleNamespace(plan=PLAN, out=OUTPUT)); return
    require(not OUTPUT.exists(), f"Refusing to overwrite {OUTPUT}")
    h.run(SimpleNamespace(plan=PLAN, batch=0, seed=SEED, out=OUTPUT, rooms=1))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        sys.exit(str(exc))



