"""Run controlled, headless economic starts against one fixed opponent.

Uses the normal duel map and bot settings. The Lua objective ends each game at
the requested horizon; its result is synthetic and must not be used for scores.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
import sys

import run_ai_match_batch as duel
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "audit"))
import miniyaml


def selectable_factions(root):
    manifest = miniyaml.load_manifest(root)
    found = []
    for path in manifest.rules:
        for node in miniyaml.load(path):
            if node.key != "World":
                continue
            for faction in node.children:
                if not faction.key.startswith("FactionCA@"):
                    continue
                fields = {c.key: c.value for c in faction.children}
                name = fields.get("InternalName", "")
                if name and not name.lower().startswith("random") and fields.get("Selectable", "true").lower() == "true":
                    found.append(name)
    return list(dict.fromkeys(found))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(root, runtime, output, faction, opponent, reverse, ticks, index, probe=False, full=False):
    a, b = (opponent, faction) if reverse else (faction, opponent)
    tag = f"economy_{index:02d}_{a}_vs_{b}"
    folder = output / tag
    if folder.exists():
        proof = folder / "proof.json"
        if proof.is_file():
            prior = json.loads(proof.read_text(encoding="utf-8"))
            if prior.get("valid") and prior.get("ticks") == (None if full else ticks) and prior.get("runtime_sha256") == sha(runtime / "OpenRA.Mods.Common.dll"):
                return prior
        raise FileExistsError(f"Unverified output already exists: {folder}")
    folder.mkdir(parents=True)
    matchup = {"side_a": {"faction": a, "bot": "hard"}, "side_b": {"faction": b, "bot": "hard"}, "variant": tag}
    variant = folder / "variants" / tag
    duel.write_variant_from_oramap(duel.DEFAULT_MAP, variant, matchup, 3 if full else 1)
    rules = variant / duel.HARNESS_RULES_NAME
    text = rules.read_text(encoding="utf-8")
    if not text.startswith("World:"):
        raise ValueError("Unexpected duel rules")
    if not full:
        text = text.replace("World:", "World:\n\tLuaScript:\n\t\tScripts: economy_end.lua", 1)
        rules.write_text(text, encoding="utf-8")
        script = (
        'local p, objective, started, ended\n'
        'WorldLoaded = function()\n'
        '  p = Player.GetPlayer("Multi0")\n'
        '  objective = p.AddPrimaryObjective("End the controlled observation")\n'
        '  started = DateTime.GameTime\n'
        'end\n'
        'Tick = function()\n'
        f'  if not ended and DateTime.GameTime - started >= {ticks} then\n'
        '    ended = true; p.MarkFailedObjective(objective)\n'
        '  end\n'
        'end\n')
        if probe:
            script = (Path(__file__).parent / "scrin_explorer_probe.lua").read_text(encoding="utf-8").replace("__HORIZON__", str(ticks))
        (variant / "economy_end.lua").write_text(script, encoding="utf-8")
    leaf = duel.prepare_match_support(folder, folder / "variants", tag, 1, 0, 1, "dev")
    running = subprocess.check_output(["powershell", "-NoProfile", "-Command",
        "@(Get-Process OpenRA -ErrorAction SilentlyContinue).Count"], text=True)
    if int(running.strip()) >= 3:
        raise RuntimeError("Three game drivers already running")
    args = ["Game.Mod=cameo-dev", "Sound.Device=none", "Game.Platform=Null",
            f"Engine.EngineDir={runtime}", f"Engine.ModSearchPaths={runtime / 'mods'}",
            f"Engine.SupportDir={leaf}", f"Launch.Map={tag}", f"Launch.Benchmark={duel.BENCHMARK_PREFIX}"]
    binary_hash = sha(runtime / "OpenRA.Mods.Common.dll")
    dev_hash = sha(runtime / "OpenRA.Mods.Cameo.Dev.dll")
    mod_hash = sha(runtime / "mods/cameo/mod.yaml")
    frans_list_hash = sha(runtime / "mods/cameo/ai/fransbot_lists.yaml")
    generator_hash = sha(Path(__file__).with_name("gen_fransbot_lists.py"))
    print(f"START {tag}", flush=True)
    started_utc = datetime.now(timezone.utc).isoformat()
    started = time.time()
    code, console, status = duel.run_match(runtime / "OpenRA.exe", runtime, args, 1800, leaf / "Logs" / "debug.log", 120)
    elapsed = time.time() - started
    logs = leaf / "Logs"
    (folder / "console.log").write_text(console, encoding="utf-8")
    graphics = (logs / "graphics.log").read_text(errors="replace") if (logs / "graphics.log").exists() else ""
    debug = (logs / "debug.log").read_text(errors="replace") if (logs / "debug.log").exists() else ""
    matches = logs / duel.MATCH_LOG
    health = logs / "cameo-ai-economy-health.jsonl"
    end_rows = []
    if health.exists():
        end_rows = [r for line in health.open(encoding="utf-8") if (r := json.loads(line)).get("kind") == "end"]
    exceptions = [p.name for p in logs.glob("exception-*.log")]
    valid = (code == 0 and status == "ok" and duel.HEADLESS_LOG_MARKER in graphics
             and "[CAMEO-DEV] Dev assembly loaded" in debug and not exceptions
             and matches.is_file() and matches.stat().st_size > 0 and len(end_rows) == 2
             and all(r.get("complete") for r in end_rows)
             and binary_hash == sha(runtime / "OpenRA.Mods.Common.dll")
             and dev_hash == sha(runtime / "OpenRA.Mods.Cameo.Dev.dll")
             and mod_hash == sha(runtime / "mods/cameo/mod.yaml"))
    proof = {"valid": valid, "faction": faction, "opponent": opponent, "side": "Multi1" if reverse else "Multi0",
             "ticks": None if full else ticks, "started_utc": started_utc,
             "exit_code": code, "status": status, "elapsed_seconds": round(elapsed, 2),
             "startup_seconds": round(max(0, health.stat().st_ctime - started), 2) if health.exists() else None,
             "blocked_seconds": 0, "runtime_sha256": binary_hash, "dev_sha256": dev_hash,
             "manifest_sha256": mod_hash, "frans_lists_sha256": frans_list_hash,
             "generator_sha256": generator_hash, "map_sha256": sha(duel.DEFAULT_MAP), "exceptions": exceptions,
             "logs": str(logs), "synthetic_end": not full, "time_limit_option": 3 if full else None}
    (folder / "proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print(f"END {tag} {json.dumps(proof)}", flush=True)
    if not valid:
        raise RuntimeError(f"Invalid run: {folder}")
    return proof


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--factions", help="Comma separated faction IDs; default all selectable non-random")
    p.add_argument("--opponent", default="td_gdi")
    p.add_argument("--ticks", type=int, default=6000)
    p.add_argument("--explorer-probe", action="store_true", help="Force one Explorer deployment in a Scrin Multi0 start")
    p.add_argument("--full-paired", action="store_true", help="Run natural matches covering all selectable factions")
    p.add_argument("--reverse", action="store_true", help="Put the controlled faction in seat Multi1 for one-sided controlled starts")
    p.add_argument("--natural-end", action="store_true", help="Let selected controlled matches end normally")
    args = p.parse_args()
    root = args.source.resolve()
    # The duel helpers resolve their starting units and map paths against this source.
    duel.REPO_ROOT = root
    duel.DEFAULT_MAP = root / "mods/cameo/maps/_ra_a-nuclear-winter.oramap"
    duel.TEMPLATE_MAP = root / "mods/cameo/maps/ai_duel_gate_20260928"
    duel.UNIT_GROUP_SEARCH = (root / "mods/cameo/rules", root / "mods/cameo/ContentPacks")
    factions = args.factions.split(",") if args.factions else selectable_factions(root)
    if len(factions) != len(set(factions)) or args.ticks <= 0:
        p.error("Factions must be unique and ticks positive")
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    if args.full_paired:
        if args.factions or args.explorer_probe or args.reverse or args.natural_end:
            p.error("--full-paired cannot be combined with --factions, --explorer-probe, --reverse or --natural-end")
        first = [("armymen", "td_gdi"), ("td_gdi", "armymen"),
                 ("armymen", "td_nod"), ("td_nod", "armymen")]
        remaining = [f for f in factions if f not in {"armymen", "td_gdi", "td_nod"}]
        pairs = first + [(remaining[i], remaining[i + 1]) for i in range(0, len(remaining) - 1, 2)]
        if len(remaining) % 2:
            pairs.append((remaining[-1], "td_gdi"))
        for index, (a, b) in enumerate(pairs):
            results.append(run(root, args.runtime.resolve(), args.output.resolve(), a, b, False, None, index, full=True))
        print(f"Completed {len(results)} valid full matches", flush=True)
        return
    for index, faction in enumerate(factions):
        opponent = "td_nod" if faction == args.opponent else args.opponent
        results.append(run(root, args.runtime.resolve(), args.output.resolve(), faction, opponent,
                           (bool(index % 2) != args.reverse) and faction != "td_nod", args.ticks, index, args.explorer_probe,
                           full=args.natural_end))
    print(f"Completed {len(results)} valid controlled starts", flush=True)


if __name__ == "__main__":
    main()

