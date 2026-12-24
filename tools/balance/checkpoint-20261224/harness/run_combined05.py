"""Run the approved combined-05 co-deployed field probe on frozen stock."""
import json
from pathlib import Path

import run_combined_teams as runner

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "combined-05"
ADAPTER = json.loads((COVERAGE / "adapter.json").read_text(encoding="utf-8-sig"))


def configure():
    runner.COVERAGE = COVERAGE
    runner.PLAN_DIR = HERE / "combined-05-team-plan"
    runner.OUT = HERE / "combined-05-field-seed-880605"
    runner.SEED = 880605
    runner.INPUT_HASHES = ADAPTER["files"]
    runner.CASE_COUNT = int(ADAPTER["cases"])
    runner.UNIT_COUNT = int(ADAPTER["actors"])
    runner.APPLIED_STANCE = "AttackAnything"


if __name__ == "__main__":
    configure()
    runner.main()
