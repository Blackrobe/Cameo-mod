"""Freeze the lead-owned calibration pair list into a locked mixed-owner plan."""
from pathlib import Path
from types import SimpleNamespace
import csv
import sys

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
COVERAGE_ROOT = HERE.parent / "combat-coverage"


def main(name):
    h.require(name in {"calibration-01", "calibration-02", "corrino-01", "td-scout-01"},
              f"Unsupported curated plan: {name}")
    locked.configure()
    coverage = COVERAGE_ROOT / name
    source = HERE / f"{name}-source-plan"
    packed = HERE / f"{name}-mixed-plan"
    h.plan(SimpleNamespace(
        actors=HERE / "actors-d3b167a46a47.csv",
        ids=None,
        ids_file=coverage / "ids.txt",
        pairs=coverage / "pairs.csv",
        exclude_runs=None,
        roles=["intended", "counter", "peer"],
        budget=3000,
        no_controls=True,
        out=source,
    ))
    with (coverage / "pairs.csv").open(encoding="utf-8-sig", newline="") as source_pairs:
        requested_pairs = list(csv.DictReader(source_pairs))
    source_plan, _ = h.read_plan(source)
    h.require(not source_plan["skipped"], f"Curated rows were skipped: {source_plan['skipped']}")
    m.mixed_plan(source, packed)
    plan, checksum = h.read_plan(packed)
    records = [r for batch in plan["batches"] for r in batch["records"]]
    expected_rounds = 4 * len(requested_pairs)
    h.require(len(records) == expected_rounds,
              f"Expected {expected_rounds} curated rounds, got {len(records)}")
    h.require(all(r["gap"] in (4, 12) and r["orientation"] in (-1, 1) for r in records),
              "Calibration controls are incomplete")
    h.require(all("owner_factions" in r and len(r["owner_factions"]) == 2 for r in records),
              "Mixed owner assignments missing")
    print(f"frozen {len(requested_pairs)} pairs / {len(records)} rounds in "
          f"{len(plan['batches'])} games; plan {checksum}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else "calibration-01")
