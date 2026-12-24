"""Run the independent remainder of a stopped grouped Wave2 primary set."""
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import sys
import time
import mixed_locked_runner as mixed
import arena_batch as h

HERE = Path(__file__).resolve().parent


def run(first=4, stop=12):
    name = "wave2-primary"
    mixed.configure()
    plan_dir = HERE / f"{name}-mixed-plan"
    plan, checksum = h.read_plan(plan_dir)
    out = HERE / f"{name}-mixed-continuation"
    h.require(not out.exists(), "Continuation output already exists")
    h.require(0 <= first < stop <= len(plan["batches"]), "Invalid continuation interval")
    out.mkdir()
    started = datetime.now(timezone.utc).isoformat()
    failures, completed = [], []
    h.dump(out / "provenance.json", dict(plan_sha256=checksum, first_batch=first, stop_batch=stop,
        seed_base=876000, rules_hash=h.checked_fingerprint()[0], dll_hash=h.checked_fingerprint()[1],
        runtime=str(mixed.DEV), execution="owner-locked serial cases; independent games"))
    h.dump(out / "progress.json", dict(status="running", plan_sha256=checksum, started_utc=started,
        first_batch=first, stop_batch=stop, completed_batches=0, total_batches=stop-first,
        completed_rounds=0, total_rounds=sum(len(plan["batches"][i]["records"]) for i in range(first, stop))))
    for index in range(first, stop):
        batch=plan["batches"][index]
        seed=876000+index
        leaf_name=f"batch-{index:04d}-seed-{seed}"
        start=time.monotonic()
        try:
            h.run(SimpleNamespace(plan=plan_dir,batch=index,seed=seed,out=out/leaf_name,rooms=1))
        except (ValueError,OSError,KeyError,IndexError) as exc:
            failure=dict(batch=index,seed=seed,leaf=leaf_name,error=str(exc))
            failures.append(failure);h.dump(out/'failures.json',failures)
            progress=dict(status="running_with_failures",plan_sha256=checksum,started_utc=started,
                updated_utc=datetime.now(timezone.utc).isoformat(),first_batch=first,stop_batch=stop,
                completed_batches=len(completed),total_batches=stop-first,
                completed_rounds=sum(x['rounds'] for x in completed),
                total_rounds=sum(len(plan['batches'][i]['records']) for i in range(first,stop)),
                completed=completed,failures=failures)
            h.dump(out/'progress.json',progress)
            mixed.summarize_mixed(name,plan,checksum,out,completed,started,"running_with_failures",failures)
            print(f"primary continuation failed batch {index}: {exc}",flush=True)
            continue
        elapsed=round(time.monotonic()-start,2)
        receipt=h.load(out/leaf_name/'receipt.json')
        entry=dict(batch=index,seed=seed,leaf=leaf_name,seconds=elapsed,
            active_seconds=receipt['active_seconds'],rounds=len(batch['records']),
            subjects=sorted({r['actor_id'] for r in batch['records']}))
        completed.append(entry)
        progress=dict(status="running",plan_sha256=checksum,started_utc=started,
            updated_utc=datetime.now(timezone.utc).isoformat(),first_batch=first,stop_batch=stop,
            completed_batches=len(completed),total_batches=stop-first,
            completed_rounds=sum(x['rounds'] for x in completed),
            total_rounds=sum(len(plan['batches'][i]['records']) for i in range(first,stop)),
            completed=completed,failures=failures,last=entry)
        h.dump(out/'progress.json',progress)
        mixed.summarize_mixed(name,plan,checksum,out,completed,started,"running",failures)
        print(f"primary continuation batch {index}/{stop-1}: {entry['rounds']} rounds, {elapsed}s",flush=True)
    status="complete" if not failures else "complete_with_failures"
    h.dump(out/'progress.json',dict(status=status,plan_sha256=checksum,started_utc=started,
        ended_utc=datetime.now(timezone.utc).isoformat(),first_batch=first,stop_batch=stop,
        completed_batches=len(completed),total_batches=stop-first,
        completed_rounds=sum(x['rounds'] for x in completed),
        total_rounds=sum(len(plan['batches'][i]['records']) for i in range(first,stop)),
        completed=completed,failures=failures))
    mixed.summarize_mixed(name,plan,checksum,out,completed,started,status,failures)


if __name__ == "__main__":
    run()
