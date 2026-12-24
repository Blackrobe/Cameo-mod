"""Summarize observed DEV economy traces from generated two-seat matches.

Ticks are simulation ticks. Missing traces stay unknown. A flagged stall is a
measurement for investigation, not proof of a faction defect.
"""
import argparse
import json
import sys
from pathlib import Path


def rows(path):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def one_file(root, pattern):
    paths = sorted(root.glob(pattern))
    if len(paths) != 1:
        raise ValueError(f"Expected one {pattern} in {root}; found {len(paths)}")
    return rows(paths[0])


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "audit"))
import miniyaml


def map_players(root):
    maps = list(root.parent.glob("maps/cameo/*/*/map.yaml"))
    if len(maps) != 1:
        raise ValueError(f"Expected one generated map beside {root}; found {len(maps)}")
    players = {}
    for node in miniyaml.load(maps[0]):
        if node.key == "Players":
            for ref in node.children:
                if ref.key in ("PlayerReference@Multi0", "PlayerReference@Multi1"):
                    fields = {c.key: c.value for c in ref.children}
                    players[fields["HomeLocation"]] = ref.key.split("@", 1)[1]
    if len(players) != 2:
        raise ValueError(f"Missing unique player homes in {maps[0]}")
    return players


def summarize(root):
    matches = one_file(root, "cameo-ai-matches.jsonl")
    players = one_file(root, "cameo-ai-players-*.jsonl")
    health = one_file(root, "cameo-ai-economy-health.jsonl")
    raw = one_file(root, "cameo-ai-economy-raw.jsonl")
    units = one_file(root, "cameo-ai-unit-queue-*.jsonl")
    proof_path = next((parent / "proof.json" for parent in root.parents
                       if (parent / "proof.json").is_file()), None)
    proof = json.loads(proof_path.read_text(encoding="utf-8")) if proof_path else {}
    horizon = proof.get("ticks") if proof.get("synthetic_end") else None
    before_end = lambda r: horizon is None or r.get("tick", 0) < horizon
    homes = map_players(root)
    result = []
    for match in sorted(matches, key=lambda m: m["player"]["home"]):
        player = match["player"]
        seat, spawn = player["seat"], player["spawn"]
        # Map-side bots can share spawn=0 in match records; homes identify them.
        name = homes[player["home"]]
        samples = sorted((r for r in players if r.get("seat") == seat and r.get("schema") == "cameo-player-sample" and before_end(r)), key=lambda r: r["tick"])
        events = sorted((r for r in players if r.get("seat") == seat and r.get("schema") == "cameo-player-event" and before_end(r)), key=lambda r: r["tick"])
        pulses = [r for r in health if r.get("player") == name and r.get("kind") == "pulse" and before_end(r)]
        ends = [r for r in health if r.get("player") == name and r.get("kind") == "end"]
        ledger = [r for r in raw if r.get("player") == name and before_end(r)]
        queue = [r for r in units if r.get("seat") == seat and before_end(r)]
        timeline = match["stats"].get("stats_timeline", [])
        fields = match["stats"].get("stats_timeline_fields", "").split(",")
        stats = [dict(zip(fields, row)) for row in timeline if horizon is None or row[0] < horizon]
        first = lambda rs, pred: next((r["tick"] for r in rs if pred(r)), None)
        placed = [{"tick": r["tick"], "actor": r.get("actor"), "actor_id": r.get("actor_id")} for r in events if r.get("kind") == "conyard_deployed"]
        buildings = [{"tick": r["tick"], "actor": r.get("actor"), "actor_id": r.get("actor_id")} for r in events if r.get("kind") == "building_placed"]
        credits = [r for r in ledger if r.get("kind") == "resource-accepted-tick" and r["evidence"].get("credited_value", 0) > 0]
        resource_types = set()
        for row in credits:
            for sample in row["evidence"].get("samples", []):
                if sample.get("resource_type"):
                    resource_types.add(sample["resource_type"])
        first_units = {}
        for row in sorted(queue, key=lambda r: r["tick"]):
            if row.get("kind") == "ready":
                first_units.setdefault(row["type"], row["tick"])
        flags = []
        if not samples or not pulses or not ends:
            flags.append("incomplete_trace")
        if samples and not any(r.get("conyards", 0) for r in samples):
            flags.append("no_sampled_yard")
        if pulses and not credits:
            flags.append("no_observed_resource_credit")
        if samples and not any(r.get("harvesters", 0) for r in samples):
            flags.append("no_sampled_harvester")
        if samples and not any(r.get("refineries", 0) for r in samples):
            flags.append("no_sampled_refinery")
        combat = lambda r: sum(r.get("army", {}).get(k, 0) for k in ("infantry", "vehicle", "air", "naval"))
        peak_army = max(samples, key=combat, default={})
        result.append({
            "game_uid": match["game_uid"], "seat": seat, "player_reference": name, "player": name,
            "faction": player["faction"], "bot": player["bot_type"],
            "opponents": [s["faction"] for s in match["seats"] if s["seat"] != seat],
            "observation_horizon": horizon, "synthetic_outcome": bool(horizon),
            "spawn": spawn, "duration_ticks": match["duration_ticks"],
            "started_utc": proof.get("started_utc"), "elapsed_seconds": proof.get("elapsed_seconds"),
            "startup_seconds": proof.get("startup_seconds"), "blocked_seconds": proof.get("blocked_seconds"),
            "runtime_sha256": proof.get("runtime_sha256"), "dev_sha256": proof.get("dev_sha256"),
            "manifest_sha256": proof.get("manifest_sha256"), "frans_lists_sha256": proof.get("frans_lists_sha256"),
            "outcome": player["outcome"],
            "yard_events": placed, "building_events": buildings,
            "first_harvester_sample": first(samples, lambda r: r.get("harvesters", 0) > 0),
            "first_refinery_sample": first(samples, lambda r: r.get("refineries", 0) > 0),
            "first_expansion_sample": first(samples, lambda r: r.get("expansions", 0) > 0),
            "first_tech_samples": {str(t): first(samples, lambda r, t=t: r.get("tech_tier", 0) >= t) for t in range(1, 7)},
            "peak_harvesters": max((r.get("harvesters", 0) for r in samples), default=None),
            "peak_refineries": max((r.get("refineries", 0) for r in samples), default=None),
            "peak_tech": max((r.get("tech_tier", 0) for r in samples), default=None),
            "peak_combat_units": combat(peak_army) if peak_army else None,
            "peak_army_tick": peak_army.get("tick"),
            "peak_army_composition": peak_army.get("army"),
            "peak_army_unit_types": peak_army.get("unit_types"),
            "first_resource_credit": first(credits, lambda r: True),
            "observed_credited_value": sum(r["evidence"]["credited_value"] for r in credits),
            "observed_resource_types": sorted(resource_types),
            "first_ready_units": first_units,
            "stats_timeline": stats,
            "idle_cash_samples": [r["tick"] for r in stats if r.get("banked", 0) >= 2000 and r.get("idle_queues", 0) > 0],
            "health_end_complete": bool(ends and all(r.get("complete") for r in ends)),
            "flags": flags,
        })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path, help="Completed match Logs directories")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = [row for root in args.logs for row in summarize(root)]
    text = json.dumps(data, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
