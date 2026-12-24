"""Run the combined-02 human-default Defend arm on the full owner roster."""
import json
from pathlib import Path

import run_combined_human as runner

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "combat-coverage" / "combined-02"
COVERAGE = HERE.parent / "combat-coverage" / "combined-02-human"
MANIFEST = json.loads((COVERAGE / "plan.json").read_text(encoding="utf-8-sig"))
runner.BASE = BASE
runner.COVERAGE = COVERAGE
runner.PLAN_DIR = HERE / "combined-02-human-team-plan"
runner.OUT = HERE / "combined-02-human-seed-880602"
runner.SEED = 880602
runner.INPUT_HASHES = MANIFEST["data"]
runner.BASE_TEAMS_SHA = MANIFEST["control_source"]
runner.CASE_COUNT = int(MANIFEST["cases"])
runner.UNIT_COUNT = int(MANIFEST["units"])


if __name__ == "__main__":
    runner.main()
