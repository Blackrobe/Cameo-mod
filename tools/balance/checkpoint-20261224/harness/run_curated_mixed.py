"""Run one frozen owner-locked mixed plan batch and retain its provenance."""
import argparse
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="Frozen plan directory name under this harness")
    parser.add_argument("--batch", type=int, default=0)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dev", type=Path)
    args = parser.parse_args()

    locked.configure()
    plan_dir = (HERE / args.plan).resolve()
    plan, checksum = h.read_plan(plan_dir)
    h.require(0 <= args.batch < len(plan["batches"]), "Batch index is outside the frozen plan")
    out = args.out.resolve()
    h.require(not out.exists(), f"Output exists; refusing to overwrite: {out}")
    h.arena.DEV = (args.dev or locked.DEV).resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.dump(out.with_name(out.name + ".provenance.json"), dict(
        plan_dir=str(plan_dir), plan_sha256=checksum, batch=args.batch,
        seed=args.seed, runtime=str(h.arena.DEV), rules_hash=rules_hash, dll_hash=dll_hash,
        execution="one headless mixed-owner serial game; faction locks and per-round owner receipts"))
    h.run(SimpleNamespace(plan=plan_dir, batch=args.batch, seed=args.seed, out=out, rooms=1))
    receipt = h.load(out / "receipt.json")
    print(f"validated {len(plan['batches'][args.batch]['records'])} rounds; "
          f"{receipt['active_seconds']} active seconds; output {out}")


if __name__ == "__main__":
    main()
