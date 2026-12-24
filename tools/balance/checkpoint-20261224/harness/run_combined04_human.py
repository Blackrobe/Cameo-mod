"""Run the combined-04 16-case human-default control on the full owner roster."""
import json
from pathlib import Path

import run_combined_human as runner

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "combat-coverage" / "combined-04"
COVERAGE = HERE.parent / "combat-coverage" / "combined-04-human"
MANIFEST = json.loads((COVERAGE / "plan.json").read_text(encoding="utf-8-sig"))


def configure():
    runner.BASE = BASE
    runner.COVERAGE = COVERAGE
    runner.PLAN_DIR = HERE / "combined-04-human-team-plan"
    runner.OUT = HERE / "combined-04-human-seed-880604"
    runner.SEED = 880604
    runner.INPUT_HASHES = MANIFEST["data"]
    runner.BASE_TEAMS_SHA = MANIFEST["control_source"]
    runner.CASE_COUNT = int(MANIFEST["cases"])
    runner.UNIT_COUNT = int(MANIFEST["units"])
    runner.HUMAN_STANCE_BY_ACTOR = {"scrin_buzzers": "AttackAnything"}


if __name__ == "__main__":
    configure()
    runner.main()
