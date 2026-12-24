"""Isolated preplaced BFG support-power gate probe using the real AI order path."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import powered_asset_native_gdi as native

here = Path(__file__).resolve().parent
h = native.h
plan_dir = here / "bfg-gate-plan"
mode = None
original_make_map = h.arena.make_map


def fixture(record):
    return [record["actor_id"]]


def render(cases, rooms=1):
    if rooms != 1 or len(cases) != 1:
        raise ValueError("BFG gate fixture requires exactly one case and one room")
    template = (here / "bfg_gate_test.lua").read_text(encoding="utf-8")
    if template.count("BFG_MODE_PLACEHOLDER") != 1 or template.count("FIXTURES") != 0:
        raise ValueError("BFG Lua template changed")
    return template.replace("BFG_MODE_PLACEHOLDER", mode)


def make_map(folder, factions, cases):
    original_make_map(folder, factions, cases)
    map_path = folder / "map.yaml"
    map_text = map_path.read_text(encoding="utf-8")
    playable = "\t\tPlayable: True\n"
    lock_faction = "\t\tLockFaction: True\n"
    if map_text.count(playable) != 1:
        raise ValueError("Expected one playable player reference")
    if lock_faction not in map_text:
        map_text = map_text.replace(playable, playable + lock_faction)
    elif map_text.count(lock_faction) != 1:
        raise ValueError("Expected exactly one locked playable faction")
    bot_ref = "\tPlayerReference@Opponent:\n\t\tName: Opponent\n"
    bot_line = "\t\tBot: fransbot\n"
    if map_text.count(bot_ref) != 1 or map_text.count(bot_line) != 0:
        raise ValueError("Expected the fixed opponent reference without a bot")
    map_text = map_text.replace(bot_ref, bot_ref + "\t\tBot: hard\n\t\tPlayable: False\n")
    map_path.write_text(map_text, encoding="utf-8")

    candidate = mode.startswith("candidate-")
    tech_level = "no-superweapons" if mode.endswith("no-superweapons") else "superweapons"
    prerequisites = "\t\tPrerequisites:\n\t\t\t1: ~techlevel.superweapons\n" if candidate else ""
    rules_path = folder / "rules.yaml"
    rules_text = rules_path.read_text(encoding="utf-8")
    options = "\tMapOptions:\n\t\tGameSpeed: maximum\n"
    if rules_text.count(options) != 1 or "\t\tTechLevel:" in rules_text:
        raise ValueError("Expected the ordinary World MapOptions block without a tech override")
    rules_text = rules_text.replace(options, options + f"\t\tTechLevel: {tech_level}\n")
    player_resources = "\tPlayerResources:\n\t\tDefaultCash: 50000\n"
    if rules_text.count(player_resources) != 1:
        raise ValueError("Expected the existing Player rules block")
    decision = (
        "\tSupportPowerBotASModule@bfg-gate-test:\n"
        "\t\tDecisions:\n"
        "\t\t\tbfg-gate-test:\n"
        "\t\t\t\tOrderName: ArtilleryPowerInfoOrder\n"
        "\t\t\t\tMinimumAttractiveness: 1\n"
        "\t\t\t\tCoarseScanRadius: 20\n"
        "\t\t\t\tFineScanRadius: 1\n"
        "\t\t\t\tConsideration@target:\n"
        "\t\t\t\t\tAgainst: Enemy\n"
        "\t\t\t\t\tTypes: Ground\n"
        "\t\t\t\t\tAttractiveness: 100\n"
        "\t\t\t\t\tTargetMetric: Health\n"
        "\t\t\t\t\tCheckRadius: 6c0\n"
    )
    if "SupportPowerBotASModule@bfg-gate-test:" in rules_text:
        raise ValueError("Duplicate test support-power decision")
    rules_text = rules_text.replace(player_resources, player_resources + decision)
    rules_path.write_text(rules_text, encoding="utf-8")
    overlay = (
        "\nsteelconsortium_bfg10000:\n"
        "\t-Armament@Dummy:\n"
        "\t-Armament@Weapon:\n"
        "\tFireArmamentPower:\n"
        "\t\tArmamentName: superweapon\n"
        "\t\tStartFullyCharged: True\n"
        "\t\tChargeInterval: 1\n"
        + prerequisites
    )
    rules_path = folder / "rules.yaml"
    with rules_path.open("a", encoding="utf-8") as stream:
        stream.write(overlay)
    emitted_rules = rules_path.read_text(encoding="utf-8")
    candidate_gate = "\t\tPrerequisites:\n\t\t\t1: ~techlevel.superweapons\n"
    if candidate and emitted_rules.count(candidate_gate) != 1:
        raise ValueError("Candidate prerequisite is not at FireArmamentPower trait level")
    if not candidate and candidate_gate in emitted_rules:
        raise ValueError("Baseline map unexpectedly contains the candidate prerequisite")


def main():
    global mode
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=(
        "baseline-no-superweapons", "baseline-superweapons",
        "candidate-no-superweapons", "candidate-superweapons"))
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    mode = args.mode
    native.expected = ["td_gdi", "steelconsortium"]
    native.base.expected = native.expected
    h.fixture = fixture
    h.render = render
    h.arena.make_map = make_map
    started = datetime.now(timezone.utc)
    status = "failed"
    reason = ""
    try:
        h.run(SimpleNamespace(plan=plan_dir, batch=0, seed=args.seed, out=args.out.resolve(), rooms=1))
        receipt_path = args.out.resolve() / "receipt.json"
        support = Path(json.loads(receipt_path.read_text(encoding="utf-8"))["support"])
        lua_log = (support / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
        if f"BFG_TEST_MODE {mode}" not in lua_log or "BFG_FACTION_OK td_gdi,steelconsortium" not in lua_log:
            raise ValueError("BFG mode or faction receipt missing")
        power_rows = [line.removeprefix("BFG_POWER_OK ").split(",") for line in lua_log.splitlines()
                      if line.startswith("BFG_POWER_OK ")]
        if len(power_rows) != 1 or power_rows[0] != ["125", "20", "Normal", "1200", "1000", "Normal"]:
            raise ValueError(f"Native power proof mismatch: {power_rows}")
        result_rows = [line.removeprefix("BFG_TEST_RESULT ").split(",") for line in lua_log.splitlines()
                       if line.startswith("BFG_TEST_RESULT ")]
        if len(result_rows) != 1 or len(result_rows[0]) != 6:
            raise ValueError("BFG result receipt missing or repeated")
        result_mode, activations, activation_tick, damage, target_start, target_end = result_rows[0]
        activations, activation_tick, damage, target_start, target_end = map(
            int, (activations, activation_tick, damage, target_start, target_end))
        event_count = sum(line.startswith("BFG_SUPPORT_ACTIVATED ") for line in lua_log.splitlines())
        target_hits = sum(line.startswith("BFG_TARGET_HIT ") for line in lua_log.splitlines())
        if result_mode != mode or event_count != activations:
            raise ValueError("BFG activation receipt mismatch")
        if mode == "candidate-no-superweapons":
            if activations != 0 or activation_tick != -1 or damage != 0 or target_end != target_start:
                raise ValueError("Candidate support power activated without the superweapons tech level")
        elif activations < 1 or activation_tick < 0 or damage <= 0 or target_hits < 1 or target_end >= target_start:
            raise ValueError("Expected support power activation and BFG damage were not observed")
        status = "verified"
    except BaseException as exc:
        reason = repr(exc)
        raise
    finally:
        out = args.out.resolve()
        if out.exists():
            record = {
                "driver": 3,
                "mode": mode,
                "started_utc": started.isoformat(),
                "ended_utc": datetime.now(timezone.utc).isoformat(),
                "status": status,
                "reason": reason,
                "factions": ["td_gdi", "steelconsortium"],
                "faction_gate": "locked GDI playable reference and exact Lua faction assertion for both sides",
                "tech_level": "no-superweapons" if mode.endswith("no-superweapons") else "superweapons",
                "support_power_gate": "test-only AI decision routes the actual ArtilleryPowerInfoOrder through SupportPowerManager",
                "power_gate": "four native Consortium power plants at 300 each; Lua must prove the BFG owner's PowerState Normal and exact totals",
                "construction_gate": "not tested; BFG is preplaced by scenario to isolate support-power availability",
            }
            (out / "bfg-gate-driver-receipt.json").write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
