from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, sys, time
source = Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0, str(source / 'tools' / 'ai'))
import run_ai_match_batch as duel
root = Path(r'C:/BALANCE_LAB')
runtime = root / 'economy/runtime-field-build-01-private-20261224T0310Z'
output = root / 'economy/armymen-no-bot-order-20261224T0408Z'
output.mkdir(parents=True, exist_ok=False)
tag = 'armymen-no-bot-order-20261224T0408Z'
duel.REPO_ROOT = source
duel.DEFAULT_MAP = source / 'mods/cameo/maps/_ra_a-nuclear-winter.oramap'
duel.TEMPLATE_MAP = source / 'mods/cameo/maps/ai_duel_gate_20260928'
duel.UNIT_GROUP_SEARCH = (source / 'mods/cameo/rules', source / 'mods/cameo/ContentPacks')
variant = output / 'variants' / tag
matchup = {'side_a': {'faction': 'armymen', 'bot': 'hard'}, 'side_b': {'faction': 'td_nod', 'bot': 'hard'}, 'variant': tag}
duel.write_variant_from_oramap(duel.DEFAULT_MAP, variant, matchup, 1)
map_path = variant / 'map.yaml'
map_text = map_path.read_text(encoding='utf-8')
def patch_player(text, ref, faction, playable):
    marker = f'\tPlayerReference@{ref}:'
    start = text.index(marker)
    next_ref = text.find('\n\tPlayerReference@', start + len(marker))
    block_end = next_ref if next_ref >= 0 else len(text)
    block = text[start:block_end]
    block, bot_count = re.subn(r'(?m)^\t\tBot:.*\n', '', block)
    if bot_count != 1:
        raise ValueError(f'{ref}: expected one Bot line, got {bot_count}')
    block, play_count = re.subn(r'(?m)^\t\tPlayable: .+$', f'\t\tPlayable: {str(playable)}', block)
    block, faction_count = re.subn(r'(?m)^\t\tFaction: .+$', f'\t\tFaction: {faction}', block)
    if play_count != 1 or faction_count != 1:
        raise ValueError(f'{ref}: expected one Playable and Faction line')
    return text[:start] + block + text[block_end:]
map_text = patch_player(map_text, 'Multi0', 'armymen', True)
map_text, lock_count = re.subn(r'(?m)^\t\tFaction: armymen$', '\t\tFaction: armymen\n\t\tLockFaction: True\n\t\tStartingUnitsClass: empty', map_text, count=1)
if lock_count != 1:
    raise ValueError('Could not lock the Army Men faction and light starting units')
map_text = patch_player(map_text, 'Multi1', 'td_nod', False)
map_text, empty_class_count = re.subn(r'(?m)^(\t\tFaction: td_nod)$', r'\1\n\t\tLockFaction: True\n\t\tStartingUnitsClass: empty', map_text, count=1)
if empty_class_count != 1:
    raise ValueError('Could not set the opponent empty starting-unit class')
ref_marker = '\tPlayerReference@Referee:'
ref_start = map_text.index(ref_marker)
ref_end = map_text.find('\n\tPlayerReference@', ref_start + len(ref_marker))
ref_end = len(map_text) if ref_end < 0 else ref_end
ref_block = map_text[ref_start:ref_end]
ref_block, count_playable = re.subn(r'(?m)^\t\tPlayable: .+$', '\t\tPlayable: False', ref_block)
ref_block, count_required = re.subn(r'(?m)^\t\tRequired: .+$', '\t\tRequired: False', ref_block)
if count_playable != 1 or count_required != 1:
    raise ValueError('Referee must be disabled as the local playable slot')
map_text = map_text[:ref_start] + ref_block + map_text[ref_end:]
if re.search(r'(?m)^\t\tBot:', map_text[map_text.index('\tPlayerReference@Multi0:'):]):
    # The only map player intentionally retained is the noncombatant Referee; no participant has a Bot.
    for ref in ('Multi0', 'Multi1'):
        s = map_text.index(f'\tPlayerReference@{ref}:')
        e = map_text.find('\n\tPlayerReference@', s + 1)
        e = len(map_text) if e < 0 else e
        if re.search(r'(?m)^\t\tBot:', map_text[s:e]):
            raise ValueError(f'{ref} still has a Bot')
map_path.write_text(map_text, encoding='utf-8')
rules = variant / duel.HARNESS_RULES_NAME
rule_text = rules.read_text(encoding='utf-8')
if not rule_text.startswith('World:'):
    raise ValueError('Unexpected generated rules')
rule_text = rule_text.replace('World:', 'World:\n\tLuaScript:\n\t\tScripts: army_no_bot_probe.lua', 1)
if rule_text.count('Factions: td_gdi') != 1:
    raise ValueError('Expected a single duel_empty faction scope')
rule_text = rule_text.replace('Factions: td_gdi', 'Factions: td_gdi, armymen, td_nod', 1)
if rule_text.count('ShortGameCheckboxEnabled: True') != 1:
    raise ValueError('Expected short-game option in fixture rules')
rule_text = rule_text.replace('ShortGameCheckboxEnabled: True', 'ShortGameCheckboxEnabled: False', 1)
rules.write_text(rule_text, encoding='utf-8')
script = '''local p, q, objective, qObjective, dozer, hq, barracks, started, finished, startCash, beforeBazookas, queueCash, queueStarted, outputSeen
local sites, siteIndex, moveTarget, deployAt, moveIssued
WorldLoaded = function()
  p = Player.GetPlayer("Multi0")
  q = Player.GetPlayer("Multi1")
  objective = p.AddPrimaryObjective("Army Men controlled production probe")
  qObjective = q.AddPrimaryObjective("Army Men controlled production probe opponent")
  startCash = p.Cash
  print("[ARMY-PROBE] players sideA=" .. p.InternalName .. " faction=" .. p.Faction .. " bot=" .. tostring(p.IsBot) .. " cash=" .. startCash .. " sideBbot=" .. tostring(q.IsBot))
  started = DateTime.GameTime
end
local function finish(success, reason)
  if finished then return end
  finished = true
  print("[ARMY-PROBE] result success=" .. tostring(success) .. " reason=" .. reason .. " tick=" .. DateTime.GameTime .. " cash=" .. tostring(p.Cash))
  q.MarkFailedObjective(qObjective)
  p.MarkFailedObjective(objective)
end
local function siteClear(center)
  if center.X < 2 or center.X > 98 or center.Y < 2 or center.Y > 69 then return false end
  -- army_hq uses a 4x3 footprint at offset -1,-1 from army_dozer.
  for dy = -1, 1 do
    for dx = -1, 2 do
      local cell = CPos.New(center.X + dx, center.Y + dy)
      if Map.TerrainType(cell) ~= "Clear" then return false end
      if #Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.FromCells(1)) > 0 then return false end
    end
  end
  return true
end
local function startSite(index)
  siteIndex = index
  if index > #sites then
    finish(false, "no-hq-after-tested-clear-rectangles")
    return
  end
  moveTarget = sites[index]
  deployAt = nil
  moveIssued = DateTime.GameTime
  dozer.Move(moveTarget)
  print("[ARMY-PROBE] move-issued site=" .. index .. " cell=" .. moveTarget.X .. "," .. moveTarget.Y .. " tick=" .. moveIssued)
end
local function startBazookaQueue()
  Trigger.AfterDelay(1, function()
    if finished then return end
    local before = #p.GetActorsByType("army_bazooka")
    local cashBefore = p.Cash
    local queueTick = DateTime.GameTime
    local accepted = barracks.Build({"army_bazooka"}, function(units)
      local after = #p.GetActorsByType("army_bazooka")
      local producedType = #units > 0 and units[1].Type or "none"
      outputSeen = #units > 0 and producedType == "army_bazooka" and after == before + 1
      print("[ARMY-PROBE] bazooka-produced=" .. tostring(outputSeen) .. " type=" .. producedType .. " count_before=" .. before .. " count_after=" .. after .. " elapsed_ticks=" .. (DateTime.GameTime - queueTick) .. " cash=" .. tostring(p.Cash))
      finish(outputSeen and cashBefore - p.Cash == 440, "bazooka-queue-complete")
    end)
    print("[ARMY-PROBE] bazooka-queue accepted=" .. tostring(accepted) .. " barracks_fixture=true prerequisite=" .. tostring(p.HasPrerequisites({"army_barracks"})) .. " cash_before=" .. cashBefore .. " cash_after=" .. tostring(p.Cash) .. " delta=" .. tostring(cashBefore - p.Cash))
    if not accepted then finish(false, "bazooka-queue-rejected") end
  end)
end
Tick = function()
  if finished then return end
  local t = DateTime.GameTime - started
  if not dozer and t >= 10 then
    local dozers = p.GetActorsByType("army_dozer")
    if #dozers ~= 1 then
      print("[ARMY-PROBE] starting-dozer-count=" .. #dozers .. " faction=" .. p.Faction .. " starting_class=empty")
      finish(false, "starting-dozer-count-" .. #dozers)
      return
    end
    dozer = dozers[1]
    sites = {}
    for y = dozer.Location.Y - 12, dozer.Location.Y + 12 do
      for x = dozer.Location.X + 4, dozer.Location.X + 24 do
        local cell = CPos.New(x, y)
        if siteClear(cell) then
          local spaced = true
          for _, prior in ipairs(sites) do
            local dx, dy = prior.X - cell.X, prior.Y - cell.Y
            if dx * dx + dy * dy < 100 then spaced = false; break end
          end
          if spaced then table.insert(sites, cell) end
        end
      end
    end
    table.sort(sites, function(a, b)
      local ax, ay = a.X - p.HomeLocation.X, a.Y - p.HomeLocation.Y
      local bx, by = b.X - p.HomeLocation.X, b.Y - p.HomeLocation.Y
      return ax * ax + ay * ay < bx * bx + by * by
    end)
    while #sites > 5 do table.remove(sites) end
    local cells = {}
    for _, c in ipairs(sites) do table.insert(cells, c.X .. "," .. c.Y) end
    print("[ARMY-PROBE] dozer=" .. dozer.Type .. " location=" .. dozer.Location.X .. "," .. dozer.Location.Y .. " full_clear_4x3_sites=" .. #sites .. " sites=" .. table.concat(cells, ";"))
    if #sites == 0 then finish(false, "no-full-clear-hq-rectangle"); return end
    startSite(1)
  end
  local hqs = p.GetActorsByType("army_hq")
  if #hqs > 0 and not hq then
    hq = hqs[1]
    print("[ARMY-PROBE] hq-transformed tick=" .. DateTime.GameTime .. " faction=" .. p.Faction .. " has_hq=" .. tostring(p.HasPrerequisites({"army_hq"})) .. " cash=" .. tostring(p.Cash))
    if not p.IsBot then
      local home = hq.Location
      local found
      for y = home.Y - 12, home.Y + 12 do
        for x = home.X + 8, home.X + 30 do
          local cell = CPos.New(x, y)
          if cell.X >= 2 and cell.X <= 99 and cell.Y >= 2 and cell.Y <= 69 and Map.TerrainType(cell) == "Clear" and #Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.FromCells(3)) == 0 then found = cell; break end
        end
        if found then break end
      end
      if not found then finish(false, "no-barracks-fixture-cell"); return end
      barracks = Actor.Create("army_barracks", true, { Owner = p, Location = found })
      print("[ARMY-PROBE] barracks-fixture-created type=" .. barracks.Type .. " cell=" .. found.X .. "," .. found.Y .. " tick=" .. DateTime.GameTime)
      startBazookaQueue()
    end
  end
  if dozer and moveTarget and not deployAt and dozer.IsIdle and dozer.Location.X == moveTarget.X and dozer.Location.Y == moveTarget.Y then
    deployAt = DateTime.GameTime
    dozer.Deploy()
    print("[ARMY-PROBE] native-deploy-issued site=" .. siteIndex .. " tick=" .. deployAt .. " cell=" .. moveTarget.X .. "," .. moveTarget.Y)
  end
  if deployAt and not hq and t >= deployAt - started + 50 and dozer.IsIdle then
    print("[ARMY-PROBE] native-deploy-returned-idle site=" .. siteIndex .. " tick=" .. DateTime.GameTime .. " cell=" .. dozer.Location.X .. "," .. dozer.Location.Y .. " no_hq=true")
    startSite(siteIndex + 1)
  end
  if t >= 18000 and not finished then finish(false, "probe-timeout") end
end
'''

(variant / 'army_no_bot_probe.lua').write_text(script, encoding='utf-8')
leaf = duel.prepare_match_support(output, output / 'variants', tag, 1, 0, 1, 'dev')
args = ['Game.Mod=cameo-dev', 'Sound.Device=none', 'Game.Platform=Null', f'Engine.EngineDir={runtime}', f'Engine.ModSearchPaths={runtime / "mods"}', f'Engine.SupportDir={leaf}', f'Launch.Map={tag}', f'Launch.Benchmark={duel.BENCHMARK_PREFIX}']
def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
started = datetime.now(timezone.utc).isoformat()
wall = time.monotonic()
code, console, status = duel.run_match(runtime / 'OpenRA.exe', runtime, args, 240, leaf / 'Logs' / 'debug.log', 90)
elapsed = round(time.monotonic() - wall, 2)
(output / 'console.log').write_text(console, encoding='utf-8')
logs = leaf / 'Logs'
exceptions = sorted(p.name for p in logs.glob('exception-*.log'))
debug = (logs / 'debug.log').read_text(encoding='utf-8', errors='replace') if (logs / 'debug.log').exists() else ''
markers = [line for line in debug.splitlines() if '[ARMY-PROBE]' in line]
proof = {'started_utc': started, 'fixture': tag, 'classification': 'scripted human-rules probe; no Bot entries; exact-one preplaced dozer with empty class; ShortGameCheckboxEnabled=False map-loss-control fixture; actual starting dozer moves to fully Clear 4x3 candidate sites; direct fixture barracks creation; native production queue for bazooka', 'runtime': str(runtime), 'map_sha256': sha(map_path), 'rules_sha256': sha(rules), 'lua_sha256': sha(variant / 'army_no_bot_probe.lua'), 'exit_code': code, 'status': status, 'elapsed_seconds': elapsed, 'exceptions': exceptions, 'markers': markers, 'logs': str(logs)}
(output / 'proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2), flush=True)
if code != 0 or status != 'ok' or exceptions:
    raise RuntimeError(f'Army Men probe invalid: {output}')
