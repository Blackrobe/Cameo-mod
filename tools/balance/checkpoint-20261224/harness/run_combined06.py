"""Run and validate the approved combined-06 mixed-team field treatment."""
import json
from pathlib import Path

import arena_batch as h
import run_combined_teams as runner

HERE = Path(__file__).resolve().parent


def configure():
    stage = h.load(HERE / "combined-06-stage.json")
    runner.COVERAGE = Path(stage["input_snapshot"])
    runner.PLAN_DIR = HERE / "combined-06-team-plan"
    runner.OUT = HERE / "combined-06-field-seed-880606"
    runner.SEED = 880606
    runner.CASE_COUNT = 16
    runner.UNIT_COUNT = 224
    runner.INPUT_HASHES = stage["input_hashes"]
    runner.RUNTIME_DIR = Path(stage["runtime"]["runtime"])
    runner.EXPECTED_RULES_HASH = stage["runtime"]["rules_hash"]
    runner.EXPECTED_DLL_HASH = stage["runtime"]["dll_hash"]
    runner.APPLIED_STANCE = "AttackAnything"


if __name__ == "__main__":
    configure()
    runner.main()
