"""Run the three frozen compact rifle trial arms one at a time, then compare receipts."""
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
PRE = h.load(HERE / "rifle-compact-preflight.json")
PLAN = HERE / "rifle-compact-mixed-plan-v2"
PLAN_SHA = PRE["input_plan"]["packed_plan_sha256"]
SEED = 880918
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
ARMS = (
    ("04", HERE / "rifle-escort-04-candidate-dev", "cdd205a38774b678"),
    ("05", HERE / "rifle-compact-05-dev", "6506f40297405a51"),
    ("06", HERE / "rifle-compact-06-dev", "be405abc9751dc78"),
)
PROGRESS = HERE / "rifle-compact-progress.json"
OUT = HERE / "rifle-compact-comparison.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify_arm(name, runtime, rules, output):
    receipt = read(output / "receipt.json")
    setup = read(output / "setup.json")
    stance = read(output / "stance-validation.json")
    rows = read(output / "actor_receipts.json")
    h.require(receipt["status"] == "ok" and receipt["exit_code"] == 0 and len(rows) == 68,
              f"Rifle-{name}: receipt or 68-round count failed")
    h.require(setup["plan_sha256"] == PLAN_SHA and setup["seed"] == SEED and
              setup["rules_hash"] == rules and setup["dll_hash"] == DLL,
              f"Rifle-{name}: seed/plan/runtime fingerprint mismatch")
    native_units = sum(r["count"] + r["enemy_count"] for r in rows)
    h.require(stance["status"] == "verified" and stance["plan_sha256"] == PLAN_SHA and
              stance["seed"] == SEED and stance["native_applied_unit_receipts"] == native_units and
              stance["end_state_samples"] >= 68, f"Rifle-{name}: native stance/end-state receipt mismatch")
    log_path = Path(receipt["support"]) / "Logs" / "lua.log"
    lines = log_path.read_text(encoding="utf-8-sig").splitlines()
    for prefix, expected in (("BATCH_INIT ", 68), ("BATCH_END ", 68), ("BATCH_CLEAN ", 69),
                             ("OWNER_OK ", 68), ("TRACE_NATIVE_STANCE ", native_units),
                             ("TRACE_STANCE ", native_units)):
        h.require(sum(line.startswith(prefix) for line in lines) == expected,
                  f"Rifle-{name}: {prefix.strip()} count mismatch")
    failures = [line for line in lines if line.startswith("BATCH_FAIL ") or
                line.startswith("Fatal Lua Error:") or "Unhandled Exception" in line]
    h.require(not failures, f"Rifle-{name}: fatal Lua/CLR signal: {failures[:1]}")
    native = [line.split(" ", 1)[1].split(",") for line in lines if line.startswith("TRACE_NATIVE_STANCE ")]
    applied = [line.split(" ", 1)[1].split(",") for line in lines if line.startswith("TRACE_STANCE ")]
    h.require(all(entry[-1] == "AttackAnything" for entry in native) and
              all(entry[-2:] == ["AttackAnything", "AttackAnything"] for entry in applied),
              f"Rifle-{name}: native or restored stance differs")
    h.require(setup["rules_hash"] == rules and setup["dll_hash"] == DLL,
              f"Rifle-{name}: setup fingerprint mismatch")
    return dict(runtime=str(runtime), rules_hash=rules, dll_hash=DLL, receipt=receipt,
                setup=setup, stance=stance, rows=rows)


def main():
    h.require(not PROGRESS.exists() and not OUT.exists(), "Rifle compact run or report already exists")
    plan, checksum = h.read_plan(PLAN)
    records = plan["batches"][0]["records"]
    h.require(checksum == PLAN_SHA and len(records) == 68 and len(plan["batches"]) == 1,
              "Rifle compact frozen plan changed")
    h.require(all(not (HERE / f"rifle-compact-{name}-seed-{SEED}").exists() for name, _, _ in ARMS),
              "One or more rifle compact output directories already exist")
    h.dump(PROGRESS, dict(status="running", started_utc=utc_now(), plan_sha256=PLAN_SHA,
        seed=SEED, rounds_per_arm=68, completed=[], total_arms=3))
    arms, entries, previous_maps = {}, [], None
    for name, runtime, rules in ARMS:
        out = HERE / f"rifle-compact-{name}-seed-{SEED}"
        started = utc_now()
        timer = time.monotonic()
        proc = subprocess.run([sys.executable, str(HERE / "run_wave3_native.py"),
            str(PLAN), "--seed", str(SEED), "--out", out.name,
            "--runtime", str(runtime), "--rules-hash", rules], cwd=HERE, check=False)
        wall = round(time.monotonic() - timer, 2)
        if proc.returncode != 0:
            h.dump(PROGRESS, dict(status="stopped_on_failure", failed_arm=name, exit_code=proc.returncode,
                completed=entries, updated_utc=utc_now()))
            raise SystemExit(proc.returncode)
        result = verify_arm(name, runtime, rules, out)
        maps = result["setup"]["map_hashes"]
        if previous_maps is not None:
            for key in ("map.bin", "map.yaml", "test.lua"):
                h.require(maps.get(key) == previous_maps.get(key), f"Rifle-{name}: matched map changed: {key}")
        else:
            previous_maps = maps
        arms[name] = result
        entry = dict(arm=name, started_utc=started, ended_utc=result["receipt"]["ended_utc"],
            wall_seconds=wall, active_seconds=result["receipt"]["active_seconds"], rounds=68,
            units=result["stance"]["native_applied_unit_receipts"], rules_hash=rules,
            output=str(out), plan_sha256=PLAN_SHA)
        entries.append(entry)
        h.dump(PROGRESS, dict(status="running", updated_utc=utc_now(), plan_sha256=PLAN_SHA,
            seed=SEED, completed=entries, total_arms=3, last=entry))
        print(f"rifle compact {name} validated: 68 rounds, {entry['active_seconds']} active seconds", flush=True)

    base = arms["04"]["rows"]
    comparisons = {}
    for candidate_name in ("05", "06"):
        candidate = arms[candidate_name]["rows"]
        grouped, flips = defaultdict(list), []
        shared = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation",
                  "cost", "enemy_cost", "hp", "enemy_hp", "owner_factions", "subject_stance", "opponent_stance")
        for old, new in zip(base, candidate):
            h.require(tuple(old[k] for k in shared) == tuple(new[k] for k in shared),
                      f"Rifle-{candidate_name}: matched fixture changed at {old['result']['round']}")
            ra, rb = old["result"], new["result"]
            sample = dict(round=ra["round"], actor_id=old["actor_id"], opponent=old["opponent"], role=old["role"],
                gap=old["gap"], orientation=old["orientation"], count=old["count"], enemy_count=old["enemy_count"],
                arm04=ra["outcome"], arm=candidate_name, candidate=rb["outcome"],
                hp04=ra["hp"], hp=rb["hp"], enemy_hp04=ra["enemy_hp"], enemy_hp=rb["enemy_hp"],
                ticks04=ra["ticks"], ticks=rb["ticks"], hp_pct04=ra["hp_pct"], hp_pct=rb["hp_pct"],
                enemy_hp_pct04=ra["enemy_hp_pct"], enemy_hp_pct=rb["enemy_hp_pct"])
            key = (old["actor_id"], old["opponent"], old["role"])
            grouped[key].append(sample)
            if ra["outcome"] != rb["outcome"]:
                flips.append(sample)
        pair_rows = [dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(values),
            outcomes_04=dict(Counter(row["arm04"] for row in values)),
            outcomes_candidate=dict(Counter(row["candidate"] for row in values)), rounds=values)
            for key, values in sorted(grouped.items())]
        comparisons[candidate_name] = dict(candidate_rules=arms[candidate_name]["setup"]["rules_hash"],
            arm04_rules=arms["04"]["setup"]["rules_hash"], candidate_outcomes=dict(
                Counter(r["result"]["outcome"] for r in candidate)), arm04_outcomes=dict(
                Counter(r["result"]["outcome"] for r in base)), outcome_flip_count=len(flips),
            flips=flips, pairs=pair_rows)
    report = dict(status="validated matched three-arm compact native-order experiment; diagnostic only",
        seed=SEED, plan_sha256=PLAN_SHA, rounds_per_arm=68, pair_count=17, cap_ticks=1250,
        dll_hash=DLL, input_hashes=PRE["input_plan"]["input_hashes"], arms={name: dict(
            rules_hash=arms[name]["setup"]["rules_hash"], active_seconds=arms[name]["receipt"]["active_seconds"],
            stance_units=arms[name]["stance"]["native_applied_unit_receipts"], output=str(
                HERE / f"rifle-compact-{name}-seed-{SEED}")) for name, _, _ in ARMS},
        comparisons=comparisons)
    h.dump(OUT, report)
    h.dump(PROGRESS, dict(status="complete", ended_utc=utc_now(), plan_sha256=PLAN_SHA,
        seed=SEED, rounds_per_arm=68, completed=entries, total_arms=3, total_active_seconds=round(
            sum(row["active_seconds"] for row in entries), 2), comparison=str(OUT)))
    print("Rifle compact 04/05/06 comparison complete: 17 pairs, 68 rounds per arm")


if __name__ == "__main__":
    main()
