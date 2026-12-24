"""Preflight matched combined-05 field and human-default control plans."""
import hashlib
from pathlib import Path

import arena_batch as h
import run_combined05 as field
import run_combined05_human as human

HERE = Path(__file__).resolve().parent
FOREMAN = HERE.parent / "foreman" / "combined-human5-preflight.json"
OUT = HERE / "combined-05-plan-preflight.json"
FOREMAN_SHA = "d3dd7c424bb4"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    h.require(not OUT.exists(), "Combined-05 preflight already exists")
    foreman = h.load(FOREMAN)
    h.require(sha(FOREMAN).startswith(FOREMAN_SHA), "Foreman combined-05 control receipt changed")
    field.configure()
    field_plan, field_sha = field.runner.prepare_plan()
    h.require(len(field_plan["batches"]) == 1 and len(field_plan["batches"][0]["records"]) == 36,
              "Combined-05 field plan must contain 36 cases")
    human.configure()
    human_plan, human_sha, full_roster = human.runner.prepare_plan()
    h.require(len(human_plan["batches"]) == 1 and len(human_plan["batches"][0]["records"]) == 24,
              "Combined-05 human control must contain 24 cases")
    h.require(len(full_roster) == 36, "Human control must retain the complete owner roster")

    f = field_plan["batches"][0]["records"]
    g = human_plan["batches"][0]["records"]
    keys = ("package", "profile", "owner_a", "owner_b", "gap", "orientation", "cap_ticks",
            "hp_a", "hp_b", "spend_a", "spend_b", "a", "b")
    for index in range(24):
        a = f[index]["team_case"]
        b = g[index]["team_case"]
        h.require(all(a[key] == b[key] for key in keys), f"Human control differs at matched case {index + 1}")
    buzzers = sum(1 for r in g for side in ("a", "b") for u in r["team_case"][side]
                  if u["id"] == "scrin_buzzers")
    units = sum(len(r["team_case"][side]) for r in g for side in ("a", "b"))
    h.require(units == 300 and buzzers == 60 and units - buzzers == 240,
              f"Unexpected human stance roster: {buzzers} Buzzers / {units - buzzers} other units")
    h.require(all(r["team_case"]["cap_ticks"] == 1750 for r in f[:24]) and
              all(r["team_case"]["cap_ticks"] == 1750 for r in g), "Combined-05 cap changed")
    h.require(foreman["control"] == field.runner.INPUT_HASHES["teams.json"] and
              foreman["cases"] == 36 and foreman["human_stances"] == {"AttackAnything": 60, "Defend": 240},
              "Foreman combined-05 control differs from the active inputs")
    report = dict(status="verified combined-05 plans", seed=880605, cap_ticks=1750,
        field_plan_sha256=field_sha, field_cases=36, field_units=360,
        human_plan_sha256=human_sha, human_cases=24, human_units=units,
        human_full_roster_cases=len(full_roster), matched_cases=24,
        human_stance_by_actor={"default": "Defend", "scrin_buzzers": "AttackAnything"},
        stance_counts={"AttackAnything": buzzers, "Defend": units - buzzers},
        no_ore_or_tiberium="Foreman preflight and combined-05 scope confirm dry arena; each matched case retains its full owner set.",
        foreman_preflight_sha256=sha(FOREMAN))
    h.dump(OUT, report)
    print(f"combined-05 plans ready: field {field_sha}; human {human_sha}; 36/24 cases; seed 880605")


if __name__ == "__main__":
    main()
