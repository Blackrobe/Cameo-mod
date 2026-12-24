from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,re,sys,time
source=Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0,str(source/'tools'/'ai'))
import run_ai_match_batch as duel
root=Path(r'C:/BALANCE_LAB')
runtime=root/'economy/runtime-palace-candidate-field02-20261224T0454Z'
runtime_proof=root/'economy/palace-candidate-runtime-proof-20261224T0454Z.json'
output=root/'economy/palace-airstrike-probe-20261224T052xZ'
tag='palace-airstrike-probe-20261224T052xZ'
source_map=source/'mods/cameo/maps/_ra_a-nuclear-winter.oramap'
duel.REPO_ROOT=source
duel.DEFAULT_MAP=source_map
duel.TEMPLATE_MAP=source/'mods/cameo/maps/ai_duel_gate_20260928'
duel.UNIT_GROUP_SEARCH=(source/'mods/cameo/rules',source/'mods/cameo/ContentPacks')
if not runtime_proof.is_file(): raise FileNotFoundError(runtime_proof)
if output.exists(): raise FileExistsError(output)
output.mkdir(parents=True)
variant=output/'variants'/tag
matchup={'side_a':{'faction':'atreides','bot':'hard'},'side_b':{'faction':'harkonnen','bot':'hard'},'variant':tag}
duel.write_variant_from_oramap(source_map,variant,matchup,1)
map_path=variant/'map.yaml'; map_text=map_path.read_text(encoding='utf-8')
def patch_player(text,ref,faction,playable):
    marker=f'\tPlayerReference@{ref}:'; start=text.index(marker); end=text.find('\n\tPlayerReference@',start+len(marker)); end=len(text) if end<0 else end
    block=text[start:end]
    block,n=re.subn(r'(?m)^\t\tBot:.*\n','',block)
    block,p=re.subn(r'(?m)^\t\tPlayable: .+$',f'\t\tPlayable: {str(playable)}',block)
    block,f=re.subn(r'(?m)^\t\tFaction: .+$',f'\t\tFaction: {faction}\n\t\tLockFaction: True\n\t\tStartingUnitsClass: empty',block)
    if n!=1 or p!=1 or f!=1: raise ValueError(f'{ref} mismatch Bot={n} Playable={p} Faction={f}')
    return text[:start]+block+text[end:]
map_text=patch_player(map_text,'Multi0','atreides',True)
map_text=patch_player(map_text,'Multi1','harkonnen',False)
ref_marker='\tPlayerReference@Referee:'
ref_start=map_text.index(ref_marker)
ref_end=map_text.find('\n\tPlayerReference@',ref_start+len(ref_marker))
ref_end=len(map_text) if ref_end<0 else ref_end
ref_block=map_text[ref_start:ref_end]
ref_block,n_playable=re.subn(r'(?m)^\t\tPlayable: .+$','\t\tPlayable: False',ref_block)
ref_block,n_required=re.subn(r'(?m)^\t\tRequired: .+$','\t\tRequired: False',ref_block)
if n_playable!=1 or n_required!=1: raise ValueError('Referee must be disabled as local playable slot')
map_text=map_text[:ref_start]+ref_block+map_text[ref_end:]
if not re.search(r'(?m)^\t\tPlayable: True$',map_text[map_text.index('\tPlayerReference@Multi0:'):]): raise ValueError('Multi0 must be first playable participant')
map_path.write_text(map_text,encoding='utf-8')
rules=variant/duel.HARNESS_RULES_NAME; rule_text=rules.read_text(encoding='utf-8')
rule_text=rule_text.replace('World:','World:\n\tLuaScript:\n\t\tScripts: palace_probe.lua',1)
rule_text,n=re.subn(r'Factions: td_gdi','Factions: td_gdi, atreides, harkonnen',rule_text,count=1)
if n!=1: raise ValueError('duel_empty starting-unit faction list not found')
rule_text,n=re.subn(r'(?m)^\t\tShortGameCheckboxEnabled: True$','\t\tShortGameCheckboxEnabled: False',rule_text,count=1)
if n!=1: raise ValueError('short game option not found')
rules.write_text(rule_text,encoding='utf-8')
lua=r'''local p, q, objective, qObjective, palace, target, palaceCell, targetCell
local cleanPlanes, interceptPlanes, startTick, phase, finished
local cleanPassed, cleanRemoved, cleanPassCount, cleanExitCount, cleanHealthBefore
local interceptPassed, interceptRemoved, interceptHit, interceptDown, interceptPassCount, interceptExitCount
local maxPlaneHealth = 50000
local function log(s) print("[PALACE-PROBE] " .. s) end
local function finish(success, reason)
  if finished then return end
  finished = true
  log("result success=" .. tostring(success) .. " reason=" .. reason .. " tick=" .. DateTime.GameTime)
  if qObjective then q.MarkFailedObjective(qObjective) end
  if objective then p.MarkFailedObjective(objective) end
end
local function clearSquare(x, y, r)
  if x - r < 3 or x + r > 98 or y - r < 3 or y + r > 68 then return false end
  for dy = -r, r do
    for dx = -r, r do
      local c = CPos.New(x + dx, y + dy)
      if Map.TerrainType(c) ~= "Clear" then return false end
      if #Map.ActorsInCircle(Map.CenterOfCell(c), WDist.FromCells(1)) > 0 then return false end
    end
  end
  return true
end
local function findCell(x0, y0, footprintRadius, maxRing)
  x0 = math.floor(x0 + 0.5); y0 = math.floor(y0 + 0.5)
  for ring = 0, maxRing do
    for dy = -ring, ring do
      for dx = -ring, ring do
        if ring == 0 or math.abs(dx) == ring or math.abs(dy) == ring then
          local x, y = x0 + dx, y0 + dy
          if clearSquare(x, y, footprintRadius) then return CPos.New(x, y) end
        end
      end
    end
  end
  return nil
end
local function actorAt(kind, owner, cell)
  return Actor.Create(kind, true, { Owner = owner, Location = cell })
end
local function distanceSq(pos, targetPos)
  local dx, dy = pos.X - targetPos.X, pos.Y - targetPos.Y
  return dx * dx + dy * dy
end
local function resetTrace(planes)
  local passed, removed = {}, {}
  for i = 1, #planes do passed[i] = false; removed[i] = false end
  return passed, removed
end
local function startCleanStrike()
  if not palace.IsInWorld or not target.IsInWorld then finish(false, "fixture-actors-not-in-world"); return end
  if not p.HasPrerequisites({"techlevel.superweapons"}) then finish(false, "superweapons-techlevel-prerequisite-missing"); return end
  local windtraps = p.GetActorsByType("atreides_windtrap")
  local fremen = p.GetActorsByType("atreides_fremen")
  if #windtraps ~= 3 then finish(false, "expected-three-windtraps-" .. #windtraps); return end
  if p.PowerProvided < 300 or p.PowerDrained < 200 or p.PowerState ~= "Normal" then
    finish(false, "power-gate-supply-" .. p.PowerProvided .. "-drain-" .. p.PowerDrained .. "-state-" .. p.PowerState); return
  end
  if #fremen < 3 then finish(false, "fremen-charge-not-fired-" .. #fremen); return end
  log("power-gate passed supply=" .. p.PowerProvided .. " drain=" .. p.PowerDrained .. " state=" .. p.PowerState .. " windtraps=" .. #windtraps .. " fremen=" .. #fremen .. " techlevel.superweapons=" .. tostring(p.HasPrerequisites({"techlevel.superweapons"})))
  cleanHealthBefore = target.Health
  cleanPlanes = palace.TargetAirstrike(Map.CenterOfCell(targetCell))
  cleanPassed, cleanRemoved = resetTrace(cleanPlanes)
  cleanPassCount, cleanExitCount = 0, 0
  startTick = DateTime.GameTime
  phase = "clean"
  log("clean-issued techlevel.superweapons=true palace=" .. palace.Type .. " target=" .. target.Type .. " target_cell=" .. targetCell.X .. "," .. targetCell.Y .. " target_hp=" .. cleanHealthBefore .. " returned=" .. #cleanPlanes)
  for i = 1, #cleanPlanes do log("clean-plane index=" .. i .. " type=" .. cleanPlanes[i].Type .. " owner=" .. cleanPlanes[i].Owner.InternalName) end
  if #cleanPlanes ~= 3 then finish(false, "expected-three-clean-aircraft"); return end
end
local function startInterceptionStrike()
  local qx, qy = q.HomeLocation.X, q.HomeLocation.Y
  local powerCells, created = {}, 0
  for ring = 0, 18 do
    for dy = -ring, ring do
      for dx = -ring, ring do
        if ring == 0 or math.abs(dx) == ring or math.abs(dy) == ring then
          local x, y = qx + dx, qy + dy
          if clearSquare(x, y, 2) then
            local spaced = true
            for _, prior in ipairs(powerCells) do
              if math.abs(x - prior.X) < 5 and math.abs(y - prior.Y) < 5 then spaced = false; break end
            end
            if spaced then table.insert(powerCells, CPos.New(x, y)) end
            if #powerCells >= 7 then break end
          end
        end
      end
      if #powerCells >= 7 then break end
    end
    if #powerCells >= 7 then break end
  end
  if #powerCells < 7 then finish(false, "insufficient-clear-harkonnen-power-sites-" .. #powerCells); return end
  for _, c in ipairs(powerCells) do actorAt("harkonnen_windtrap", q, c); created = created + 1 end
  local tx, ty = targetCell.X, targetCell.Y
  local turretCells, seen = {}, {}
  local offsets = {
    {-6,-4},{-3,-4},{0,-4},{3,-4},{6,-4},
    {-6,0},{-3,0},{3,0},{6,0},
    {-6,4},{-3,4},{0,4},{3,4},{6,4}
  }
  for _, off in ipairs(offsets) do
    local x, y = tx + off[1], ty + off[2]
    local key = x .. "," .. y
    if not seen[key] and clearSquare(x, y, 0) then seen[key] = true; table.insert(turretCells, CPos.New(x,y)) end
  end
  if #turretCells < 12 then finish(false, "insufficient-clear-antiair-sites-" .. #turretCells); return end
  for i = 1, #turretCells do actorAt("harkonnen_autogunturret", q, turretCells[i]) end
  log("interceptor-fixture windtraps=" .. created .. " autogunturrets=" .. #turretCells .. " weapon_valid_targets=Ground,Water,Air")
  Trigger.AfterDelay(50, function()
    local health = target.IsInWorld and target.Health or 0
    interceptPlanes = palace.TargetAirstrike(Map.CenterOfCell(targetCell))
    interceptPassed, interceptRemoved = resetTrace(interceptPlanes)
    interceptHit, interceptDown, interceptPassCount, interceptExitCount = {}, {}, 0, 0
    startTick = DateTime.GameTime
    phase = "intercept"
    log("intercept-issued target_hp=" .. health .. " returned=" .. #interceptPlanes)
    if #interceptPlanes ~= 3 then finish(false, "expected-three-intercept-aircraft"); return end
  end)
end
WorldLoaded = function()
  p = Player.GetPlayer("Multi0"); q = Player.GetPlayer("Multi1")
  if p == nil or q == nil then log("result success=false reason=player-reference-resolution") return end
  if p.InternalName ~= "Multi0" or q.InternalName ~= "Multi1" or p.Faction ~= "atreides" or q.Faction ~= "harkonnen" or p.IsBot or q.IsBot then
    log("result success=false reason=owner-identity-check sideA=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " sideB=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot))
    return
  end
  objective = p.AddPrimaryObjective("Atreides Palace airstrike fixture")
  qObjective = q.AddPrimaryObjective("Atreides Palace airstrike fixture opponent")
  log("players sideA=" .. p.InternalName .. " faction=" .. p.Faction .. " bot=" .. tostring(p.IsBot) .. " sideB=" .. q.InternalName .. " faction=" .. q.Faction .. " bot=" .. tostring(q.IsBot) .. " homes=" .. p.HomeLocation.X .. "," .. p.HomeLocation.Y .. ";" .. q.HomeLocation.X .. "," .. q.HomeLocation.Y)
  -- Defer all actor creation until after WorldLoaded: Actor.Create queues World.Add
  -- at frame end, after which support powers must register before the next trait tick.
  Trigger.AfterDelay(1, function()
    local px, py = p.HomeLocation.X, p.HomeLocation.Y
    local qx, qy = q.HomeLocation.X, q.HomeLocation.Y
    palaceCell = findCell(px, py, 3, 24)
    targetCell = findCell(qx, qy, 3, 24)
    if not palaceCell or not targetCell then finish(false, "no-clear-palace-or-target-site"); return end

    local function disjoint(c, radius, placed)
      for _, item in ipairs(placed) do
        if math.abs(c.X - item.cell.X) <= radius + item.radius and math.abs(c.Y - item.cell.Y) <= radius + item.radius then
          return false
        end
      end
      return true
    end
    local placed = { { cell = palaceCell, radius = 3 } }
    local candidates = { { px + 7, py + 1 }, { px + 14, py + 7 }, { px + 14, py - 7 } }
    local kinds = { "atreides_windtrap", "atreides_windtrap", "atreides_windtrap" }
    powerCells = {}
    for i = 1, 3 do
      local c = findCell(candidates[i][1], candidates[i][2], 2, 18)
      if not c or not disjoint(c, 2, placed) then
        c = nil
        for ring = 0, 28 do
          for dy = -ring, ring do
            for dx = -ring, ring do
              if ring == 0 or math.abs(dx) == ring or math.abs(dy) == ring then
                local x, y = px + dx, py + dy
                local candidate = CPos.New(x, y)
                if clearSquare(x, y, 2) and disjoint(candidate, 2, placed) then c = candidate; break end
              end
            end
            if c then break end
          end
          if c then break end
        end
      end
      if not c then finish(false, "no-disjoint-windtrap-site-" .. i); return end
      powerCells[i] = c
      placed[#placed + 1] = { cell = c, radius = 2 }
    end

    for i = 1, 3 do actorAt(kinds[i], p, powerCells[i]) end
    palace = actorAt("atreides_palace", p, palaceCell)
    target = actorAt("harkonnen_windtrap", q, targetCell)
    log("fixture-created palace_cell=" .. palaceCell.X .. "," .. palaceCell.Y .. " windtrap1=" .. powerCells[1].X .. "," .. powerCells[1].Y .. " windtrap2=" .. powerCells[2].X .. "," .. powerCells[2].Y .. " windtrap3=" .. powerCells[3].X .. "," .. powerCells[3].Y .. " target_cell=" .. targetCell.X .. "," .. targetCell.Y .. " disjoint=true")

    local deadline = DateTime.GameTime + 3200
    local lastCount, lastLog = -1, DateTime.GameTime
    local function awaitFremen()
      if finished then return end
      local count = #p.GetActorsByType("atreides_fremen")
      if count ~= lastCount or DateTime.GameTime - lastLog >= 250 then
        log("fremen-charge count=" .. count .. " powerProvided=" .. p.PowerProvided .. " powerDrained=" .. p.PowerDrained .. " powerState=" .. p.PowerState .. " tick=" .. DateTime.GameTime)
        lastCount, lastLog = count, DateTime.GameTime
      end
      if count >= 3 then startCleanStrike(); return end
      if DateTime.GameTime >= deadline then finish(false, "fremen-autofire-charge-timeout-count-" .. count); return end
      Trigger.AfterDelay(1, awaitFremen)
    end
    Trigger.AfterDelay(2, awaitFremen)
  end)
end
local function observe(planes, passed, removed, intercepting)
  local allRemoved = true
  local passCount, exitCount, hitCount, downCount = 0, 0, 0, 0
  for i = 1, #planes do
    local plane = planes[i]
    if plane.IsInWorld then
      allRemoved = false
      local hp = plane.Health
      if intercepting and hp < maxPlaneHealth and not interceptHit[i] then
        interceptHit[i] = true
        if not passed[i] then interceptHit.beforeTarget = (interceptHit.beforeTarget or 0) + 1 end
        log("interceptor-damage index=" .. i .. " hp=" .. hp .. " near_target=" .. tostring(passed[i]))
      end
      if distanceSq(plane.CenterPosition, Map.CenterOfCell(targetCell)) <= 4096 * 4096 and not passed[i] then
        passed[i] = true
        log((intercepting and "intercept" or "clean") .. "-plane-passed-target index=" .. i .. " hp=" .. hp)
      end
    elseif not removed[i] and DateTime.GameTime > startTick + 2 then
      removed[i] = true
      if intercepting and plane.Health <= 0 then
        downCount = downCount + 1
        if not passed[i] then interceptDown.beforeTarget = (interceptDown.beforeTarget or 0) + 1 end
        log("interceptor-shotdown index=" .. i .. " hp=" .. plane.Health .. " near_target=" .. tostring(passed[i]))
      elseif plane.Health > 0 then
        exitCount = exitCount + 1
        log((intercepting and "intercept" or "clean") .. "-plane-exited index=" .. i .. " hp=" .. plane.Health .. " near_target=" .. tostring(passed[i]))
      end
    end
    if passed[i] then passCount = passCount + 1 end
    if intercepting and interceptHit[i] then hitCount = hitCount + 1 end
  end
  return allRemoved, passCount, exitCount, hitCount, downCount
end
Tick = function()
  if finished or not phase then return end
  if phase == "clean" then
    local complete, passed, exits = observe(cleanPlanes, cleanPassed, cleanRemoved, false)
    cleanPassCount, cleanExitCount = passed, exits
    if complete then
      local after = target.IsInWorld and target.Health or 0
      log("clean-summary passed=" .. passed .. " healthy_exits=" .. exits .. " target_hp_before=" .. cleanHealthBefore .. " target_hp_after=" .. after .. " damaged=" .. tostring(after < cleanHealthBefore))
      if passed < 3 or exits < 3 or after >= cleanHealthBefore then finish(false, "clean-strike-did-not-pass-damage-exit"); return end
      phase = "setup-interception"
      startInterceptionStrike()
    elseif DateTime.GameTime - startTick > 6000 then finish(false, "clean-flight-timeout") end
  elseif phase == "intercept" then
    local complete, passed, exits, hits, downs = observe(interceptPlanes, interceptPassed, interceptRemoved, true)
    interceptPassCount, interceptExitCount = passed, exits
    if complete then
      local hitsBeforeTarget = interceptHit.beforeTarget or 0
      local downsBeforeTarget = interceptDown.beforeTarget or 0
      log("intercept-summary passed=" .. passed .. " healthy_exits=" .. exits .. " hit_planes=" .. hits .. " shot_down=" .. downs .. " hits_before_target=" .. hitsBeforeTarget .. " shot_down_before_target=" .. downsBeforeTarget)
      finish(hitsBeforeTarget > 0 and downsBeforeTarget > 0, "interception-complete")
    elseif DateTime.GameTime - startTick > 6000 then finish(false, "interceptor-flight-timeout") end
  end
end
'''
(variant/'palace_probe.lua').write_text(lua,encoding='utf-8')
leaf=duel.prepare_match_support(output,output/'variants',tag,1,0,1,'dev')
args=['Game.Mod=cameo-dev','Sound.Device=none','Game.Platform=Null',f'Engine.EngineDir={runtime}',f'Engine.ModSearchPaths={runtime / "mods"}',f'Engine.SupportDir={leaf}',f'Launch.Map={tag}',f'Launch.Benchmark={duel.BENCHMARK_PREFIX}palace-']
def sha(path): return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
started=datetime.now(timezone.utc).isoformat(); wall=time.monotonic()
code,console,status=duel.run_match(runtime/'OpenRA.exe',runtime,args,120,leaf/'Logs'/'debug.log',60)
elapsed=round(time.monotonic()-wall,2); (output/'console.log').write_text(console,encoding='utf-8')
logs=leaf/'Logs'; exceptions=sorted(p.name for p in logs.glob('exception-*.log'))
debug=(logs/'debug.log').read_text(encoding='utf-8',errors='replace') if (logs/'debug.log').exists() else ''
markers=[line for line in debug.splitlines() if '[PALACE-PROBE]' in line]
proof={'started_utc':started,'classification':'controlled Atreides Palace probe; no bots; fixture-created Palace, three disjoint Atreides windtraps, Harkonnen target and anti-air; wait for Palace AutoFire to produce the charged Fremen trio and assert >=300 supply with Normal power before invoking TargetAirstrike; TargetAirstrike still bypasses the Ornithopter support-power charge/UI order; first pass checks target damage, flypast and healthy exit; second pass checks Harkonnen autogun interception','runtime':str(runtime),'runtime_proof_sha256':sha(runtime_proof),'map_sha256':sha(map_path),'rules_sha256':sha(rules),'lua_sha256':sha(variant/'palace_probe.lua'),'exit_code':code,'status':status,'elapsed_seconds':elapsed,'exceptions':exceptions,'markers':markers,'logs':str(logs)}
(output/'proof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,indent=2),flush=True)
if code!=0 or status!='ok' or exceptions or not any('result success=true' in m for m in markers): raise RuntimeError(f'Palace probe did not pass: {output}')
