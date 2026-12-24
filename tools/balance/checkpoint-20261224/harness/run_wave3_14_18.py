"""Run the five prepacked Wave 3 stock batches sequentially with fail-closed receipts."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
QUEUE = h.load(HERE / "wave3-14-18-queue-preflight.json")
PROGRESS = HERE / "wave3-14-18-progress.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def main():
    h.require(QUEUE["status"] == "prepacked serial stock queue; not launched", "Wave 3 queue receipt is not launch-ready")
    h.require(not PROGRESS.exists(), "Wave 3 14-18 run receipt already exists")
    entries = []
    for name, meta in sorted(QUEUE["packs"].items()):
        seed = int(meta["seed"])
        out = HERE / f"{name}-seed-{seed}"
        plan_dir = HERE / f"{name}-mixed-plan"
        plan, plan_sha = h.read_plan(plan_dir)
        h.require(plan_sha == meta["packed_plan_sha256"], f"{name}: frozen plan changed")
        h.require(len(plan["batches"]) == 1 and len(plan["batches"][0]["records"]) == 144,
                  f"{name}: unexpected serial plan size")
        h.require(not out.exists(), f"{name}: output already exists; refusing overwrite")
    h.dump(PROGRESS, dict(status="running", started_utc=utc_now(), completed=[], total_packs=5,
        queue_preflight=str(HERE / "wave3-14-18-queue-preflight.json")))

    for name, meta in sorted(QUEUE["packs"].items()):
        seed = int(meta["seed"])
        out = HERE / f"{name}-seed-{seed}"
        plan_dir = HERE / f"{name}-mixed-plan"
        started = utc_now()
        timer = time.monotonic()
        proc = subprocess.run([sys.executable, str(HERE / "run_wave3_native.py"),
            plan_dir.name, "--seed", str(seed), "--out", out.name,
            "--runtime", str(HERE / "lean-baseline"), "--rules-hash", "d9bca9e2fa09800d"],
            cwd=HERE, check=False)
        wall_seconds = round(time.monotonic() - timer, 2)
        if proc.returncode != 0:
            h.dump(PROGRESS, dict(status="stopped_on_failure", updated_utc=utc_now(),
                failed=dict(pack=name, seed=seed, exit_code=proc.returncode), completed=entries,
                total_packs=5, queue_preflight=str(HERE / "wave3-14-18-queue-preflight.json")))
            raise SystemExit(proc.returncode)
        receipt = h.load(out / "receipt.json")
        setup = h.load(out / "setup.json")
        stance = h.load(out / "stance-validation.json")
        rows = h.load(out / "actor_receipts.json")
        h.require(receipt["status"] == "ok" and receipt["exit_code"] == 0 and len(rows) == 144,
                  f"{name}: post-run receipt invalid")
        h.require(setup["plan_sha256"] == meta["packed_plan_sha256"] and setup["seed"] == seed and
                  setup["rules_hash"] == "d9bca9e2fa09800d", f"{name}: post-run fingerprint mismatch")
        h.require(stance["status"] == "verified" and stance["plan_sha256"] == meta["packed_plan_sha256"] and
                  stance["seed"] == seed and stance["end_state_samples"] == 288,
                  f"{name}: stance/end-state receipts incomplete")
        entry = dict(pack=name, seed=seed, started_utc=started, ended_utc=receipt["ended_utc"],
            wall_seconds=wall_seconds, active_seconds=receipt["active_seconds"], rounds=len(rows),
            subjects=meta["subjects"], plan_sha256=meta["packed_plan_sha256"],
            native_stance_unit_receipts=stance["native_applied_unit_receipts"],
            end_state_samples=stance["end_state_samples"], output=str(out))
        entries.append(entry)
        h.dump(PROGRESS, dict(status="running", updated_utc=utc_now(), completed=entries, total_packs=5,
            queue_preflight=str(HERE / "wave3-14-18-queue-preflight.json"), last=entry))
        print(f"{name} validated: 144 rounds, {entry['active_seconds']} active seconds", flush=True)

    h.dump(PROGRESS, dict(status="complete", ended_utc=utc_now(), completed=entries, total_packs=5,
        total_rounds=sum(row["rounds"] for row in entries), total_active_seconds=round(
            sum(row["active_seconds"] for row in entries), 2),
        queue_preflight=str(HERE / "wave3-14-18-queue-preflight.json")))


if __name__ == "__main__":
    main()
