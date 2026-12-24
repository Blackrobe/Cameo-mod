"""Freeze available ledger-supported nav/nav peer cases for lead selection."""
import csv
import json
from collections import Counter
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
ACTORS = HERE / "actors-d3b167a46a47.csv"
OUT = HERE / "naval-profile.csv"
SUMMARY = HERE / "naval-profile-preflight.json"
BUDGET = 3000
ATTACK_FLAGS = {"AttackFrontal", "AttackTurreted", "AttackMultiTurreted", "AttackFollow", "AttackBomber"}
WATCH_FLAGS = {"CarrierMaster", "Cargo", "Subterranean", "RevealsShroud", "Cloak", "AutoTarget", "Suicide"}


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def joined(values):
    return "|".join(values)


def actor_flags(row, names):
    traits = set(h.items(row.get("traits")))
    return sorted(traits & names)


def main():
    h.require(not OUT.exists() and not SUMMARY.exists(), "Naval profile exists; refusing overwrite")
    actors = h.read_actors(ACTORS)
    naval = {key for key, row in actors.items()
             if row.get("arena", "").strip().lower() == "naval" and
             row.get("kind", "").strip().lower() == "nav" and
             row.get("class", "").strip().lower() == "combat" and h.price(row) > 0 and
             bool(h.items(row.get("factions")))}
    fields = [
        "actor_id", "opponent", "role", "selection_status", "subject_factions", "opponent_factions",
        "subject_acquisition", "opponent_acquisition", "subject_build_limit_source", "opponent_build_limit_source",
        "subject_planner_count_cap", "opponent_planner_count_cap", "subject_cost", "opponent_cost",
        "subject_count", "opponent_count", "subject_spend", "opponent_spend", "spend_gap_pct",
        "subject_surface", "opponent_surface", "surface_static_basis", "subject_attack", "opponent_attack",
        "subject_attack_traits", "opponent_attack_traits", "subject_mobile", "opponent_mobile",
        "subject_auto_target", "opponent_auto_target", "subject_movement_order", "opponent_movement_order",
        "exposure", "watch", "subject_source", "opponent_source"
    ]
    rows = []
    uncovered = []
    role_count = Counter()
    for actor_id in sorted(naval):
        subject = actors[actor_id]
        candidates = []
        for opponent in h.items(subject.get("peers")):
            if opponent not in naval or opponent == actor_id:
                continue
            other = actors[opponent]
            counts = h.sizes(h.price(subject), h.price(other), BUDGET, h.cap(subject), h.cap(other))
            if counts is None or h.price(subject) <= 0 or h.price(other) <= 0:
                continue
            n, m = counts
            a_spend, b_spend = n * h.price(subject), m * h.price(other)
            gap = round(abs(a_spend - b_spend) * 100 / min(a_spend, b_spend), 3)
            candidates.append((gap, abs(h.price(subject) - h.price(other)), opponent, n, m, a_spend, b_spend))
        if not candidates:
            uncovered.append(actor_id)
            continue
        for gap, _, opponent, n, m, a_spend, b_spend in sorted(candidates):
            other = actors[opponent]
            subject_traits, opponent_traits = set(h.items(subject.get("traits"))), set(h.items(other.get("traits")))
            subject_watch, opponent_watch = actor_flags(subject, WATCH_FLAGS), actor_flags(other, WATCH_FLAGS)
            watches = []
            for side, job, flags in (("subject", subject.get("job", ""), subject_watch),
                                     ("opponent", other.get("job", ""), opponent_watch)):
                marker = f"{side}:{job}" if job in {"carrier", "suicide"} else ""
                if marker:
                    watches.append(marker)
                watches.extend(f"{side}:{x}" for x in flags if x in {"CarrierMaster", "Cargo", "Subterranean", "Suicide"})
            rows.append(dict(actor_id=actor_id, opponent=opponent, role="peer",
                selection_status="available_peer_only_diagnostic",
                subject_factions=joined(h.items(subject.get("factions"))),
                opponent_factions=joined(h.items(other.get("factions"))),
                subject_acquisition=subject.get("acquisition", ""), opponent_acquisition=other.get("acquisition", ""),
                subject_build_limit_source=subject.get("build_limit", "") or "unset_in_actor_ledger",
                opponent_build_limit_source=other.get("build_limit", "") or "unset_in_actor_ledger",
                subject_planner_count_cap=h.cap(subject), opponent_planner_count_cap=h.cap(other),
                subject_cost=h.price(subject), opponent_cost=h.price(other), subject_count=n, opponent_count=m,
                subject_spend=a_spend, opponent_spend=b_spend, spend_gap_pct=gap,
                subject_surface="water", opponent_surface="water",
                surface_static_basis="actor ledger arena=naval and kind=nav; native water map pending field receipt",
                subject_attack=subject.get("attack", ""), opponent_attack=other.get("attack", ""),
                subject_attack_traits=joined(actor_flags(subject, ATTACK_FLAGS)),
                opponent_attack_traits=joined(actor_flags(other, ATTACK_FLAGS)),
                subject_mobile="Mobile" in subject_traits, opponent_mobile="Mobile" in opponent_traits,
                subject_auto_target="AutoTarget" in subject_traits, opponent_auto_target="AutoTarget" in opponent_traits,
                subject_movement_order="AttackMove (native harness)", opponent_movement_order="AttackMove (native harness)",
                exposure="peer-only; water exposure, acquisition and first contact unmeasured",
                watch=joined(sorted(set(watches))) or "none_static_detected; surface/state still unverified",
                subject_source=subject.get("source", ""), opponent_source=other.get("source", "")))
            role_count["peer"] += 1
    h.require(rows and len({r["actor_id"] for r in rows}) + len(uncovered) == len(naval),
              "Naval profile lost a ledger actor")
    with OUT.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(status="available same-domain naval peer inventory; not field evidence",
        actor_ledger_sha256=h.sha(ACTORS) if hasattr(h, "sha") else None,
        candidates=len(rows), naval_combat_actors=len(naval), covered_subjects=len({r["actor_id"] for r in rows}),
        unpaired_subjects=uncovered, role_counts=dict(role_count), spend_budget=BUDGET,
        explicit_role_limitation="All entries are curated peers. They do not validate intended targets, counters, acquisition, carrier deployment, submarine surfacing or naval role effectiveness.",
        output=str(OUT))
    h.dump(SUMMARY, summary)
    print(f"Naval profile ready: {summary['covered_subjects']}/{len(naval)} subjects, {len(rows)} peer cases; no field claims")


if __name__ == "__main__":
    main()
