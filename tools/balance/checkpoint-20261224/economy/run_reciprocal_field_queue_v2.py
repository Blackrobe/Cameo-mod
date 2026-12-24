"""Run serial reciprocal natural matches against an explicitly verified field runtime.

Usage:
  python run_reciprocal_field_queue.py --source ... --runtime ... --runtime-proof ...
    --expected-yaml ... --output ... --pair "atreides,ixian,Border Duel.oramap,2026122445"

Each --pair runs faction vs opponent then the reversed seats on the same map and
seed. Omit the fourth field to allow the engine to generate a random seed; the
server log and replay still record and cross-check that seed.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import subprocess
import threading
import time

def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def dll_fingerprint(runtime: Path) -> str:
    h = hashlib.sha256()
    files = sorted(p for p in runtime.glob("OpenRA*.dll") if p.is_file())
    for p in files:
        h.update(p.name.encode("utf-8") + b"\0" + p.read_bytes())
    return h.hexdigest()

def parse_pair(value: str) -> tuple[str, str, str, int | None, str]:
    parts = value.split(",")
    if len(parts) not in (3, 4, 5):
        raise argparse.ArgumentTypeError("pair must be faction,opponent,map-file[,seed[,direction]]")
    faction, opponent, map_file = (p.strip() for p in parts[:3])
    seed = None
    direction = "both"
    if len(parts) >= 4 and parts[3].strip():
        try:
            seed = int(parts[3], 10)
        except ValueError as e:
            raise argparse.ArgumentTypeError("seed must be a signed 32-bit integer") from e
        if not 0 <= seed <= 2**31 - 1:
            raise argparse.ArgumentTypeError("seed must be in 0..2147483647")
    if len(parts) == 5:
        direction = parts[4].strip().lower()
        if direction not in ("both", "forward", "reverse"):
            raise argparse.ArgumentTypeError("direction must be both, forward, or reverse")
    if not faction or not opponent or not map_file or Path(map_file).name != map_file:
        raise argparse.ArgumentTypeError("factions and map filename must be non-empty; map cannot contain a path")
    return faction, opponent, map_file, seed, direction

def verify_yaml(runtime: Path, expected_path: Path) -> tuple[str, int]:
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    if not isinstance(expected, dict) or len(expected) != 779:
        raise ValueError(f"expected-yaml must contain the approved 779 paths, got {len(expected) if isinstance(expected, dict) else 'non-object'}")
    changed = []
    for rel, wanted in expected.items():
        actual_path = runtime / Path(rel)
        if not actual_path.is_file():
            changed.append((rel, "missing"))
            continue
        actual = sha(actual_path)
        if actual != wanted:
            changed.append((rel, actual))
    if changed:
        raise ValueError(f"runtime YAML mismatch: {changed[:5]}")
    return sha(expected_path), len(expected)

STARTUP_TIMEOUT_SECONDS = 360
POST_START_SILENCE_SECONDS = 240

def run_match_split_timeout(executable: Path, engine: Path, args: list[str], timeout: int,
                            stall_log: Path | None = None, stall_timeout: int = 120):
    """Keep the normal low-priority launch, with separate boot and in-game silence limits.

    Boot is observed until the DEV economy-health file emits its first pulse.
    A quiet, active game uses POST_START_SILENCE_SECONDS across health,
    benchmark tick-time, and debug logs. The caller's total wall bound is unchanged.
    """
    priority = getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0) if os.name == 'nt' else 0
    process = subprocess.Popen(
        [str(executable), *args], cwd=engine, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
        creationflags=priority)
    output_parts = []
    def drain():
        for line in process.stdout:
            output_parts.append(line)
    pump = threading.Thread(target=drain, daemon=True)
    pump.start()

    spawn_wall = time.time()
    spawn_mono = time.monotonic()
    deadline = spawn_mono + timeout
    health_log = stall_log.parent / 'cameo-ai-economy-health.jsonl' if stall_log else None
    game_started = False
    game_started_mono = None
    last_activity_write = spawn_wall
    terminal = None
    while process.poll() is None:
        time.sleep(5)
        now_mono = time.monotonic()
        now_wall = time.time()
        if health_log is not None:
            try:
                if health_log.stat().st_size > 0:
                    with health_log.open('r', encoding='utf-8', errors='replace') as f:
                        first = f.readline()
                    row = json.loads(first)
                    if row.get('kind') == 'pulse' and row.get('tick') == 0:
                        game_started = True
                        if game_started_mono is None:
                            game_started_mono = now_mono
            except (OSError, json.JSONDecodeError):
                pass
        activity_paths = []
        if stall_log is not None:
            activity_paths.append(stall_log)
            activity_paths.extend(stall_log.parent.glob('*tick_time.csv'))
        if health_log is not None:
            activity_paths.append(health_log)
        for path in activity_paths:
            try:
                mtime = path.stat().st_mtime
                if mtime > last_activity_write:
                    last_activity_write = mtime
            except OSError:
                pass
        if not game_started and now_mono - spawn_mono > STARTUP_TIMEOUT_SECONDS:
            terminal = 'startup_timeout'
            break
        if game_started and now_wall - last_activity_write > POST_START_SILENCE_SECONDS:
            terminal = 'stalled'
            break
        if now_mono > deadline:
            terminal = 'timeout'
            break

    if terminal is not None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    pump.join(timeout=10)
    if terminal is not None:
        status = terminal
    elif process.returncode == 0:
        status = 'ok'
    else:
        status = f'exit={process.returncode}'
    return process.returncode, ''.join(output_parts), status

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--runtime-proof", type=Path, required=True)
    p.add_argument("--expected-yaml", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--pair", type=parse_pair, action="append", required=True,
                   help='pair: "faction,opponent,map-file[,seed[,both|forward|reverse]]"')
    p.add_argument("--first-index", type=int, default=45)
    args = p.parse_args()

    source = args.source.resolve()
    runtime = args.runtime.resolve()
    runtime_proof = args.runtime_proof.resolve()
    expected_yaml = args.expected_yaml.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to reuse evidence folder: {output}")
    if not source.is_dir() or not runtime.is_dir():
        raise FileNotFoundError("source and runtime must both exist")

    proof_bytes_sha = sha(runtime_proof)
    runtime_record = json.loads(runtime_proof.read_text(encoding="utf-8"))
    aggregate_dll = dll_fingerprint(runtime)
    if aggregate_dll != runtime_record.get("dll"):
        raise ValueError("runtime aggregate DLL hash does not match its staged runtime proof")
    expected_hash, yaml_count = verify_yaml(runtime, expected_yaml)
    if runtime_record.get("files") != yaml_count:
        raise ValueError("runtime proof and expected YAML count differ")
    common_hash = sha(runtime / "OpenRA.Mods.Common.dll")
    dev_hash = sha(runtime / "OpenRA.Mods.Cameo.Dev.dll")
    maps = []
    for faction, opponent, map_file, seed, direction in args.pair:
        source_map = source / "mods" / "cameo" / "maps" / map_file
        runtime_map = runtime / "mods" / "cameo" / "maps" / map_file
        if not source_map.is_file() or not runtime_map.is_file():
            raise FileNotFoundError(f"map missing from source or runtime: {map_file}")
        source_map_sha = sha(source_map)
        runtime_map_sha = sha(runtime_map)
        if source_map_sha != runtime_map_sha:
            raise ValueError(f"source/runtime map mismatch: {map_file}")
        maps.append({"faction": faction, "opponent": opponent, "map": map_file,
                     "seed": seed, "direction": direction, "map_sha256": source_map_sha})

    output.mkdir(parents=True)
    sys.path.insert(0, str(source / "tools" / "ai"))
    import run_economy_starts as economy
    economy.duel.run_match = run_match_split_timeout
    economy.duel.REPO_ROOT = source
    economy.duel.TEMPLATE_MAP = source / "mods" / "cameo" / "maps" / "ai_duel_gate_20260928"
    economy.duel.UNIT_GROUP_SEARCH = (source / "mods" / "cameo" / "rules",
                                     source / "mods" / "cameo" / "ContentPacks")

    plan = []
    index = args.first_index
    for faction, opponent, map_file, seed, direction in args.pair:
        for reverse in (False, True):
            side_a, side_b = (opponent, faction) if reverse else (faction, opponent)
            plan.append({"index": index, "faction": faction, "opponent": opponent,
                         "reverse": reverse, "map": map_file, "seed": seed,
                         "side_a": side_a, "side_b": side_b})
            index += 1

    manifest = {
        "classification": "natural full hard-bot games; bot insurance and other assistance require separate reporting",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "source": str(source), "runtime": str(runtime),
        "runtime_proof": str(runtime_proof), "runtime_proof_sha256": proof_bytes_sha,
        "runtime_aggregate_dll_sha256": aggregate_dll,
        "common_dll_sha256": common_hash, "dev_dll_sha256": dev_hash,
        "runtime_proof_candidate_yaml": runtime_record.get("candidate_yaml"),
        "expected_yaml_sha256": expected_hash, "verified_yaml_files": yaml_count,
        "map_pairs": maps, "planned": plan, "completed": [], "failures": [],
        "driver_script": str(Path(__file__).resolve()),
        "driver_script_sha256": sha(Path(__file__).resolve()),
        "seed_control": "CAMEO_DEV_SEED server trait; each pin is checked against server.log and repeated RandomSeed fields in the .orarep replay",
        "startup_timeout_seconds": STARTUP_TIMEOUT_SECONDS,
        "post_start_silence_seconds": POST_START_SILENCE_SECONDS,
        "post_start_liveness_logs": ["cameo-ai-economy-health.jsonl", "*tick_time.csv", "debug.log"],
        "total_timeout_seconds": 1800
    }
    manifest_path = output / "launch-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    old_seed = os.environ.get("CAMEO_DEV_SEED")
    cursor = 0
    try:
        for faction, opponent, map_file, seed, direction in args.pair:
            economy.duel.DEFAULT_MAP = source / "mods" / "cameo" / "maps" / map_file
            directions = (False, True) if direction == "both" else (False,) if direction == "forward" else (True,)
            for reverse in directions:
                run_item = plan[cursor]
                cursor += 1
                if seed is None:
                    os.environ.pop("CAMEO_DEV_SEED", None)
                else:
                    os.environ["CAMEO_DEV_SEED"] = str(seed)
                try:
                    proof = economy.run(source, runtime, output, faction, opponent,
                                        reverse, None, run_item["index"], full=True)
                    log_dir = Path(proof["logs"])
                    server_log = log_dir / "server.log"
                    pin_values = {int(v) for v in re.findall(
                        r"DEV SEED pinned - RandomSeed=(-?\d+)", server_log.read_text(
                            encoding="utf-8-sig", errors="replace"))} if server_log.is_file() else set()
                    replay_files = sorted(log_dir.parent.rglob("*.orarep"))
                    replay_seeds = []
                    for replay in replay_files:
                        raw = replay.read_bytes()
                        values = {int(v) for v in re.findall(rb"\bRandomSeed:\s*(-?\d+)\s", raw)}
                        if len(values) != 1:
                            raise ValueError(f"replay does not contain one consistent seed: {replay}")
                        replay_seeds.append({"path": str(replay), "sha256": sha(replay),
                                             "seed": next(iter(values))})
                    if len(replay_files) != 1:
                        raise ValueError(f"expected one replay, found {len(replay_files)}")
                    replay_seed = replay_seeds[0]["seed"]
                    if seed is None:
                        seed_verified = len(pin_values) == 0
                    else:
                        seed_verified = pin_values == {seed} and replay_seed == seed
                    if not seed_verified:
                        raise ValueError(f"seed mismatch: requested={seed}, server={sorted(pin_values)}, replay={replay_seed}")
                    completed = {"run": proof, "reverse": reverse, "map": map_file,
                                 "seed_requested": seed, "seed_server": next(iter(pin_values)) if pin_values else None,
                                 "seed_replay": replay_seeds[0], "seed_verified": seed_verified}
                    manifest["completed"].append(completed)
                except Exception as error:
                    manifest["failures"].append({"index": run_item["index"], "faction": faction,
                                                 "opponent": opponent, "reverse": reverse,
                                                 "map": map_file, "seed": seed,
                                                 "error": f"{type(error).__name__}: {error}"})
                    manifest["updated_utc"] = datetime.now(timezone.utc).isoformat()
                    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
                    print(f"FAILED {run_item['index']} {faction}/{opponent} reverse={reverse}: {error}", flush=True)
                    continue
                manifest["updated_utc"] = datetime.now(timezone.utc).isoformat()
                manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
                print(f"COMPLETE {run_item['index']} {faction}/{opponent} reverse={reverse} "
                      f"seed={replay_seed} seconds={proof['elapsed_seconds']}", flush=True)
    finally:
        if old_seed is None:
            os.environ.pop("CAMEO_DEV_SEED", None)
        else:
            os.environ["CAMEO_DEV_SEED"] = old_seed

    print(json.dumps(manifest, indent=2), flush=True)
    return 0 if not manifest["failures"] else 1

if __name__ == "__main__":
    raise SystemExit(main())

