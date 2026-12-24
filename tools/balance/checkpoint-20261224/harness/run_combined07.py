"""Run the combined-07 stock-only co-deployment field probe."""
import json
from pathlib import Path

import arena_batch as h
import run_combined_teams as runner

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "combined-07"


def configure():
    adapter = h.load(COVERAGE / "adapter.json")
    runner.COVERAGE = COVERAGE
    runner.PLAN_DIR = HERE / "combined-07-team-plan"
    runner.OUT = HERE / "combined-07-field-seed-880607"
    runner.SEED = 880607
    runner.INPUT_HASHES = adapter["files"]
    runner.CASE_COUNT = int(adapter["cases"])
    runner.UNIT_COUNT = int(adapter["actors"])
    runner.RUNTIME_DIR = HERE / "lean-baseline"
    runner.EXPECTED_RULES_HASH = "d9bca9e2fa09800d"
    runner.EXPECTED_DLL_HASH = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
    runner.APPLIED_STANCE = "AttackAnything"


if __name__ == "__main__":
    configure()
    runner.main()
