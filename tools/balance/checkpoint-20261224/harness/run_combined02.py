"""Run the owner-locked 36-case combined-02 stock arm."""
import json
from pathlib import Path

import run_combined_teams as runner

HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "combat-coverage" / "combined-02"
ADAPTER = json.loads((COVERAGE / "adapter.json").read_text(encoding="utf-8-sig"))
runner.COVERAGE = COVERAGE
runner.PLAN_DIR = HERE / "combined-02-team-plan"
runner.OUT = HERE / "combined-02-field-seed-880602"
runner.SEED = 880602
runner.INPUT_HASHES = ADAPTER["files"]
runner.CASE_COUNT = int(ADAPTER["cases"])
runner.UNIT_COUNT = int(ADAPTER["actors"])


if __name__ == "__main__":
    runner.main()
