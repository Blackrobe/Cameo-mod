"""Current-rule Scrin and TS GDI fixed-defense power-state probes."""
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
EXPECTED_RULES = "d9bca9e2fa09800d"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
SEED = 93136
VARIANT = "fixed_power_pack_93136_r4"
PLAN = HERE / "fixed-power-plan-93136-r4"
CHECKED = HERE / "fixed-power-checked-93136-r4.lua"
PREFLIGHT = HERE / "fixed-power-preflight-93136-r4"
OUTPUT = HERE / "fixed-power-run-93136-r4"
DEV = HERE / "runtime-lean-paired"
TEMPLATE_MAP = Path(r"C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-defenses\mods\cameo\maps\ai_fransbot_smoke_20260928")

CASES = [
    dict(id="buzzer-normal", owner="Multi0", enemy="Multi1", faction="scrin", enemy_faction="td_gdi", row=8,
         tower="scrin_buzzer_hive", tower_count=1, tower_hp=90000, tower_cost=500, draw=10,
         target="td_gdi_minigunner", target_count=5, target_hp=22000, target_cost=110,
         source="scrin_reactor", expected="Normal", restore=False, air=False),
    dict(id="buzzer-critical-recovery", owner="Multi0", enemy="Multi1", faction="scrin", enemy_faction="td_gdi", row=17,
         tower="scrin_buzzer_hive", tower_count=1, tower_hp=90000, tower_cost=500, draw=10,
         target="td_gdi_minigunner", target_count=5, target_hp=22000, target_cost=110,
         source=None, restore_actor="scrin_reactor", expected="Critical", restore=True, air=False),
    dict(id="photon-normal", owner="Multi0", enemy="Multi1", faction="scrin", enemy_faction="td_gdi", row=26,
         tower="scrin_photon_cannon", tower_count=4, tower_hp=105000, tower_cost=1000, draw=25,
         target="td_gdi_battletank", target_count=3, target_hp=151000, target_cost=1300,
         source="scrin_reactor", expected="Normal", restore=False, air=False),
    dict(id="photon-critical-recovery", owner="Multi0", enemy="Multi1", faction="scrin", enemy_faction="td_gdi", row=35,
         tower="scrin_photon_cannon", tower_count=4, tower_hp=105000, tower_cost=1000, draw=25,
         target="td_gdi_battletank", target_count=3, target_hp=151000, target_cost=1300,
         source=None, restore_actor="scrin_reactor", expected="Critical", restore=True, air=False),
    dict(id="plasma-normal-orca", owner="Multi2", enemy="Multi3", faction="scrin", enemy_faction="ts_gdi", row=44,
         tower="scrin_plasma_missile_battery", tower_count=1, tower_hp=120000, tower_cost=1000, draw=40,
         target="ts_gdi_orcafighter", target_count=1, target_hp=62500, target_cost=2200,
         source="scrin_reactor", expected="Normal", restore=False, air=True),
    dict(id="plasma-critical-recovery-orca", owner="Multi2", enemy="Multi3", faction="scrin", enemy_faction="ts_gdi", row=53,
         tower="scrin_plasma_missile_battery", tower_count=1, tower_hp=120000, tower_cost=1000, draw=40,
         target="ts_gdi_orcafighter", target_count=1, target_hp=62500, target_cost=2200,
         source=None, restore_actor="scrin_reactor", expected="Critical", restore=True, air=True),
    dict(id="vulcan-normal", owner="Multi4", enemy="Multi5", faction="ts_gdi", enemy_faction="td_nod", row=62,
         tower="ts_gdi_vulcantower", tower_count=1, tower_hp=80000, tower_cost=600, draw=20,
         target="td_nod_minigunner", target_count=5, target_hp=22000, target_cost=130,
         source="ts_gdi_powerplant", expected="Normal", restore=False, air=False),
    dict(id="vulcan-critical-recovery", owner="Multi4", enemy="Multi5", faction="ts_gdi", enemy_faction="td_nod", row=71,
         tower="ts_gdi_vulcantower", tower_count=1, tower_hp=80000, tower_cost=600, draw=20,
         target="td_nod_minigunner", target_count=5, target_hp=22000, target_cost=130,
         source=None, restore_actor="ts_gdi_powerplant", expected="Critical", restore=True, air=False),
    dict(id="sam-normal-orca", owner="Multi6", enemy="Multi7", faction="ts_gdi", enemy_faction="ts_gdi", row=80,
         tower="ts_gdi_samtower", tower_count=1, tower_hp=100000, tower_cost=800, draw=30,
         target="ts_gdi_orcafighter", target_count=1, target_hp=62500, target_cost=2200,
         source="ts_gdi_powerplant", expected="Normal", restore=False, air=True),
    dict(id="sam-critical-recovery-orca", owner="Multi6", enemy="Multi7", faction="ts_gdi", enemy_faction="ts_gdi", row=88,
         tower="ts_gdi_samtower", tower_count=1, tower_hp=100000, tower_cost=800, draw=30,
         target="ts_gdi_orcafighter", target_count=1, target_hp=62500, target_cost=2200,
         source=None, restore_actor="ts_gdi_powerplant", expected="Critical", restore=True, air=True),
]

sys.path.insert(0, str(ROOT / "harness"))
import arena_batch as h
import army_trial as arm
import unit_arena as arena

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
"""

LUA_TEMPLATE = r'''local cases = CASES
local ix, active, failed, finished = 0, false, false, false
local p, q, towers, targets, powerActor, case, started, objectiveOwner
local firstDamage, targetInitial, lastTargetHp, restored, preRestoreHp
local objective

local function log(c, event, detail)
  print("[POWERPACK] case=" .. c.id .. " event=" .. event .. " tick=" .. DateTime.GameTime .. " " .. detail)
end
local function live(a) return a and a.IsInWorld and not a.IsDead end
local function count_units(us)
  local n, hp, maxhp = 0, 0, 0
  for _, a in ipairs(us) do
    if live(a) then n=n+1; hp=hp+a.Health; maxhp=maxhp+a.MaxHealth end
  end
  return n, hp, maxhp
end
local function fail(reason)
  if failed then return end
  failed=true; active=false
  print("[POWERPACK_FAIL] case=" .. tostring(ix) .. " reason=" .. tostring(reason))
  for _, a in ipairs(Map.ActorsInWorld) do
    if a.Type ~= "player" and a.IsInWorld and not a.IsDead and a.HasProperty("Health") then
      a.Stop(); a.Destroy()
    end
  end
  if objectiveOwner and objective then objectiveOwner.MarkFailedObjective(objective) end
end
local function clear_all()
  local n=0
  for _, a in ipairs(Map.ActorsInWorld) do
    if a.Type ~= "player" and a.IsInWorld and not a.IsDead and a.HasProperty("Health") then
      n=n+1; a.Stop(); a.Destroy()
    end
  end
  return n
end
local function spawn(id, owner, x, y, air)
  local init={Owner=owner,Location=CPos.New(x,y),Facing=Angle.East}
  if air then
    local altitude=Actor.CruiseAltitude(id)
    if altitude<=0 then fail("invalid-cruise-altitude:"..id); return nil end
    init.CenterPosition=Map.CenterOfCell(CPos.New(x,y))+WVec.New(0,0,altitude)
  end
  local a=Actor.Create(id,true,init)
  if a and a.HasProperty("Stance") then a.Stance="HoldFire" end
  return a
end
local begin
local function empty(delay)
  local previous,checks,stamp=-1,0,-1
  local function check()
    local n=clear_all(); checks=checks+1
    if n==0 and previous==0 then
      log(case or {id="setup"},"cleanup","stamp="..stamp.." now="..DateTime.GameTime.." actors=0")
      begin()
    elseif checks>60 then fail("cleanup-timeout actors="..n)
    else previous=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check) end
  end
  Trigger.AfterDelay(delay,check)
end
local function owner_ok(name, faction)
  local pl=Player.GetPlayer(name)
  return pl and pl.InternalName==name and pl.Faction==faction and not pl.IsBot
end
local function setup_case(c)
  p=Player.GetPlayer(c.owner); q=Player.GetPlayer(c.enemy)
  if not p or not q or p.Faction~=c.faction or q.Faction~=c.enemy_faction or p.IsBot or q.IsBot then
    fail("seat-mismatch:"..c.owner..":"..tostring(p and p.Faction)..":"..c.enemy..":"..tostring(q and q.Faction)); return
  end
  case=c
  log(c,"seat","owner="..p.InternalName.." faction="..p.Faction.." enemy="..q.InternalName.." enemyFaction="..q.Faction)
  local source
  if c.source then
    source=spawn(c.source,p,5,c.row,false)
    if not source then fail("power-source-create:"..c.source); return end
  end
  towers={}; targets={}; powerActor=source
  for i=1,c.tower_count do
    local x=15+((i-1)%2); local y=c.row+math.floor((i-1)/2)
    local a=spawn(c.tower,p,x,y,false)
    if not a then fail("tower-create:"..c.tower); return end
    towers[#towers+1]=a
  end
  for i=1,c.target_count do
    local x=21; local y=c.row+((i-1)%5)-2
    local a=spawn(c.target,q,x,y,c.air)
    if not a then fail("target-create:"..c.target); return end
    targets[#targets+1]=a
  end
  Trigger.AfterDelay(1,function()
    if failed then return end
    local tn,th,tm=count_units(towers); local en,eh,em=count_units(targets)
    local expectedTower=c.tower_count*c.tower_hp; local expectedTarget=c.target_count*c.target_hp
    if tn~=c.tower_count or th~=expectedTower or tm~=expectedTower then fail("tower-initial-hp:"..tn..":"..th..":"..tm); return end
    if en~=c.target_count or eh~=expectedTarget or em~=expectedTarget then fail("target-initial-hp:"..en..":"..eh..":"..em); return end
    local targetZ=0
    if c.air then targetZ=targets[1].CenterPosition.Z; if targetZ<=0 then fail("air-target-not-airborne:"..targetZ); return end end
    if p.PowerState~=c.expected or p.PowerDrained<c.draw*c.tower_count then
      fail("power-gate:"..tostring(p.PowerState)..":"..p.PowerDrained..":"..p.PowerProvided); return
    end
    for _,a in ipairs(towers) do a.Stance="Defend"; if a.Stance~="Defend" then fail("tower-stance"); return end end
    for _,a in ipairs(targets) do if a.HasProperty("Stance") and a.Stance~="HoldFire" then fail("target-holdfire"); return end end
    targetInitial=eh; lastTargetHp=eh; firstDamage=-1; restored=false; preRestoreHp=eh
    log(c,"init","tower="..c.tower.." n="..tn.." hp="..th.." spend="..(c.tower_count*c.tower_cost)..
      " draw="..p.PowerDrained.." supplied="..p.PowerProvided.." power="..p.PowerState..
      " stance=Defend target="..c.target.." n="..en.." hp="..eh.." nominalSpend="..(c.target_count*c.target_cost)..
      " targetStance=HoldFire targetAltitude="..targetZ.." source="..tostring(c.source))
    started=DateTime.GameTime; active=true
  end)
end
begin=function()
  if failed or finished then return end
  ix=ix+1
  if ix>#cases then
    finished=true; print("[POWERPACK_DONE] success=true cases="..#cases)
    if objectiveOwner and objective then objectiveOwner.MarkFailedObjective(objective) end
    return
  end
  case=cases[ix]
  setup_case(case)
end
WorldLoaded=function()
  objectiveOwner=Player.GetPlayer("Multi0")
  p=objectiveOwner
  if not objectiveOwner then print("[POWERPACK_FAIL] case=setup reason=missing-Multi0"); return end
  objective=objectiveOwner.AddPrimaryObjective("Measure fixed-defense power response.")
  empty(10)
end
Tick=function()
  if not active or failed then return end
  local elapsed=DateTime.GameTime-started
  local n,hp=count_units(targets)
  if case.air and elapsed%50==0 then
    for _,a in ipairs(targets) do
      if live(a) and a.CenterPosition.Z<=0 then fail("air-target-landed:"..elapsed..":"..a.CenterPosition.Z); return end
    end
  end
  if hp<lastTargetHp and firstDamage<0 then
    firstDamage=elapsed; log(case,"first-damage","elapsed="..elapsed.." targetHp="..hp.." previous="..lastTargetHp)
  end
  lastTargetHp=hp
  if case.restore and not restored and elapsed>=120 then
    local a=spawn(case.restore_actor,p,5,case.row,false)
    if not a then fail("restore-source-create:"..tostring(case.restore_actor)); return end
    powerActor=a; restored=true
    Trigger.AfterDelay(1,function()
      if failed then return end
      log(case,"restore","power="..p.PowerState.." drained="..p.PowerDrained.." supplied="..p.PowerProvided.." targetHp="..select(2,count_units(targets)))
      if p.PowerState~="Normal" then fail("restore-not-normal:"..tostring(p.PowerState)); return end
    end)
  end
  if case.restore and not restored and elapsed==119 then preRestoreHp=hp end
  local cap=350
  if elapsed>=cap or (n==0 and (not case.restore or restored)) then
    active=false
    local tn,th=count_units(towers); local en,eh=count_units(targets)
    local targetZ=0
    if case.air and live(targets[1]) then targetZ=targets[1].CenterPosition.Z end
    log(case,"end","elapsed="..elapsed.." firstDamage="..firstDamage.." preRestoreTargetHp="..preRestoreHp..
      " targetAlive="..en.." targetHp="..eh.." towerAlive="..tn.." towerHp="..th.." restored="..tostring(restored).." targetAltitude="..targetZ)
    empty(10)
  end
end
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lua_value(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "{" + ",".join(lua_value(x) for x in value) + "}"
    if isinstance(value, dict):
        return "{" + ",".join(k + "=" + lua_value(v) for k, v in value.items()) + "}"
    return str(value)


def make_lua():
    specs = "local cases={" + ",".join(lua_value(c) for c in CASES) + "}\n"
    return specs + LUA_TEMPLATE.replace("local cases = CASES", "", 1)


def player_blocks():
    owners = {
        "Multi0": ("scrin", "Multi1", True),
        "Multi1": ("td_gdi", "Multi0", False),
        "Multi2": ("scrin", "Multi3", False),
        "Multi3": ("ts_gdi", "Multi2", False),
        "Multi4": ("ts_gdi", "Multi5", False),
        "Multi5": ("td_nod", "Multi4", False),
        "Multi6": ("ts_gdi", "Multi7", False),
        "Multi7": ("ts_gdi", "Multi6", False),
    }
    blocks = ["Players:", "\tPlayerReference@Neutral:", "\t\tName: Neutral", "\t\tOwnsWorld: True",
              "\t\tNonCombatant: True", "\t\tFaction: Random", "\tPlayerReference@Creeps:",
              "\t\tName: Creeps", "\t\tNonCombatant: True", "\t\tFaction: Random",
              "\t\tEnemies: Multi0, Multi1, Multi2, Multi3, Multi4, Multi5, Multi6, Multi7", "\tPlayerReference@Referee:",
              "\t\tName: Referee", "\t\tPlayable: False", "\t\tRequired: False",
              "\t\tAllowBots: False", "\t\tNonCombatant: True", "\t\tFaction: td_gdi",
              "\t\tLockFaction: True", "\t\tStartingUnitsClass: empty"]
    for name in ("Multi0", "Multi1", "Multi2", "Multi3", "Multi4", "Multi5", "Multi6", "Multi7"):
        faction, enemy, playable = owners[name]
        blocks.extend([f"\tPlayerReference@{name}:", f"\t\tName: {name}",
                       f"\t\tPlayable: {str(playable)}", f"\t\tRequired: {str(playable)}",
                       "\t\tAllowBots: False", f"\t\tFaction: {faction}", "\t\tLockFaction: True",
                       "\t\tLockSpawn: True", "\t\tStartingUnitsClass: empty", f"\t\tEnemies: {enemy}"])
    return "\n".join(blocks) + "\n"


def configure():
    arena.DEV = DEV
    arena.TEMPLATE = TEMPLATE_MAP
    arena.VARIANT = VARIANT
    require(TEMPLATE_MAP.is_dir(), "Known clear arena template missing")

    def make_map(folder, factions, records):
        require(factions == ["scrin", "td_gdi", "scrin", "ts_gdi", "ts_gdi", "td_nod", "ts_gdi", "ts_gdi"], f"Unexpected factions {factions}")
        folder.mkdir(parents=True)
        template = (TEMPLATE_MAP / "map.yaml").read_text(encoding="utf-8-sig")
        require("MapSize: 98,98" in template and "Tileset: RA_DESERT" in template, "Arena template changed")
        prefix = template[:template.index("Players:")]
        prefix = re.sub(r"(?m)^Title: .*?$", "Title: Fixed defense powered and critical-state probes", prefix, count=1)
        (folder / "map.yaml").write_text(prefix + player_blocks() + "\nActors:\n\nRules: rules.yaml\n", encoding="utf-8")
        (folder / "rules.yaml").write_text(RULES, encoding="utf-8")
        (folder / "map.png").write_bytes((TEMPLATE_MAP / "map.png").read_bytes())
        cells=98*98
        header=struct.pack("<BHHIII",2,98,98,17,0,17+cells*3)
        (folder / "map.bin").write_bytes(header+struct.pack("<HB",255,0)*cells+bytes(cells*2))
        validate_map(folder)

    h.arena=arena
    h.fixture=lambda r:[r["actor_id"],1,r["opponent"],1,5,1,"fixed","inf"]
    h.render=lambda records,rooms=1: CHECKED.read_text(encoding="utf-8-sig")
    h.validate=validate_run
    h.checked_fingerprint=lambda: arm.runtime_fingerprint(h)
    h._fingerprint=h._stat=None
    arena.make_map=make_map
    rules,dll=h.checked_fingerprint()
    require(rules==EXPECTED_RULES and dll==EXPECTED_DLL, f"Wrong private runtime fingerprint {rules}/{dll}")
    return rules,dll


def validate_map(folder):
    m=(folder/"map.yaml").read_text(encoding="utf-8-sig")
    rules=(folder/"rules.yaml").read_text(encoding="utf-8-sig")
    require(m.count("Playable: True")==1, "Expected only Multi0 playable")
    require("PlayerReference@Referee:\n\t\tName: Referee\n\t\tPlayable: False" in m, "Referee is playable")
    require("Actors:\n\nRules: rules.yaml" in m, "Map has actor blocks")
    for name,faction in (("Multi0","scrin"),("Multi1","td_gdi"),("Multi2","scrin"),("Multi3","ts_gdi"),("Multi4","ts_gdi"),("Multi5","td_nod"),("Multi6","ts_gdi"),("Multi7","ts_gdi")):
        require(m.count(f"PlayerReference@{name}:")==1 and f"Faction: {faction}" in m, f"Bad faction seat {name}")
        require(f"PlayerReference@{name}:\n\t\tName: {name}" in m and "\t\tLockFaction: True" in m, f"Faction not locked {name}")
    require("-SpawnStartingUnits:" in rules and "-MapStartingLocations:" in rules, "Unexpected initial units")
    data=(folder/"map.bin").read_bytes()
    _,w,hgt,_,_,_=struct.unpack("<BHHIII",data[:17])
    require((w,hgt)==(98,98) and len(data)==17+w*hgt*5, "Bad map size")
    cells=w*hgt
    require(not any(data[17+cells*3:]), "Hidden resource/height cells")
    for y in range(3,96):
        for x in range(4,60):
            off=17+3*(y*w+x)
            tile,overlay=struct.unpack("<HB",data[off:off+3])
            require(tile==255 and overlay==0, f"Blocked arena tile {x},{y}")


def prepare():
    require(not PLAN.exists() and not CHECKED.exists() and not PREFLIGHT.exists(), "Refusing to overwrite prepared artifacts")
    rules,dll=configure()
    CHECKED.write_text(make_lua(),encoding="utf-8")
    subprocess.run(["luac","-p",str(CHECKED)],check=True)
    records=[dict(actor_id=c["tower"],opponent=c["target"],role="fixed_power",count=c["tower_count"],
                  enemy_count=c["target_count"],gap=5,orientation=1,kind="fixed",enemy_kind="inf") for c in CASES]
    factions=["scrin","td_gdi","scrin","ts_gdi","ts_gdi","td_nod","ts_gdi","ts_gdi"]
    plan=dict(version=1,budget=12000,skipped=[],batches=[dict(index=0,factions=factions,terrain="clear",
             room_safe=False,mixed=False,records=records)])
    plan["sha256"]=h.digest(plan)
    PLAN.mkdir(); h.dump(PLAN/"plan.json",plan)
    packed,checksum=h.read_plan(PLAN)
    mapdir=PREFLIGHT/"variants"/VARIANT
    arena.make_map(mapdir,packed["batches"][0]["factions"],packed["batches"][0]["records"])
    (mapdir/"test.lua").write_text(CHECKED.read_text(encoding="utf-8-sig"),encoding="utf-8")
    h.dump(HERE/"fixed-power-preflight-93136-r4.json",dict(status="preflight-verified",seed=SEED,
        plan_sha256=checksum,checked_lua_sha256=sha(CHECKED),rules_hash=rules,dll_hash=dll,
        factions={"Multi0":"scrin","Multi1":"td_gdi","Multi2":"scrin","Multi3":"ts_gdi","Multi4":"ts_gdi","Multi5":"td_nod","Multi6":"ts_gdi","Multi7":"ts_gdi"},
        cases=CASES,actors_blocks=0,source="scrin reactor and TS GDI plant are functional power fixtures; tower actor and target costs are logged separately."))
    print(f"Fixed power preflight passed plan={checksum} lua={sha(CHECKED)} cases={len(CASES)}")


def validate_run(args):
    plan,checksum=h.read_plan(args.plan)
    out=Path(args.out).resolve()
    setup=json.loads((out/"setup.json").read_text(encoding="utf-8-sig"))
    receipt=json.loads((out/"receipt.json").read_text(encoding="utf-8-sig"))
    require(setup["seed"]==SEED and setup["plan_sha256"]==checksum,"Wrong seed/plan")
    require(setup["rules_hash"]==EXPECTED_RULES and setup["dll_hash"]==EXPECTED_DLL,"Wrong current rules or DLL")
    require(receipt["status"]=="ok" and receipt["exit_code"]==0,"Match failed")
    logs=Path(receipt["support"])/"Logs"
    require(not list(logs.glob("exception-*.log")),"Runtime exception log")
    failure_pattern=re.compile(r"Fatal Lua Error:|Exception of type `System\.|Uncaught CLR exception|Unhandled exception|\[POWERPACK_FAIL\]|\[BATCH_FAIL\]",re.IGNORECASE)
    raw_failures=[]
    for path in logs.rglob("*.log"):
        body=path.read_text(encoding="utf-8-sig",errors="replace")
        if failure_pattern.search(body): raw_failures.append(path.name)
    require(not raw_failures,"Failure marker in raw logs: "+",".join(raw_failures))
    lua_path=logs/"lua.log"
    require(sha(lua_path)==receipt["lua_sha256"],"Lua receipt hash mismatch")
    server=(logs/"server.log").read_text(encoding="utf-8-sig")
    require(set(re.findall(r"DEV SEED pinned - RandomSeed=(\d+)\b",server))=={str(SEED)},"Unpinned seed")
    lua=lua_path.read_text(encoding="utf-8-sig")
    require("[POWERPACK_FAIL]" not in lua,"Lua failure marker")
    lines=[x for x in lua.splitlines() if x.startswith("[POWERPACK]")]
    done=[x for x in lua.splitlines() if x.startswith("[POWERPACK_DONE]")]
    require(len(done)==1 and "success=true cases=10" in done[0],"Batch did not complete all cases")
    by_case={}
    for c in CASES:
        rec=[x for x in lines if f"case={c['id']} " in x]
        require(any("event=seat " in x and f"owner={c['owner']} faction={c['faction']}" in x and
                    f"enemy={c['enemy']} enemyFaction={c['enemy_faction']}" in x for x in rec),f"Seat mismatch {c['id']}")
        init=[x for x in rec if "event=init " in x]
        end=[x for x in rec if "event=end " in x]
        require(len(init)==1 and f"power={c['expected']}" in init[0] and "stance=Defend" in init[0],f"Bad initial gate/stance {c['id']}")
        require(len(end)==1,f"Missing end record {c['id']}")
        if c["restore"]:
            restore=[x for x in rec if "event=restore " in x]
            require(len(restore)==1 and "power=Normal" in restore[0],f"Power restoration failed {c['id']}")
        by_case[c["id"]]=rec
    evidence=dict(status="powered-defense-mechanics-verified",started_utc=setup["started_utc"],ended_utc=receipt["ended_utc"],
      active_seconds=receipt["active_seconds"],seed=SEED,plan_sha256=checksum,lua_sha256=receipt["lua_sha256"],
      rules_hash=setup["rules_hash"],dll_hash=setup["dll_hash"],case_markers=by_case,
      note="Lua-spawned fixed actors are mechanics fixtures. The TS GDI Orca fighter is a non-ejecting airborne target. Price values are source prices; power producers are functional power-state fixtures.")
    h.dump(out/"fixed-power-evidence.json",evidence)
    print(f"Fixed power batch verified in {out}")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["prepare","preflight","run","validate"])
    a=p.parse_args()
    configure()
    if a.command=="prepare": prepare(); return
    require(PLAN.is_dir() and CHECKED.is_file(),"Power pack is not prepared")
    if a.command=="preflight":
        validate_map(PREFLIGHT/"variants"/VARIANT)
        subprocess.run(["luac","-p",str(CHECKED)],check=True)
        print("Fixed power map/Lua preflight recheck passed"); return
    if a.command=="validate": validate_run(SimpleNamespace(plan=PLAN,out=OUTPUT)); return
    require(not OUTPUT.exists(),f"Refusing to overwrite {OUTPUT}")
    h.run(SimpleNamespace(plan=PLAN,batch=0,seed=SEED,out=OUTPUT,rooms=1))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyError,IndexError) as exc:
        sys.exit(str(exc))

