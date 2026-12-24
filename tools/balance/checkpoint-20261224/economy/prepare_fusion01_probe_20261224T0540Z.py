from pathlib import Path
import hashlib, json, re, shutil, subprocess, sys, time
from datetime import datetime, timezone

root = Path(r'C:/BALANCE_LAB')
source = Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0, str(source / 'tools' / 'ai'))
import run_ai_match_batch as duel
runtime = root / 'foreman' / 'runtime-field-build-03'
runtime_proof = root / 'foreman' / 'field-build-03' / 'runtime-proof.json'
fixture = root / 'harness' / 'army-02-candidate' / 'candidate-batch-01' / 'variants' / 'cameo_unit_arena'
coverage = root / 'combat-coverage' / 'fusion-01'
output = root / 'economy' / 'fusion01-nonbot-queue-probe-20261224T0540Z'
count = int(sys.argv[1]) if len(sys.argv) > 1 else 3
if count not in (3, 4): raise ValueError('reactor count must be 3 or 4')
if not runtime.exists() or not runtime_proof.is_file(): raise FileNotFoundError('verified field-build-03 runtime or receipt missing')
if not fixture.is_dir(): raise FileNotFoundError(fixture)
if output.exists(): raise FileExistsError(output)
output.mkdir(parents=True)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = json.loads((coverage / 'plan.json').read_text(encoding='utf-8'))
original_script = coverage / f'fusion-{count}.lua'
expected = plan['scripts'][original_script.name]
if sha(original_script) != expected: raise ValueError(f'{original_script.name} frozen source hash mismatch')
if sha(coverage / 'template.lua') != plan['template']: raise ValueError('frozen Fusion template hash mismatch')

tag = f'fusion01-{count}-scrin-vs-tsnod-20261224T0540Z'
variant = output / 'variants' / tag
variant.mkdir(parents=True)
for name in ('map.bin', 'map.png', 'map.yaml', 'rules.yaml'):
    shutil.copyfile(fixture / name, variant / name)

# This is a private copy of the proven flat arena map; name both seats as Multi0/Multi1
# and make them one non-bot player plus one non-playable test player.
map_path = variant / 'map.yaml'
map_text = map_path.read_text(encoding='utf-8')
def rewrite_ref(text, old, new, faction, playable, required, enemy):
    marker = f'\tPlayerReference@{old}:'
    start = text.index(marker)
    end = text.find('\n\tPlayerReference@', start + len(marker))
    if end < 0: end = text.find('\n\nActors:', start)
    if end < 0: raise ValueError(f'end of ref block missing: {old}')
    block = (f'\tPlayerReference@{new}:\n'
             f'\t\tName: {new}\n'
             f'\t\tPlayable: {str(playable)}\n'
             f'\t\tRequired: {str(required)}\n'
             f'\t\tAllowBots: False\n'
             f'\t\tFaction: {faction}\n'
             f'\t\tLockFaction: True\n'
             f'\t\tLockSpawn: True\n'
             f'\t\tStartingUnitsClass: empty\n'
             f'\t\tEnemies: {enemy}')
    return text[:start] + block + text[end:]
map_text = rewrite_ref(map_text, 'Opponent', 'Multi1', 'ts_nod', False, False, 'Multi0')
map_text = rewrite_ref(map_text, 'Player', 'Multi0', 'scrin', True, True, 'Multi1')
if 'PlayerReference@Referee:' in map_text: raise ValueError('unexpected referee slot in arena fixture')
if map_text.count('PlayerReference@Multi0:') != 1 or map_text.count('PlayerReference@Multi1:') != 1:
    raise ValueError('seat map refs not unique')
map_path.write_text(map_text, encoding='utf-8')

# Use native queue rules: exact multi-queue option locked for the whole fixture, fixed cash, no bots.
rules = variant / 'rules.yaml'
rule_text = rules.read_text(encoding='utf-8')
old = 'Player:\n\t-ConquestVictoryConditions:'
new = ('Player:\n'
       '\tLobbyPrerequisiteDropdown@QUEUETYPE:\n'
       '\t\tDefault: multipleproductionqueues\n'
       '\t\tLocked: True\n'
       '\t-ConquestVictoryConditions:')
if rule_text.count(old) != 1: raise ValueError('Player rules insertion anchor missing')
rule_text = rule_text.replace(old, new, 1)
if rule_text.count('DefaultCash: 50000') != 1: raise ValueError('starting cash anchor missing')
rule_text = rule_text.replace('DefaultCash: 50000', 'DefaultCash: 12345', 1)
if rule_text.count('Scripts: test.lua') != 1: raise ValueError('source test script anchor missing')
rule_text = rule_text.replace('Scripts: test.lua', f'Scripts: fusion-{count}.lua', 1)
rules.write_text(rule_text, encoding='utf-8')

# Guard nil seats and wrong slot/faction/bot assignment before creating objectives.
lua = original_script.read_text(encoding='utf-8')
start = lua.index('WorldLoaded = function()')
end = lua.index('\nTick = function()', start)
world = f'''WorldLoaded = function()
  p = Player.GetPlayer("Multi0")
  q = Player.GetPlayer("Multi1")
  if p == nil or q == nil then
    print("[FUSION01] end success=false reason=player-reference-resolution")
    ended = true
    return
  end
  if p.InternalName ~= "Multi0" or q.InternalName ~= "Multi1" or p.Faction ~= "scrin" or q.Faction ~= "ts_nod" or p.IsBot or q.IsBot then
    print("[FUSION01] end success=false reason=owner-identity-check p=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " q=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot))
    ended = true
    return
  end
  local ownedP, ownedQ = 0, 0
  for _, a in ipairs(p.GetActors()) do if a.Type ~= "player" then ownedP = ownedP + 1 end end
  for _, a in ipairs(q.GetActors()) do if a.Type ~= "player" then ownedQ = ownedQ + 1 end end
  if ownedP ~= 0 or ownedQ ~= 0 then
    print("[FUSION01] end success=false reason=initial-owned-actors p=" .. ownedP .. " q=" .. ownedQ)
    ended = true
    return
  end
  local clear, cells = 0, 0
  for y = 4, 30 do
    for x = 4, 58 do
      cells = cells + 1
      if Map.TerrainType(CPos.New(x, y)) == "Clear" then clear = clear + 1 end
    end
  end
  if clear ~= cells then
    print("[FUSION01] end success=false reason=fixture-terrain-clear-count-" .. clear .. "-of-" .. cells)
    ended = true
    return
  end
  pobj = p.AddPrimaryObjective("Check the Fusion Reactor research path")
  qobj = q.AddPrimaryObjective("Check the Nod power plant comparison")
  began = clock()
  enter("setup", 600)
  log("seats", "p=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " q=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot) .. " reactor-count={count} initial-owned=0 terrain-clear=1485/1485")
end'''
lua = lua[:start] + world + lua[end:]
script_path = variant / f'fusion-{count}.lua'
script_path.write_text(lua, encoding='utf-8')
subprocess.run(['luac', '-p', str(script_path)], check=True)

# Keep the full original arena files and script provenance in the receipt.
leaf = duel.prepare_match_support(output, output / 'variants', tag, 1, 0, 1, 'dev')
args = [
    'Game.Mod=cameo-dev', 'Sound.Device=none', 'Game.Platform=Null',
    f'Engine.EngineDir={runtime}', f'Engine.ModSearchPaths={runtime / "mods"}',
    f'Engine.SupportDir={leaf}', f'Launch.Map={tag}',
    f'Launch.Benchmark=ai-duel-batch-fusion01-{count}-'
]
started = datetime.now(timezone.utc).isoformat()
wall = time.monotonic()
code, console, status = duel.run_match(runtime / 'OpenRA.exe', runtime, args, 120, leaf / 'Logs' / 'debug.log', 60)
elapsed = round(time.monotonic() - wall, 2)
(output / 'console.log').write_text(console, encoding='utf-8')
logs = leaf / 'Logs'
exceptions = sorted(p.name for p in logs.glob('exception-*.log'))
debug = (logs / 'debug.log').read_text(encoding='utf-8', errors='replace') if (logs / 'debug.log').exists() else ''
lua_log = (logs / 'lua.log').read_text(encoding='utf-8', errors='replace') if (logs / 'lua.log').exists() else ''
markers = [line for line in lua_log.splitlines() if '[FUSION01]' in line]
proof = {
    'started_utc': started,
    'classification': 'controlled no-bot Fusion Reactor and Nod power queue test; fixed-cash/non-income arena; source buildings are Actor.Create fixtures; research/escort/production queue costs use native queues; destruction is scripted; no PlaceBuilding API, so replacement placement is fixture-only',
    'runtime': str(runtime), 'runtime_proof_sha256': sha(runtime_proof),
    'reactor_count': count, 'source_script_sha256': expected,
    'guarded_script_sha256': sha(script_path), 'map_sha256': sha(map_path),
    'map_bin_sha256': sha(variant / 'map.bin'), 'rules_sha256': sha(rules),
    'seat_refs': {'Multi0': 'scrin playable, bots disabled, StartingUnitsClass=empty', 'Multi1': 'ts_nod non-playable, bots disabled, StartingUnitsClass=empty', 'referee': 'absent'},
    'exit_code': code, 'status': status, 'elapsed_seconds': elapsed,
    'exceptions': exceptions, 'markers': markers, 'logs': str(logs)
}
(output / f'fusion-{count}-proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2), flush=True)
if code != 0 or status != 'ok' or exceptions or not any('end success=true' in m for m in markers):
    raise RuntimeError(f'Fusion probe did not pass: {output}')


