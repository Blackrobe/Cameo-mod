from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys, time
source = Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0, str(source / 'tools' / 'ai'))
import run_ai_match_batch as duel
root = Path(r'C:/BALANCE_LAB')
runtime = root / 'economy/runtime-op2-private-20261224T0318Z'
replay = root / 'economy/full-paired-indices16-18-20261224T0156Z/economy_18_plymouth_vs_eden/games/dev/match-0001-repeat-00-attempt-01/Replays/cameo-dev/{DEV_VERSION}/cameo-dev-2026-12-24T020234Z.orarep'
output = root / 'economy/replay-18-op2-candidate-20261224T0349Z'
output.mkdir(parents=True, exist_ok=False)
leaf = output / 'games/dev/match-0001-replay-00-attempt-01'
(leaf / 'Logs').mkdir(parents=True)
if not replay.is_file():
    raise FileNotFoundError(replay)
def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
args = ['Game.Mod=cameo-dev', 'Sound.Device=none', 'Game.Platform=Null',
        f'Engine.EngineDir={runtime}', f'Engine.ModSearchPaths={runtime / "mods"}',
        f'Engine.SupportDir={leaf}', f'Launch.Replay={replay}',
        'Launch.AllowIncompatibleReplay=True', f'Launch.Benchmark={duel.BENCHMARK_PREFIX}']
started = datetime.now(timezone.utc).isoformat()
wall = time.monotonic()
code, console, status = duel.run_match(runtime / 'OpenRA.exe', runtime, args, 600, leaf / 'Logs/debug.log', 150)
elapsed = round(time.monotonic() - wall, 2)
(output / 'console.log').write_text(console, encoding='utf-8')
logs = leaf / 'Logs'
exceptions = sorted(path.name for path in logs.glob('exception-*.log'))
debug = (logs / 'debug.log').read_text(encoding='utf-8', errors='replace') if (logs / 'debug.log').exists() else ''
proof = {'classification': 'exact original #18 replay under isolated OP2 candidate rules; gameplay orders and replay seed supplied by immutable original replay; no new random seed', 'started_utc': started, 'original_replay': str(replay), 'original_replay_sha256': sha(replay), 'runtime': str(runtime), 'runtime_common_sha256': sha(runtime / 'OpenRA.Mods.Common.dll'), 'runtime_misc_sha256': sha(runtime / 'mods/cameo/rules/misc.yaml'), 'expected_misc_sha256': 'aab4883e3276d4943233771f46473b67a29355218c388be70ceb7891cbc5c2ed', 'exit_code': code, 'status': status, 'elapsed_seconds': elapsed, 'exceptions': exceptions, 'last_debug_lines': debug.splitlines()[-40:], 'logs': str(logs)}
(output / 'proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2), flush=True)
if code != 0 or status != 'ok' or exceptions:
    raise RuntimeError(f'Replay did not complete cleanly: {output}')