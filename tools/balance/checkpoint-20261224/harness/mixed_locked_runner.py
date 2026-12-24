"""Pack owner-preserving serial cases into one map and validate every round."""
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import json
import re
import sys
import time

import arena_batch as h
import army_trial as arm
import mixed_batch as m

HERE = Path(__file__).resolve().parent
DEV = HERE / "lean-baseline"


def configure():
    h.arena.DEV = DEV
    h.arena.make_map = locked_make_map
    h.fixture = m.fixture
    h.render = m.render
    h.validate = m.validate
    h.checked_fingerprint = lambda: arm.runtime_fingerprint(h)
    h._fingerprint = h._stat = None


def locked_make_map(folder, factions, cases):
    m.make_map(folder, factions, cases)
    path = folder / "map.yaml"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    output = []
    for i, line in enumerate(lines):
        output.append(line)
        if line.startswith("\t\tFaction: ") and line.strip() != "Faction: Random":
            next_line = lines[i + 1] if i + 1 < len(lines) else ""
            if not next_line.startswith("\t\tLockFaction:"):
                output.append("\t\tLockFaction: True\n")
    text = "".join(output)
    refs = re.findall(r"^\tPlayerReference@Arena[AB]_[^:]+:", text, flags=re.M)
    h.require(refs, "Mixed-owner map contains no explicit arena owners")
    h.require("\t\tLockFaction: True\n" in text, "Faction locks were not written")
    path.write_text(text, encoding="utf-8")


def pilot_plan():
    source, source_sha = h.read_plan(HERE / "more-v2-baseline-plan")
    selected = []
    for index in (0, 1):
        batch = source["batches"][index]
        records = batch["records"][:4]
        h.require(len(records) == 4, "Pilot pair incomplete")
        h.require([(r["gap"], r["orientation"]) for r in records] ==
                  [(4, 1), (4, -1), (12, 1), (12, -1)], "Pilot pair lost exact controls")
        selected.extend(dict(r, owner_factions=batch["factions"]) for r in records)
    h.require(selected[0]["owner_factions"] != selected[4]["owner_factions"], "Pilot must use two owner pairs")
    out = HERE / "mixed-owner-pilot-plan"
    h.require(not out.exists(), "Pilot plan exists; refusing overwrite")
    out.mkdir()
    plan = dict(version=1, budget=source["budget"], source_sha256=source_sha, skipped=[],
                batches=[dict(index=0, factions=["scrin", "scrin"], terrain="mixed", room_safe=False,
                              mixed=True, records=selected)])
    plan["sha256"] = h.digest(plan)
    h.dump(out / "plan.json", plan)
    return out


def prepare_all():
    configure()
    pilot = pilot_plan()
    print("pilot", pilot, len(h.read_plan(pilot)[0]["batches"][0]["records"]), "rounds")
    for name in ("wave2-primary", "wave2-confirmation"):
        destination = HERE / f"{name}-mixed-plan"
        h.require(not destination.exists(), f"Mixed plan already exists: {destination}")
        m.mixed_plan(HERE / f"{name}-plan", destination)
        plan, checksum = h.read_plan(destination)
        print(name, len(plan["batches"]), "games", sum(len(b["records"]) for b in plan["batches"]),
              "rounds", "plan", checksum)


def run_pilot():
    configure()
    plan_dir = HERE / "mixed-owner-pilot-plan"
    plan, checksum = h.read_plan(plan_dir)
    batch = plan["batches"][0]
    h.require(len(batch["records"]) == 8 and batch["mixed"], "Unexpected pilot cases")
    out = HERE / "mixed-owner-pilot"
    h.require(not out.exists(), "Pilot output exists; refusing overwrite")
    started = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    h.run(SimpleNamespace(plan=plan_dir, batch=0, seed=871030, out=out, rooms=1))
    elapsed = round(time.monotonic() - start, 2)
    rows = h.load(out / "actor_receipts.json")
    serial_root = HERE / "army-more-locked-lean-v2"
    comparisons = []
    for start_index, serial_batch, serial_seed in ((0, 0, 871030), (4, 1, 871031)):
        ref = h.load(serial_root / f"baseline-batch-{serial_batch:02}" / "actor_receipts.json")[:4]
        got = rows[start_index:start_index + 4]
        fields = ("actor_id", "opponent", "role", "count", "enemy_count", "gap", "orientation")
        h.require([tuple(r[k] for k in fields) for r in ref] ==
                  [tuple(r[k] for k in fields) for r in got], "Pilot fixture mismatch")
        comparisons.append(dict(owner_pair=got[0]["owner_factions"], mixed_seed=871030,
                                serial_seed=serial_seed, fixtures_equal=True,
                                same_seed_results_equal=(serial_seed == 871030 and
                                                         all(a["result"] == b["result"] for a, b in zip(ref, got))),
                                rounds=4))
    report = dict(status="validated", started_utc=started, elapsed_seconds=elapsed, seed=871030,
                  plan_sha256=checksum, rules_hash=rows[0]["rules_hash"], dll_hash=rows[0]["dll_hash"],
                  rounds=len(rows), owner_pairs=sorted({tuple(r["owner_factions"]) for r in batch["records"]}),
                  owner_receipts=len(rows), serial_comparisons=comparisons,
                  result_rows=[dict(actor_id=r["actor_id"], opponent=r["opponent"], role=r["role"],
                                    gap=r["gap"], orientation=r["orientation"], result=r["result"])
                               for r in rows])
    h.dump(out / "pilot-comparison.json", report)
    print("mixed pilot valid", len(rows), "rounds", elapsed, "seconds", comparisons, flush=True)


def summarize_mixed(name, plan, checksum, out, completed, started, status, failures):
    rows = []
    for entry in completed:
        rows.extend(h.load(out / entry["leaf"] / "actor_receipts.json"))
    pairs = {}
    actors = {}
    from collections import Counter
    for row in rows:
        pkey = (row["actor_id"], row["opponent"], row["role"])
        p = pairs.setdefault(pkey, {"samples": 0, "outcomes": Counter(), "hp": 0.0, "enemy_hp": 0.0})
        p["samples"] += 1
        p["outcomes"][row["result"]["outcome"]] += 1
        p["hp"] += row["result"]["hp_pct"]
        p["enemy_hp"] += row["result"]["enemy_hp_pct"]
        a = actors.setdefault(row["actor_id"], {"samples": 0, "opponents": set(), "outcomes": Counter()})
        a["samples"] += 1
        a["opponents"].add(row["opponent"])
        a["outcomes"][row["result"]["outcome"]] += 1
    pair_report = [dict(actor_id=k[0], opponent=k[1], role=k[2], samples=v["samples"],
                        outcomes=dict(v["outcomes"]), avg_hp_pct=round(v["hp"] / v["samples"], 3),
                        avg_opponent_hp_pct=round(v["enemy_hp"] / v["samples"], 3))
                   for k, v in sorted(pairs.items())]
    actor_report = [dict(actor_id=k, samples=v["samples"], opponents=sorted(v["opponents"]),
                         outcomes=dict(v["outcomes"])) for k, v in sorted(actors.items())]
    h.dump(out / "summary.json", dict(status=status, name=name, started_utc=started,
           updated_utc=datetime.now(timezone.utc).isoformat(), completed_batches=len(completed),
           total_batches=len(plan["batches"]), completed_rounds=len(rows),
           expected_rounds=sum(len(b["records"]) for b in plan["batches"]),
           expected_subjects=len({r["actor_id"] for b in plan["batches"] for r in b["records"]}),
           covered_subjects=len(actors), plan_sha256=checksum, failures=failures,
           pairs=pair_report, actors=actor_report, recent=completed[-8:]))


def run_full(name):
    configure()
    plan_dir = HERE / f"{name}-mixed-plan"
    plan, checksum = h.read_plan(plan_dir)
    out = HERE / f"{name}-mixed"
    h.require(not out.exists(), f"Mixed output exists; refusing overwrite: {out}")
    out.mkdir()
    started = datetime.now(timezone.utc).isoformat()
    completed, failures = [], []
    total_rounds = sum(len(b["records"]) for b in plan["batches"])
    h.dump(out / "provenance.json", dict(plan_sha256=checksum,
           source_plan_sha256=plan.get("source_sha256"), rules_hash=h.checked_fingerprint()[0],
           dll_hash=h.checked_fingerprint()[1], runtime=str(DEV), execution="one map, serial cases, faction-locked owners"))
    seed_base = 876000 if name == "wave2-primary" else 877000
    h.dump(out / "progress.json", dict(status="running", started_utc=started,
           total_batches=len(plan["batches"]), total_rounds=total_rounds, completed_batches=0, completed_rounds=0))
    for index, batch in enumerate(plan["batches"]):
        if (out / "STOP").exists():
            summarize_mixed(name, plan, checksum, out, completed, started, "paused", failures)
            h.dump(out / "progress.json", dict(status="paused", completed_batches=len(completed),
                   completed_rounds=sum(x["rounds"] for x in completed), total_batches=len(plan["batches"]),
                   total_rounds=total_rounds, updated_utc=datetime.now(timezone.utc).isoformat()))
            return
        seed = seed_base + index
        leaf_name = f"batch-{index:04d}-seed-{seed}"
        start = time.monotonic()
        try:
            h.run(SimpleNamespace(plan=plan_dir, batch=index, seed=seed, out=out / leaf_name, rooms=1))
        except (ValueError, OSError, KeyError, IndexError) as exc:
            failure = dict(batch=index, seed=seed, leaf=leaf_name, error=str(exc))
            failures.append(failure)
            h.dump(out / "failures.json", failures)
            h.dump(out / "progress.json", dict(status="stopped_on_validation_failure",
                   completed_batches=len(completed), completed_rounds=sum(x["rounds"] for x in completed),
                   failed=failure, total_batches=len(plan["batches"]), total_rounds=total_rounds))
            summarize_mixed(name, plan, checksum, out, completed, started, "stopped_on_validation_failure", failures)
            print(f"{name} stopped at batch {index} on validation error: {exc}", flush=True)
            return
        elapsed = round(time.monotonic() - start, 2)
        entry = dict(batch=index, seed=seed, leaf=leaf_name, seconds=elapsed,
                     active_seconds=h.load(out / leaf_name / "receipt.json")["active_seconds"],
                     rounds=len(batch["records"]), subjects=sorted({r["actor_id"] for r in batch["records"]}))
        completed.append(entry)
        progress = dict(status="running", started_utc=started, updated_utc=datetime.now(timezone.utc).isoformat(),
                        total_batches=len(plan["batches"]), total_rounds=total_rounds,
                        completed_batches=len(completed), completed_rounds=sum(x["rounds"] for x in completed),
                        last=entry)
        h.dump(out / "progress.json", progress)
        summarize_mixed(name, plan, checksum, out, completed, started, "running", failures)
        print(f"{name} mixed batch {index + 1}/{len(plan['batches'])}: {entry['rounds']} rounds, "
              f"{elapsed}s", flush=True)
    status = "complete" if not failures else "complete_with_failures"
    h.dump(out / "progress.json", dict(status=status, ended_utc=datetime.now(timezone.utc).isoformat(),
           completed_batches=len(completed), completed_rounds=sum(x["rounds"] for x in completed),
           total_batches=len(plan["batches"]), total_rounds=total_rounds, failed_batches=len(failures)))
    summarize_mixed(name, plan, checksum, out, completed, started, status, failures)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Use prepare, pilot, wave2-primary or wave2-confirmation")
    if sys.argv[1] == "prepare":
        prepare_all()
    elif sys.argv[1] == "pilot":
        run_pilot()
    elif sys.argv[1] in ("wave2-primary", "wave2-confirmation"):
        run_full(sys.argv[1])
    else:
        raise SystemExit("Unknown mode")
