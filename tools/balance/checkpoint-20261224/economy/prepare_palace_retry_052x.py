from pathlib import Path
src = Path(r'C:/BALANCE_LAB\economy\run_palace_airstrike_probe_20261224T0512Z.py')
out = Path(r'C:/BALANCE_LAB\economy\run_palace_airstrike_probe_20261224T052xZ.py')
s = src.read_text(encoding='utf-8')
for old, new in [
    ('palace-airstrike-probe-20261224T0512Z', 'palace-airstrike-probe-20261224T052xZ'),
    ("controlled two-pass Atreides Palace power probe; no bots; fixture-created windtraps, Palace, Harkonnen target and anti-air; TargetAirstrike bypasses support-power charging/UI order; first pass validates target damage, flypast and healthy exit; second pass validates actual Harkonnen autogun anti-air interception", "controlled Atreides Palace probe; no bots; fixture-created Palace, three disjoint Atreides windtraps, Harkonnen target and anti-air; wait for Palace AutoFire to produce the charged Fremen trio and assert >=300 supply with Normal power before invoking TargetAirstrike; TargetAirstrike still bypasses the Ornithopter support-power charge/UI order; first pass checks target damage, flypast and healthy exit; second pass checks Harkonnen autogun interception"),
]:
    if old not in s: raise SystemExit(f'missing expected text: {old[:80]}')
    s = s.replace(old, new)
start = s.index('WorldLoaded = function()')
end = s.index('local function observe', start)
world = r'''WorldLoaded = function()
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
'''
s = s[:start] + world + s[end:]
# Require real supply, normal power, exactly three disjoint Windtraps, and the Fremen AutoFire result before strike.
needle = '  cleanHealthBefore = target.Health\n'
extra = '''  local windtraps = p.GetActorsByType("atreides_windtrap")
  local fremen = p.GetActorsByType("atreides_fremen")
  if #windtraps ~= 3 then finish(false, "expected-three-windtraps-" .. #windtraps); return end
  if p.PowerProvided < 300 or p.PowerDrained < 200 or p.PowerState ~= "Normal" then
    finish(false, "power-gate-supply-" .. p.PowerProvided .. "-drain-" .. p.PowerDrained .. "-state-" .. p.PowerState); return
  end
  if #fremen < 3 then finish(false, "fremen-charge-not-fired-" .. #fremen); return end
  log("power-gate passed supply=" .. p.PowerProvided .. " drain=" .. p.PowerDrained .. " state=" .. p.PowerState .. " windtraps=" .. #windtraps .. " fremen=" .. #fremen .. " techlevel.superweapons=" .. tostring(p.HasPrerequisites({"techlevel.superweapons"})))
  cleanHealthBefore = target.Health
'''
if s.count(needle) != 1: raise SystemExit('expected one cleanHealthBefore anchor')
s = s.replace(needle, extra)
if out.exists(): raise SystemExit(f'output exists: {out}')
out.write_text(s, encoding='utf-8')
print(out)
print(f'bytes={out.stat().st_size}')
