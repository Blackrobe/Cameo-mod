from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, sys, time
source = Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0, str(source / 'tools' / 'ai'))
import run_ai_match_batch as duel
root = Path(r'C:/BALANCE_LAB')
runtime = root / 'economy/runtime-harkonnen-candidate-20261224T0210Z'
output = root / 'economy/armymen-no-bot-order-20261224T0246Z'
output.mkdir(parents=True, exist_ok=False)
tag = 'armymen-no-bot-order-20261224T0246Z'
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
map_text, lock_count = re.subn(r'(?m)^\t\tFaction: armymen$', '\t\tFaction: armymen\n\t\tLockFaction: True\n\t\tStartingUnitsClass: light', map_text, count=1)
if lock_count != 1:
    raise ValueError('Could not lock the Army Men faction and light starting units')
map_text = patch_player(map_text, 'Multi1', 'td_nod', False)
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
rules.write_text(rule_text, encoding='utf-8')
script = '''local p, q, objective, qObjective, dozer, hq, barracks, started, finished, startCash, beforeBazookas, queueCash, queueStarted, outputSeen, moveTarget, moveIssued, deployIssued
WorldLoaded = function()
  p = Player.GetPlayer("Multi0")
  q = Player.GetPlayer("Multi1")
  objective = p.AddPrimaryObjective("Army Men controlled production probe")
  qObjective = q.AddPrimaryObjective("Army Men controlled production probe opponent")
  startCash = p.Cash
  print("[ARMY-PROBE] players sideA=" .. p.InternalName .. " bot=" .. tostring(p.IsBot) .. " cash=" .. startCash .. " sideBbot=" .. tostring(q.IsBot))
  started = DateTime.GameTime
end
local function finish(success, reason)
  if finished then return end
  finished = true
  print("[ARMY-PROBE] result success=" .. tostring(success) .. " reason=" .. reason .. " tick=" .. DateTime.GameTime .. " cash=" .. tostring(p.Cash))
  q.MarkFailedObjective(qObjective)
  p.MarkFailedObjective(objective)
end
Tick = function()
  if finished then return end
  local t = DateTime.GameTime - started
  if not dozer and t >= 10 then
    local dozers = p.GetActorsByType("army_dozer")
    if #dozers == 0 then
      print("[ARMY-PROBE] no starting army_dozer faction=" .. p.Faction)
      finish(false, "no-starting-dozer")
      return
    end
    dozer = dozers[1]
    print("[ARMY-PROBE] dozer type=" .. dozer.Type .. " inWorld=" .. tostring(dozer.IsInWorld) .. " location=" .. dozer.Location.X .. "," .. dozer.Location.Y .. " tick=" .. DateTime.GameTime)
    local target
    for y = p.HomeLocation.Y - 12, p.HomeLocation.Y + 12 do
      for x = p.HomeLocation.X + 10, p.HomeLocation.X + 28 do
        local cell = CPos.New(x, y)
        if Map.TerrainType(cell) == "Clear" and #Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.FromCells(4)) == 0 then
          target = cell
          break
        end
      end
      if target then break end
    end
    if not target then finish(false, "no-clear-dozer-route-target"); return end
    moveTarget = target
    moveIssued = DateTime.GameTime
    dozer.Move(target)
    print("[ARMY-PROBE] dozer-move-issued target=" .. target.X .. "," .. target.Y .. " tick=" .. moveIssued)
  end
  if dozer and moveTarget and not deployIssued and dozer.IsIdle and dozer.Location.X == moveTarget.X and dozer.Location.Y == moveTarget.Y then
    deployIssued = DateTime.GameTime
    dozer.Deploy()
    print("[ARMY-PROBE] native-deploy-issued tick=" .. deployIssued .. " location=" .. dozer.Location.X .. "," .. dozer.Location.Y)
  end
  local hqs = p.GetActorsByType("army_hq")
  if dozer and #hqs > 0 and not hq then
    hq = hqs[1]
    print("[ARMY-PROBE] hq-transformed tick=" .. DateTime.GameTime .. " has_hq=" .. tostring(p.HasPrerequisites({"army_hq"})) .. " cash=" .. tostring(p.Cash))
    local home = p.HomeLocation
    local found
    for radius = 7, 25 do
      for dy = -5, 5 do
        for dx = 4, radius do
          local cell = CPos.New(home.X + dx, home.Y + dy)
          if Map.TerrainType(cell) == "Clear" and #Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.FromCells(2)) == 0 then
            found = cell
            break
          end
        end
        if found then break end
      end
      if found then break end
    end
    if not found then
      finish(false, "no-clear-barracks-fixture-cell")
      return
    end
    barracks = Actor.Create("army_barracks", true, { Owner = p, Location = found })
    beforeBazookas = #p.GetActorsByType("army_bazooka")
    queueCash = p.Cash
    queueStarted = DateTime.GameTime
    local accepted = barracks.Build({"army_bazooka"}, function(units)
      local after = #p.GetActorsByType("army_bazooka")
      local producedType = #units > 0 and units[1].Type or "none"
      outputSeen = #units > 0 and producedType == "army_bazooka" and after == beforeBazookas + 1
      print("[ARMY-PROBE] bazooka-produced=" .. tostring(outputSeen) .. " type=" .. producedType .. " count_before=" .. beforeBazookas .. " count_after=" .. after .. " elapsed_ticks=" .. (DateTime.GameTime - queueStarted) .. " cash=" .. tostring(p.Cash))
      finish(outputSeen and queueCash - p.Cash == 440, "bazooka-queue-complete")
    end)
    print("[ARMY-PROBE] barracks-fixture-created=" .. tostring(barracks.Type) .. " prerequisite=" .. tostring(p.HasPrerequisites({"army_barracks"})) .. " queue_accepted=" .. tostring(accepted) .. " cash_before=" .. queueCash .. " cash_after=" .. tostring(p.Cash) .. " delta=" .. tostring(queueCash - p.Cash))
    if not accepted then finish(false, "bazooka-queue-rejected") end
  end
  if t >= 12000 and not finished then finish(false, "timeout") end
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
proof = {'started_utc': started, 'fixture': tag, 'classification': 'scripted human-rules probe; no Bot entries for either combat player; direct fixture barracks creation; native production queue for bazooka', 'runtime': str(runtime), 'map_sha256': sha(map_path), 'rules_sha256': sha(rules), 'lua_sha256': sha(variant / 'army_no_bot_probe.lua'), 'exit_code': code, 'status': status, 'elapsed_seconds': elapsed, 'exceptions': exceptions, 'markers': markers, 'logs': str(logs)}
(output / 'proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2), flush=True)
if code != 0 or status != 'ok' or exceptions:
    raise RuntimeError(f'Army Men probe invalid: {output}')
