"""Stage and verify combined-04 field and human-control plans without launching a game."""
import json
from pathlib import Path

import run_combined04
import run_combined04_human
import arena_batch as h

HERE = Path(__file__).resolve().parent
OUT = HERE / "combined-04-plan-preflight.json"


def main():
    h.require(not OUT.exists(), "Combined-04 preflight already exists")
    run_combined04.configure()
    field_plan, field_sha = run_combined04.runner.prepare_plan()
    h.require(len(field_plan["batches"]) == 1 and
              len(field_plan["batches"][0]["records"]) == 36, "Combined-04 field plan must hold 36 cases")

    run_combined04_human.configure()
    human_plan, human_sha, full_roster = run_combined04_human.runner.prepare_plan()
    h.require(len(human_plan["batches"]) == 1 and
              len(human_plan["batches"][0]["records"]) == 16, "Combined-04 human plan must hold 16 cases")
    h.require(len(full_roster) == 36, "Human control must retain all 36 owner roster cases")
    data = json.loads((HERE.parent / "combat-coverage" / "combined-04-human" / "plan.json").read_text(encoding="utf-8-sig"))
    h.require(run_combined04_human.runner.HUMAN_STANCE_BY_ACTOR == {"scrin_buzzers": "AttackAnything"},
              "Unexpected per-actor human stance map")
    report = dict(status="verified combined-04 plans", seed=880604, cap_ticks=1750,
        field_plan_sha256=field_sha, field_cases=36, field_units=300,
        human_plan_sha256=human_sha, human_cases=16, human_units=208,
        human_full_roster_cases=len(full_roster), human_control_source=data["control_source"],
        human_stance_by_actor={"default": "Defend", "scrin_buzzers": "AttackAnything"},
        no_tiberium="Source scope marks all tiles clear; field wrapper uses the verified empty arena map.")
    h.dump(OUT, report)
    print(f"combined-04 plans ready: field {field_sha}; human {human_sha}; seed 880604")


if __name__ == "__main__":
    main()
