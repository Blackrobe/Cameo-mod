"""Verify exact combined-04 Lua render and per-actor stance policy offline."""
import hashlib
from pathlib import Path

import arena_batch as h
import run_combined04
import run_combined04_human

HERE = Path(__file__).resolve().parent
OUT = HERE / "combined-04-render-preflight.json"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main():
    h.require(not OUT.exists(), "Combined-04 render report already exists")
    run_combined04.configure()
    field_plan, field_sha = h.read_plan(run_combined04.runner.PLAN_DIR)
    field_runner = run_combined04.runner
    field_records = field_plan["batches"][0]["records"]
    field_runner.PLAN_SHA = field_sha
    field_runner.RECORDS = field_records
    field_cases = [field_runner.fixture(record) for record in field_records]
    field_lua = field_runner.render(field_cases)
    h.require('local target_stance = "AttackAnything"' in field_lua and
              "local function desired_stance(actor_id)" in field_lua,
              "Field target stance or per-actor renderer did not render")
    h.require("CASES" not in field_lua and "STANCE_TARGET" not in field_lua,
              "Unexpanded field Lua placeholders")

    run_combined04_human.configure()
    human_runner = run_combined04_human.runner
    human_plan, human_sha = h.read_plan(human_runner.PLAN_DIR)
    human_records = human_plan["batches"][0]["records"]
    human_runner.PLAN_SHA = human_sha
    human_runner.RECORDS = human_records
    field_module = human_runner.field
    field_module.PLAN_SHA = human_sha
    field_module.RECORDS = human_records
    field_module.CAP = 1750
    field_module.APPLIED_STANCE = human_runner.human_stance_rules()
    human_cases = [field_module.fixture(record) for record in human_records]
    human_lua = human_runner.render(human_cases)
    expected_rule = 'local target_stance = {["default"]="Defend",["scrin_buzzers"]="AttackAnything"}'
    h.require(expected_rule in human_lua and "local function desired_stance(actor_id)" in human_lua,
              "Per-actor human stance rules did not render")
    h.require("CASES" not in human_lua and "STANCE_TARGET" not in human_lua,
              "Unexpanded human Lua placeholders")
    report = dict(status="verified offline Lua render", seed=880604, cap_ticks=1750,
        field_plan_sha256=field_sha, field_render_sha256=sha(field_lua), field_cases=len(field_records),
        human_plan_sha256=human_sha, human_render_sha256=sha(human_lua), human_cases=len(human_records),
        human_stance_rule={"default": "Defend", "scrin_buzzers": "AttackAnything"},
        template_runtime="same per-actor resolver; string target preserved for field AttackAnything")
    h.dump(OUT, report)
    print(f"combined-04 renders verified: {len(field_records)} field, {len(human_records)} human")


if __name__ == "__main__":
    main()
