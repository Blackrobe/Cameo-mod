from pathlib import Path
from datetime import datetime, timezone
import ast, hashlib, json, re, shutil, subprocess, sys, time
root=Path(r'C:/BALANCE_LAB')
source=Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0,str(source/'tools'/'ai'))
import run_ai_match_batch as duel
runtime=root/'economy'/'runtime-ornistrike03-private-field02-20261224T0615Z'
runtime_proof=root/'economy'/'ornistrike03-runtime-proof-20261224T0615Z.json'
fixture=root/'harness'/'army-02-candidate'/'candidate-batch-01'/'variants'/'cameo_unit_arena'
coverage=root/'combat-coverage'/'ornistrike-02'
output=root/'economy'/'palace-airstrike-ornistrike02-probe-20261224T0615Z'
tag='palace-airstrike-ornistrike02-probe-20261224T0615Z'
if not runtime.is_dir() or not runtime_proof.is_file(): raise FileNotFoundError('private native runtime/proof missing')
if not fixture.is_dir(): raise FileNotFoundError(fixture)
if output.exists(): raise FileExistsError(output)
output.mkdir(parents=True)
source_runner=root/'economy'/'run_palace_airstrike_probe_20261224T052xZ.py'
source_text=source_runner.read_text(encoding='utf-8')
parsed=ast.parse(source_text)
lua_node=next(n.value for n in parsed.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='lua' for t in n.targets))
lua=ast.literal_eval(lua_node)

# Keep the previously reviewed strike flight/interception assertions, while using the larger clear arena bounds.
old='if x - r < 3 or x + r > 98 or y - r < 3 or y + r > 68 then return false end'
if lua.count(old)!=1: raise ValueError('old map bounds anchor missing')
lua=lua.replace(old,'if x - r < 3 or x + r > 95 or y - r < 3 or y + r > 95 then return false end')
lua=lua.replace('local p, q, objective, qObjective, palace, target, palaceCell, targetCell','local p, q, objective, qObjective, palace, target, palaceCell, targetCell\nlocal powerCells, fremenProductionCount, fremenProductionKeys, powerStartTick')
lua=lua.replace('local qx, qy = q.HomeLocation.X, q.HomeLocation.Y','local qx, qy = targetCell.X, targetCell.Y')

# Require actual fixture power, tech and the three AutoFire-produced Fremen from a full 1500-tick charge.
anchor='  cleanHealthBefore = target.Health\n'
extra='''  local windtraps = p.GetActorsByType("atreides_windtrap")
  local fremen = p.GetActorsByType("atreides_fremen")
  if p.PowerProvided < 300 or p.PowerDrained < 200 or p.PowerState ~= "Normal" then
    finish(false, "power-gate-supply-" .. p.PowerProvided .. "-drain-" .. p.PowerDrained .. "-state-" .. p.PowerState); return
  end
  if #windtraps ~= 3 then finish(false, "expected-three-windtraps-" .. #windtraps); return end
  if fremenProductionCount ~= 3 or #fremen ~= 3 then
    finish(false, "fremen-production-callbacks-" .. fremenProductionCount .. "-actors-" .. #fremen); return
  end
  if DateTime.GameTime - powerStartTick < 1500 then
    finish(false, "fremen-fired-before-full-1500-charge-" .. (DateTime.GameTime - powerStartTick)); return
  end
  local actorKeys = {}
  for i = 1, #fremen do
    local a = fremen[i]
    local pos = a.Location
    local key = tostring(a)
    actorKeys[i] = key
    log("fremen-verified index=" .. i .. " actor_key=" .. key .. " type=" .. a.Type .. " owner=" .. a.Owner.InternalName .. " cell=" .. pos.X .. "," .. pos.Y .. " in_world=" .. tostring(a.IsInWorld))
    if a.Owner ~= p or a.Type ~= "atreides_fremen" or not a.IsInWorld then
      finish(false, "invalid-produced-fremen-" .. i); return
    end
  end
  log("power-gate passed supply=" .. p.PowerProvided .. " drain=" .. p.PowerDrained .. " state=" .. p.PowerState .. " windtraps=" .. #windtraps .. " fremen_callbacks=" .. fremenProductionCount .. " fremen_actors=" .. #fremen .. " elapsed=" .. (DateTime.GameTime - powerStartTick) .. " techlevel.superweapons=" .. tostring(p.HasPrerequisites({"techlevel.superweapons"})))
'''
if lua.count(anchor)!=1: raise ValueError('clean strike insertion anchor missing')
lua=lua.replace(anchor,extra+anchor)
start=lua.index('WorldLoaded = function()')
end=lua.index('local function observe',start)
world=r'''WorldLoaded = function()
  p = Player.GetPlayer("Multi0"); q = Player.GetPlayer("Multi1")
  if p == nil or q == nil then print("[PALACE-PROBE] result success=false reason=player-reference-resolution"); return end
  if p.InternalName ~= "Multi0" or q.InternalName ~= "Multi1" or p.Faction ~= "atreides" or q.Faction ~= "harkonnen" or p.IsBot or q.IsBot then
    print("[PALACE-PROBE] result success=false reason=owner-identity-check sideA=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " sideB=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot))
    return
  end
  objective = p.AddPrimaryObjective("Atreides Palace airstrike fixture")
  qObjective = q.AddPrimaryObjective("Atreides Palace airstrike fixture opponent")
  local px, py = p.HomeLocation.X, p.HomeLocation.Y
  local qx, qy = q.HomeLocation.X, q.HomeLocation.Y
  log("players sideA=" .. p.InternalName .. " faction=" .. p.Faction .. " bot=" .. tostring(p.IsBot) .. " sideB=" .. q.InternalName .. " faction=" .. q.Faction .. " bot=" .. tostring(q.IsBot) .. " homes=" .. px .. "," .. py .. ";" .. qx .. "," .. qy)
  log("map-home-locations unavailable because MapStartingLocations is disabled; fixture separation is checked cell-by-cell")

  -- This arena has only neutral spawn markers. Assert both player seats are empty before any fixture actor exists.
  local ownedP, ownedQ = 0, 0
  for _, a in ipairs(p.GetActors()) do if a.Type ~= "player" then ownedP = ownedP + 1 end end
  for _, a in ipairs(q.GetActors()) do if a.Type ~= "player" then ownedQ = ownedQ + 1 end end
  if ownedP ~= 0 or ownedQ ~= 0 then finish(false, "initial-owned-actors-p-" .. ownedP .. "-q-" .. ownedQ); return end
  if not p.HasPrerequisites({"techlevel.superweapons"}) then finish(false, "superweapons-techlevel-not-unlocked"); return end

  -- Defer all actor creation until after WorldLoaded so support powers register before the next tick.
  Trigger.AfterDelay(1, function()
    local sites = {
      { name = "palace", cell = CPos.New(20,20), radius = 3 },
      { name = "windtrap1", cell = CPos.New(12,20), radius = 2 },
      { name = "windtrap2", cell = CPos.New(20,28), radius = 2 },
      { name = "windtrap3", cell = CPos.New(32,20), radius = 2 },
      { name = "target", cell = CPos.New(72,72), radius = 2 }
    }
    for i = 1, #sites do
      local c = sites[i].cell
      if not clearSquare(c.X, c.Y, sites[i].radius) then finish(false, "fixture-site-not-clear-" .. sites[i].name); return end
      for j = 1, i - 1 do
        local prior = sites[j]
        if math.abs(c.X - prior.cell.X) <= sites[i].radius + prior.radius and math.abs(c.Y - prior.cell.Y) <= sites[i].radius + prior.radius then
          finish(false, "fixture-footprints-overlap-" .. sites[i].name .. "-" .. prior.name); return
        end
      end
    end
    palaceCell = sites[1].cell; targetCell = sites[5].cell
    powerCells = { sites[2].cell, sites[3].cell, sites[4].cell }
    local exits = { CPos.New(19,22), CPos.New(19,23), CPos.New(20,23) }
    for i = 1, #exits do
      if not clearSquare(exits[i].X, exits[i].Y, 0) then finish(false, "palace-exit-cell-not-clear-" .. i); return end
      log("palace-exit index=" .. i .. " cell=" .. exits[i].X .. "," .. exits[i].Y .. " reserved=true")
    end
    for i = 1, 3 do actorAt("atreides_windtrap", p, powerCells[i]) end
    palace = actorAt("atreides_palace", p, palaceCell)
    target = actorAt("harkonnen_windtrap", q, targetCell)
    fremenProductionCount, fremenProductionKeys = 0, {}
    powerStartTick = DateTime.GameTime
    Trigger.OnProduction(palace, function(producer, produced)
      if produced.Type == "atreides_fremen" then
        fremenProductionCount = fremenProductionCount + 1
        local pos = produced.Location
        local key = tostring(produced)
        fremenProductionKeys[fremenProductionCount] = key
        log("fremen-produced index=" .. fremenProductionCount .. " actor_key=" .. key .. " producer=" .. producer.Type .. " owner=" .. produced.Owner.InternalName .. " cell=" .. pos.X .. "," .. pos.Y .. " tick=" .. DateTime.GameTime)
      end
    end)
    log("fixture-created palace_cell=20,20 windtrap_cells=12,20;20,28;32,20 target_cell=72,72 footprints_disjoint=true seats_empty=true techlevel.superweapons=true power_start_tick=" .. powerStartTick)

    local deadline = powerStartTick + 6000
    local lastCount, lastLog = -1, DateTime.GameTime
    local function awaitFremen()
      if finished then return end
      local count = #p.GetActorsByType("atreides_fremen")
      local elapsed = DateTime.GameTime - powerStartTick
      if count ~= lastCount or DateTime.GameTime - lastLog >= 250 then
        log("fremen-charge count=" .. count .. " callbacks=" .. fremenProductionCount .. " elapsed=" .. elapsed .. " powerProvided=" .. p.PowerProvided .. " powerDrained=" .. p.PowerDrained .. " powerState=" .. p.PowerState .. " techlevel.superweapons=" .. tostring(p.HasPrerequisites({"techlevel.superweapons"})))
        lastCount, lastLog = count, DateTime.GameTime
      end
      if fremenProductionCount == 3 and count == 3 and elapsed >= 1500 then startCleanStrike(); return end
      if DateTime.GameTime >= deadline then finish(false, "fremen-charge-or-production-timeout-callbacks-" .. fremenProductionCount .. "-actors-" .. count .. "-elapsed-" .. elapsed); return end
      Trigger.AfterDelay(1, awaitFremen)
    end
    Trigger.AfterDelay(2, awaitFremen)
  end)
end
'''
lua=lua[:start]+world+lua[end:]
if 'TargetAirstrike(Map.CenterOfCell(targetCell))' not in lua: raise ValueError('direct strike missing')

# Copy the known flat fixture and hard-lock the real superweapon tech option.
variant=output/'variants'/tag
variant.mkdir(parents=True)
for name in ('map.bin','map.png','map.yaml','rules.yaml'):
    shutil.copyfile(fixture/name,variant/name)
map_path=variant/'map.yaml'
map_text=map_path.read_text(encoding='utf-8')
def replace_ref(text, old, new, faction, playable, required, enemy):
    marker=f'\tPlayerReference@{old}:'; start=text.index(marker)
    end=text.find('\n\tPlayerReference@',start+len(marker))
    if end<0: end=text.find('\n\nActors:',start)
    if end<0: raise ValueError(f'missing end ref {old}')
    block=(f'\tPlayerReference@{new}:\n\t\tName: {new}\n\t\tPlayable: {str(playable)}\n\t\tRequired: {str(required)}\n\t\tAllowBots: False\n\t\tFaction: {faction}\n\t\tLockFaction: True\n\t\tLockSpawn: True\n\t\tStartingUnitsClass: empty\n\t\tEnemies: {enemy}')
    return text[:start]+block+text[end:]
map_text=replace_ref(map_text,'Opponent','Multi1','harkonnen',False,False,'Multi0')
map_text=replace_ref(map_text,'Player','Multi0','atreides',True,True,'Multi1')
if 'PlayerReference@Referee:' in map_text or map_text.count('PlayerReference@Multi0:')!=1 or map_text.count('PlayerReference@Multi1:')!=1:
    raise ValueError('bad player/referee mapping')
actors=map_text.split('\nActors:',1)[1].split('\nRules:',1)[0]
if re.search(r'\n\t\tOwner: (Multi0|Multi1)',actors): raise ValueError('arena has authored seat-owned actors')
map_path.write_text(map_text,encoding='utf-8')
rules=variant/'rules.yaml'
rule_text=rules.read_text(encoding='utf-8')
if rule_text.count('Scripts: test.lua')!=1: raise ValueError('source Lua script anchor missing')
rule_text=rule_text.replace('Scripts: test.lua','Scripts: palace_probe.lua',1)
if rule_text.count('MapOptions:')!=1: raise ValueError('MapOptions anchor missing')
rule_text=rule_text.replace('MapOptions:\n','MapOptions:\n\t\tTechLevel: superweapons\n\t\tTechLevelDropdownLocked: True\n',1)
if 'ShortGameCheckboxEnabled: False' not in rule_text: raise ValueError('short game must be disabled')
rules.write_text(rule_text,encoding='utf-8')
script_path=variant/'palace_probe.lua'
script_path.write_text(lua,encoding='utf-8')
subprocess.run(['luac','-p',str(script_path)],check=True)
source_variant=root/'economy'/'palace-airstrike-ornistrike02-probe-20261224T0605Z'/'variants'/'palace-airstrike-ornistrike02-probe-20261224T0605Z'
def fixture_sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
for filename in ('map.bin','map.png','map.yaml','rules.yaml','palace_probe.lua'):
    if fixture_sha(variant/filename)!=fixture_sha(source_variant/filename):
        raise ValueError(f'0605 fixture fingerprint drift: {filename}')

leaf=duel.prepare_match_support(output,output/'variants',tag,1,0,1,'dev')
args=['Game.Mod=cameo-dev','Sound.Device=none','Game.Platform=Null',f'Engine.EngineDir={runtime}',f'Engine.ModSearchPaths={runtime/"mods"}',f'Engine.SupportDir={leaf}',f'Launch.Map={tag}',f'Launch.Benchmark=ai-duel-batch-palace-ornistrike02-']
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
started=datetime.now(timezone.utc).isoformat(); wall=time.monotonic()
code,console,status=duel.run_match(runtime/'OpenRA.exe',runtime,args,180,leaf/'Logs'/'debug.log',60)
elapsed=round(time.monotonic()-wall,2)
(output/'console.log').write_text(console,encoding='utf-8')
logs=leaf/'Logs'; exceptions=sorted(p.name for p in logs.glob('exception-*.log'))
debug=(logs/'debug.log').read_text(encoding='utf-8',errors='replace') if (logs/'debug.log').exists() else ''
lua_log=(logs/'lua.log').read_text(encoding='utf-8',errors='replace') if (logs/'lua.log').exists() else ''
markers=[line for line in lua_log.splitlines() if '[PALACE-PROBE]' in line]
proof={'started_utc':started,'classification':'ornistrike-03 controlled Palace power/airstrike probe; no bots and both seats asserted empty; fixture-created Palace, 3 windtraps, Harkonnen target and anti-air; full 1500-tick Fremen support charge verified by Palace OnProduction callbacks and actor counts before strike; TargetAirstrike still bypasses Ornithopter support-power charging/UI order; first pass checks 3 aircraft, target damage, flypast and healthy exit; second checks actual Harkonnen autogun interception','runtime':str(runtime),'runtime_proof_sha256':sha(runtime_proof),'map_source_sha256':sha(fixture/'map.bin'),'map_sha256':sha(map_path),'rules_sha256':sha(rules),'lua_sha256':sha(script_path),'exit_code':code,'status':status,'elapsed_seconds':elapsed,'exceptions':exceptions,'markers':markers,'logs':str(logs)}
(output/'proof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,indent=2),flush=True)
if code!=0 or status!='ok' or exceptions or not any('result success=true' in m for m in markers): raise RuntimeError(f'Ornistrike-02 probe did not pass: {output}')

