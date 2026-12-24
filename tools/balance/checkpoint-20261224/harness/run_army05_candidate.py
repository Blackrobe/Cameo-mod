"""Run the approved Army-05 candidate against the exact Army-03 baseline receipt."""
from pathlib import Path

import arena_batch as h
import run_army04_pair as runner

HERE = Path(__file__).resolve().parent


def main():
    baseline = (HERE / "army-04-baseline-mixed-plan-v2", HERE / "army-04-army03-dev",
                HERE / "army-04-baseline-seed-880516", "72cbee2a1549d190", 36000)
    candidate = (HERE / "army-04-baseline-mixed-plan-v2", HERE / "army-05-candidate-dev",
                 HERE / "army-05-candidate-seed-880516", "c8dda17e2d555f84", 36000)
    runner.ARMS = {"baseline": baseline, "candidate": candidate}
    runner.RUN_NAME = "Army-03/05"
    runner.COMPARISON_OUT = HERE / "army-05-comparison.json"
    runner.TREATMENT = ("Army-05 hostile-infantry weapon falloff; Army-03 36k HP and $560 cost held. "
                        "Bazooka text retained as the approved integrated parent.")
    plan, plan_sha = h.read_plan(baseline[0])
    h.require(plan_sha == "750503565a866f6278fc973194452658d1df3ad3b046cb5b279731976e8108b7",
              "Army-05 comparison plan changed")
    h.require(plan_sha == h.read_plan(candidate[0])[1], "Army-05 plans are not the same bytes")
    h.require(not candidate[2].exists(), "Army-05 candidate output already exists")
    runner.main()


if __name__ == "__main__":
    main()
