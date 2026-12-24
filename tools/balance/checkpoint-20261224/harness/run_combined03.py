"""Run the owner-locked combined-03 native field arm."""
import json
from pathlib import Path

import run_combined_teams as runner

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "combined-03"
ADAPTER = json.loads((COVERAGE / "adapter.json").read_text(encoding="utf-8-sig"))
runner.COVERAGE = COVERAGE
runner.PLAN_DIR = HERE / "combined-03-team-plan"
runner.OUT = HERE / "combined-03-field-seed-880603"
runner.SEED = 880603
runner.INPUT_HASHES = ADAPTER["files"]
runner.CASE_COUNT = int(ADAPTER["cases"])
runner.UNIT_COUNT = int(ADAPTER["actors"])


if __name__ == "__main__":
    runner.main()
