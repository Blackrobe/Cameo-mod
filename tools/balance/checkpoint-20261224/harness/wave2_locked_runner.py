"""Serial, faction-locked execution and per-actor rollup for a frozen wave2 plan."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import hashlib
import sys
import time

import arena_batch as h
import locked_trial as l

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "combat-coverage"
DEV = HERE / "lean-baseline"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configure():
    h.arena.DEV = DEV
    h.arena.make_map = l.make_map
    h.fixture = l.fixture
    h.render = l.render
    h.validate = l.validate
    h.checked_fingerprint = lambda: l.runtime_fingerprint(h)
    h._fingerprint = h._stat = None


def summarize(plan, checksum, out, completed, failures, started, status):
    all_rows = []
    for entry in completed:
        all_rows.extend(h.load(out / entry["leaf"] / "actor_receipts.json"))
    grouped = defaultdict(list)
    actor_rows = defaultdict(list)
    for row in all_rows:
        grouped[(row["actor_id"], row["opponent"], row["role"])].append(row)
        actor_rows[row["actor_id"]].append(row)

    pairs = []
    for key, rows in sorted(grouped.items()):
        outcomes = Counter(r["result"]["outcome"] for r in rows)
        pairs.append(dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(rows),
                          outcomes=dict(sorted(outcomes.items())),
                          avg_subject_hp_pct=round(sum(r["result"]["hp_pct"] for r in rows) / len(rows), 3),
                          avg_opponent_hp_pct=round(sum(r["result"]["enemy_hp_pct"] for r in rows) / len(rows), 3),
                          selected_factions=sorted({tuple(plan["batches"][r["batch"]]["factions"]) for r in rows})))
    actors = []
    for actor_id, rows in sorted(actor_rows.items()):
        outcomes = Counter(r["result"]["outcome"] for r in rows)
        actors.append(dict(actor_id=actor_id, samples=len(rows), opponents=sorted({r["opponent"] for r in rows}),
                           roles=sorted({r["role"] for r in rows}), outcomes=dict(sorted(outcomes.items())),
                           avg_hp_pct=round(sum(r["result"]["hp_pct"] for r in rows) / len(rows), 3),
                           avg_opponent_hp_pct=round(sum(r["result"]["enemy_hp_pct"] for r in rows) / len(rows), 3)))

    expected_actors = sorted({r["actor_id"] for b in plan["batches"] for r in b["records"]})
    done_actors = sorted(actor_rows)
    now = datetime.now(timezone.utc).isoformat()
    total_rounds = sum(len(b["records"]) for b in plan["batches"])
    report = dict(status=status, started_utc=started, updated_utc=now, completed_batches=len(completed),
                  total_batches=len(plan["batches"]), completed_rounds=len(all_rows), expected_rounds=total_rounds,
                  expected_subjects=len(expected_actors), covered_subjects=len(done_actors),
                  expected_actor_ids=expected_actors, covered_actor_ids=done_actors,
                  excluded=plan.get("skipped", []), plan_sha256=checksum,
                  rules_hash=all_rows[0]["rules_hash"] if all_rows else None,
                  dll_hash=all_rows[0]["dll_hash"] if all_rows else None,
                  failures=failures, pairs=pairs, actors=actors, recent=completed[-8:])
    h.dump(out / "summary.json", report)
    return report


def run(name):
    if name not in ("wave2-primary", "wave2-confirmation"):
        raise ValueError("Unknown wave2 plan")
    configure()
    plan_dir = HERE / f"{name}-plan"
    plan, checksum = h.read_plan(plan_dir)
    out = HERE / f"{name}-locked"
    h.require(not out.exists(), f"Output exists; refusing to overwrite: {out}")
    out.mkdir()
    source_csv = ROOT / f"{name}.csv"
    source_ids = ROOT / f"{name}.ids"
    provenance = dict(plan_sha256=checksum, pairs_csv_sha256=sha(source_csv), ids_sha256=sha(source_ids),
                      rules_hash=h.checked_fingerprint()[0], dll_hash=h.checked_fingerprint()[1],
                      runtime=str(DEV), execution="serial one-room faction-locked")
    h.dump(out / "provenance.json", provenance)

    started = datetime.now(timezone.utc).isoformat()
    total_rounds = sum(len(b["records"]) for b in plan["batches"])
    completed = []
    failures = []
    progress = dict(status="running", started_utc=started, total_batches=len(plan["batches"]),
                    total_rounds=total_rounds, completed_batches=0, completed_rounds=0)
    h.dump(out / "progress.json", progress)
    seed_base = 874000 if name == "wave2-primary" else 875000
    for batch, record in enumerate(plan["batches"]):
        if (out / "STOP").exists():
            progress.update(status="paused", updated_utc=datetime.now(timezone.utc).isoformat())
            h.dump(out / "progress.json", progress)
            summarize(plan, checksum, out, completed, failures, started, "paused")
            return
        l.factions = record["factions"]
        seed = seed_base + batch
        leaf_name = f"batch-{batch:04d}-seed-{seed}"
        leaf = out / leaf_name
        began = time.monotonic()
        try:
            h.run(SimpleNamespace(plan=plan_dir, batch=batch, seed=seed, out=leaf, rooms=1))
        except (ValueError, OSError, KeyError, IndexError) as exc:
            failure = dict(batch=batch, seed=seed, error=str(exc), leaf=leaf_name)
            failures.append(failure)
            progress.update(updated_utc=datetime.now(timezone.utc).isoformat(), failed_batches=len(failures),
                            last_failure=failure)
            h.dump(out / "progress.json", progress)
            h.dump(out / "failures.json", failures)
            summarize(plan, checksum, out, completed, failures, started, "running")
            print(f"{name} FAILED batch {batch + 1}/{len(plan['batches'])}: {exc}", flush=True)
            continue
        elapsed = round(time.monotonic() - began, 2)
        receipt = h.load(leaf / "receipt.json")
        entry = dict(batch=batch, seed=seed, leaf=leaf_name, seconds=elapsed,
                     active_seconds=receipt["active_seconds"], rounds=len(record["records"]),
                     subjects=sorted({r["actor_id"] for r in record["records"]}), factions=record["factions"])
        completed.append(entry)
        progress.update(updated_utc=datetime.now(timezone.utc).isoformat(), completed_batches=len(completed),
                        completed_rounds=sum(x["rounds"] for x in completed), last=entry)
        h.dump(out / "progress.json", progress)
        summarize(plan, checksum, out, completed, failures, started, "running")
        print(f"{name} batch {batch + 1}/{len(plan['batches'])}: {entry['rounds']} rounds, {elapsed}s, "
              f"{entry['factions']}", flush=True)

    final_status = "complete" if not failures else "complete_with_failures"
    progress.update(status=final_status, ended_utc=datetime.now(timezone.utc).isoformat(),
                    failed_batches=len(failures))
    h.dump(out / "progress.json", progress)
    summarize(plan, checksum, out, completed, failures, started, final_status)
    print(f"{name} complete: {progress['completed_rounds']}/{total_rounds} valid rounds, "
          f"{len(completed)} games", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: wave2_locked_runner.py wave2-primary|wave2-confirmation")
    run(sys.argv[1])
