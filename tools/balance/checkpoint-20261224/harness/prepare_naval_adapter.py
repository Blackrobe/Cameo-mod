"""Prepare the lead-selected naval surface packets with explicit nav/nav water fixtures."""
import csv
import hashlib
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COVERAGE = ROOT / "combat-coverage"
ACTORS_PATH = HERE / "actors-d3b167a46a47.csv"
PACKETS = ("naval-01", "naval-02")
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
RULES = "d9bca9e2fa09800d"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_write(path, fields, data):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)


def flags(actor):
    return set(h.items(actor.get("traits")))


def make_profile(actors, selected, all_nav_subjects):
    profile_path = HERE / "naval-profile.csv"
    preflight_path = HERE / "naval-profile-preflight.json"
    h.require(not profile_path.exists() and not preflight_path.exists(), "Naval profile already exists")
    fields = ["actor_id", "opponent", "role", "selection_status", "selection_source", "category",
        "subject_factions", "opponent_factions", "subject_acquisition", "opponent_acquisition",
        "subject_build_limit_source", "opponent_build_limit_source", "subject_planner_count_cap",
        "opponent_planner_count_cap", "subject_cost", "opponent_cost", "subject_count", "opponent_count",
        "subject_spend", "opponent_spend", "spend_gap_pct", "subject_surface", "opponent_surface",
        "surface_static_basis", "subject_attack_mode", "opponent_attack_mode", "subject_attack_traits",
        "opponent_attack_traits", "subject_mobile", "opponent_mobile", "subject_auto_target",
        "opponent_auto_target", "movement_order", "exposure", "watch", "subject_hit", "opponent_hit",
        "subject_source", "opponent_source"]
    candidates = {}
    for actor_id in sorted(all_nav_subjects):
        subject = actors[actor_id]
        for opponent in h.items(subject.get("peers")):
            if opponent not in all_nav_subjects or opponent == actor_id:
                continue
            other = actors[opponent]
            counts = h.sizes(h.price(subject), h.price(other), 3000, h.cap(subject), h.cap(other))
            if counts is None:
                continue
            n, k = counts
            a_spend, b_spend = n * h.price(subject), k * h.price(other)
            gap = round(abs(a_spend - b_spend) * 100 / min(a_spend, b_spend), 3)
            candidates[(actor_id, opponent, "peer")] = dict(actor_id=actor_id, opponent=opponent, role="peer",
                selection_status="available_peer_only_diagnostic", selection_source="actor ledger peer field",
                category="peer", subject_count=n, opponent_count=k, subject_spend=a_spend,
                opponent_spend=b_spend, spend_gap_pct=gap, subject_hit="", opponent_hit="")

    for packet, pair_rows in selected.items():
        matchups = {(r["actor_id"], r["opponent"]): r for r in rows(COVERAGE / packet / "matchup.csv")}
        for pair in pair_rows:
            key = (pair["actor_id"], pair["opponent"], pair["role"])
            subject, other = actors[pair["actor_id"]], actors[pair["opponent"]]
            matchup = matchups[(pair["actor_id"], pair["opponent"])]
            sp = set(h.items(subject.get("weapons")))
            op = set(h.items(other.get("weapons")))
            hit_a, hit_b = pair.get("subject_hit", ""), pair.get("opponent_hit", "")
            h.require(hit_a in sp and hit_b in op,
                      f"{packet}: source attack weapon does not match actor ledger: {key}/{hit_a}/{hit_b}")
            candidates[key] = dict(actor_id=key[0], opponent=key[1], role=key[2],
                selection_status=f"lead-selected-{packet}", selection_source=packet,
                category=pair.get("category", ""), subject_count=int(pair["subject_count"]),
                opponent_count=int(pair["opponent_count"]), subject_spend=int(pair["subject_spend"]),
                opponent_spend=int(pair["opponent_spend"]), spend_gap_pct=float(pair["gap_pct"]),
                subject_hit=hit_a, opponent_hit=hit_b,
                actor_gate=matchup["actor_gate"], opponent_gate=matchup["opponent_gate"])

    output = []
    watch_flags = {"CarrierMaster", "Cargo", "Subterranean", "Cloak", "Suicide"}
    attack_flags = {"AttackFrontal", "AttackTurreted", "AttackMultiTurreted", "AttackFollow", "AttackBomber"}
    for key, base in sorted(candidates.items()):
        subject, other = actors[key[0]], actors[key[1]]
        ta, tb = flags(subject), flags(other)
        watch = []
        for side, actor, traits in (("subject", subject, ta), ("opponent", other, tb)):
            job = actor.get("job", "")
            if job in {"carrier", "submarine", "suicide"}:
                watch.append(f"{side}:{job}")
            watch.extend(f"{side}:{name}" for name in sorted(traits & watch_flags))
        output.append(dict(**base,
            subject_factions="|".join(h.items(subject.get("factions"))),
            opponent_factions="|".join(h.items(other.get("factions"))),
            subject_acquisition=subject.get("acquisition", ""), opponent_acquisition=other.get("acquisition", ""),
            subject_build_limit_source=subject.get("build_limit", "") or "unset_in_actor_ledger",
            opponent_build_limit_source=other.get("build_limit", "") or "unset_in_actor_ledger",
            subject_planner_count_cap=h.cap(subject), opponent_planner_count_cap=h.cap(other),
            subject_cost=h.price(subject), opponent_cost=h.price(other),
            subject_surface="water", opponent_surface="water",
            surface_static_basis="ledger arena=naval plus kind=nav; all-water fixture used; field surface pending",
            subject_attack_mode=subject.get("attack", ""), opponent_attack_mode=other.get("attack", ""),
            subject_attack_traits="|".join(sorted(ta & attack_flags)),
            opponent_attack_traits="|".join(sorted(tb & attack_flags)),
            subject_mobile="Mobile" in ta, opponent_mobile="Mobile" in tb,
            subject_auto_target="AutoTarget" in ta, opponent_auto_target="AutoTarget" in tb,
            movement_order="AttackMove both sides; no carrier cargo spawned",
            exposure="unmeasured; peer-only rows are not role evidence",
            watch="|".join(sorted(set(watch))) or "no carrier/sub/suicide trait; first contact and movement still pending",
            subject_source=subject.get("source", ""), opponent_source=other.get("source", "")))
    csv_write(profile_path, fields, output)
    pre = dict(status="lead-selected naval profile; metadata only, not field evidence",
        actor_ledger_sha256=sha(ACTORS_PATH), candidates=len(output), selected_cases=sum(len(x) for x in selected.values()),
        lead_packets={name: len(data) for name, data in selected.items()},
        covered_naval_subjects=len({r["actor_id"] for r in output}), output_sha256=sha(profile_path),
        explicit_limits="build_limit_source preserves the ledger value; planner count cap is shown separately and is not a game production-limit claim",
        watch_scope="Carrier cargo, sub surfacing, suicide death effects, acquisition and surface legality remain unproven by this profile.")
    h.dump(preflight_path, pre)
    return str(profile_path), sha(profile_path), len(output)


def build_packet(name, actors, ledger):
    source = COVERAGE / name
    pair_path, stance_path, ids_path, matchup_path = (source / x for x in
        ("pairs.csv", "stances.csv", "ids.txt", "matchup.csv"))
    source_rows, stance_rows, match_rows = rows(pair_path), rows(stance_path), rows(matchup_path)
    ids = [x.strip().lower() for x in ids_path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    h.require(len(source_rows) == len(stance_rows) == len(match_rows) == 36 and len(ids) == len(set(ids)),
              f"{name}: expected 36 pairs, stance and matchup rows")
    pair_keys = {(r["actor_id"], r["opponent"], r["role"]) for r in source_rows}
    stance_map = {(r["actor_id"], r["opponent"], r["role"]): r for r in stance_rows}
    h.require(pair_keys == set(stance_map) and
              {(r["actor_id"], r["opponent"]) for r in source_rows} ==
              {(r["actor_id"], r["opponent"]) for r in match_rows}, f"{name}: input keys differ")
    h.require(set(ids) == {r["actor_id"] for r in source_rows}, f"{name}: IDs and pair subjects differ")
    for row in source_rows:
        a, b = ledger[row["actor_id"]], ledger[row["opponent"]]
        h.require(a["arena"] == b["arena"] == "naval" and a["kind"] == b["kind"] == "nav" and
                  a["class"] == b["class"] == "combat", f"{name}: non-nav case {row['actor_id']} vs {row['opponent']}")
        h.require(stance_map[(row["actor_id"], row["opponent"], row["role"])]["subject_stance"] ==
                  stance_map[(row["actor_id"], row["opponent"], row["role"])]["opponent_stance"] == "AttackAnything" and
                  stance_map[(row["actor_id"], row["opponent"], row["role"])]["case"] == "both_ai",
                  f"{name}: non-native stance")
        n, k = int(row["subject_count"]), int(row["opponent_count"])
        h.require(1 <= n <= h.cap(a) and 1 <= k <= h.cap(b) and
                  n * h.price(a) == int(row["subject_spend"]) and k * h.price(b) == int(row["opponent_spend"]) and
                  abs(n*h.price(a)-k*h.price(b))*20 <= min(n*h.price(a),k*h.price(b)),
                  f"{name}: cost, cap or comparable spend mismatch: {row['actor_id']} vs {row['opponent']}")
    actors_copy = HERE / f"{name}-actors-v1.csv"
    h.require(not actors_copy.exists(), f"{name}: private actor input already exists")
    all_rows = rows(ACTORS_PATH)
    for actor in all_rows:
        if actor["actor_id"] in ids or any(actor["actor_id"] == row["opponent"] for row in source_rows):
            h.require(actor["arena"] == "naval" and actor["kind"] == "nav", f"{name}: unexpected actor surface")
            # Keep every field; permit only this adapter's explicit nav/nav surface route through the planner.
            actor["arena"] = "direct"
    with ACTORS_PATH.open(encoding="utf-8-sig", newline="") as f:
        fields = next(csv.reader(f))
    csv_write(actors_copy, fields, all_rows)
    source_plan = HERE / f"{name}-source-plan-v1"
    packed_plan = HERE / f"{name}-water-plan-v1"
    h.require(not source_plan.exists() and not packed_plan.exists(), f"{name}: plan output already exists")
    locked.configure()
    h.plan(SimpleNamespace(actors=actors_copy, ids=None, ids_file=ids_path, pairs=pair_path,
        exclude_runs=None, roles=["intended", "counter", "peer"], budget=3000,
        no_controls=True, out=source_plan))
    plan, source_sha = h.read_plan(source_plan)
    h.require(not plan["skipped"], f"{name}: planner skipped curated cases: {plan['skipped']}")
    h.require(all(batch["terrain"] == "water" for batch in plan["batches"]), f"{name}: non-water source batch")
    seen = set()
    for batch in plan["batches"]:
        for record in batch["records"]:
            key = (record["actor_id"], record["opponent"], record["role"])
            h.require(key in stance_map, f"{name}: unpaired generated record {key}")
            stance = stance_map[key]
            record["subject_stance"] = stance["subject_stance"]
            record["opponent_stance"] = stance["opponent_stance"]
            record["stance_case"] = stance["case"]
            h.require(record["kind"] == record["enemy_kind"] == "nav", f"{name}: not explicit nav/nav")
            seen.add(key)
    h.require(seen == pair_keys, f"{name}: lost curated pairs")
    plan["sha256"] = h.digest(plan)
    h.dump(source_plan / "plan.json", plan)

    all_records = [r for batch in plan["batches"] for r in batch["records"]]
    owners_a = sorted({batch["factions"][0] for batch in plan["batches"]})
    owners_b = sorted({batch["factions"][1] for batch in plan["batches"]})
    h.require(len(all_records) == 144 and len(owners_a) <= 24 and len(owners_b) <= 24,
              f"{name}: packed game exceeds the owner map or 144-round cap")
    groups = []
    for batch in plan["batches"]:
        for i in range(0, len(batch["records"]), 4):
            group = batch["records"][i:i+4]
            h.require(len(group) == 4 and [r["orientation"] for r in group] == [1, -1, 1, -1] and
                      [r["gap"] for r in group] == [4, 4, 12, 12], f"{name}: four-start control changed")
            groups.append((batch["factions"], group))
    packed_batch = dict(index=0, factions=["scrin", "scrin"], terrain="water", room_safe=False,
        mixed=True, records=[dict(r, owner_factions=fs) for fs, group in groups for r in group])
    packed = dict(version=1, budget=plan["budget"], source_sha256=source_sha, skipped=[], batches=[packed_batch])
    packed["sha256"] = h.digest(packed)
    packed_plan.mkdir()
    h.dump(packed_plan / "plan.json", packed)
    checksum = packed["sha256"]

    preflight_path = HERE / f"{name}-preflight-v1.json"
    h.require(not preflight_path.exists(), f"{name}: preflight output already exists")
    special = sorted({r["actor_id"] for r in source_rows} | {r["opponent"] for r in source_rows})
    watch = sorted({f"{x}:{ledger[x]['job']}" for x in special if ledger[x]["job"] in
                    {"carrier", "submarine", "suicide"}})
    h.require(not watch, f"{name}: carrier/sub/suicide entered surface-only packet: {watch}")
    summary = dict(status="verified explicit nav/nav all-water plan; not field evidence", name=name,
        baseline_rules=RULES, dll_hash=DLL, pairs=len(pair_keys), rounds=len(all_records),
        role_counts=dict(Counter(r["role"] for r in source_rows)), subject_ids=sorted({r["actor_id"] for r in source_rows}),
        actor_ids=special, owner_factions_a=owners_a, owner_factions_b=owners_b,
        selected_special_watch=watch, source_plan_sha256=source_sha, packed_plan_sha256=checksum,
        pairs_sha256=sha(pair_path), stances_sha256=sha(stance_path), matchup_sha256=sha(matchup_path),
        ids_sha256=sha(ids_path), matchup_scope="Dedicated surface cases only; no carrier aircraft, submarine surfacing or suicide death path.",
        attacker_order="Native AttackAnything confirmed, then AttackMove issued to both nav sides.",
        output_plan=str(packed_plan), actor_input=str(actors_copy))
    h.dump(preflight_path, summary)
    return summary, source_rows


def main():
    h.require(not (HERE / "naval-adapter-preflight-v1.json").exists(), "Naval adapter preflight already exists")
    ledger = h.read_actors(ACTORS_PATH)
    all_nav = {key for key, actor in ledger.items() if actor["arena"] == "naval" and actor["kind"] == "nav" and
               actor["class"] == "combat" and h.price(actor) > 0 and h.items(actor.get("factions"))}
    packets = {}
    summaries = []
    selected = {}
    for name in PACKETS:
        packet_rows = rows(COVERAGE / name / "pairs.csv")
        summary, packet_rows = build_packet(name, ledger)
        packets[name] = summary
        selected[name] = packet_rows
        summaries.append(summary)
    profile, profile_sha, profile_rows = make_profile(ledger, selected, all_nav)
    h.dump(HERE / "naval-adapter-preflight-v1.json", dict(status="verified naval adapter + profile",
        profile=profile, profile_sha256=profile_sha, profile_rows=profile_rows, packets=packets,
        adapter="Planner-only eligibility override for selected naval IDs; all cases remain nav/nav and water terrain.",
        field_claim="None; native owner, water spawn, movement and damage still require the queued runs."))
    print(f"Naval adapter ready: {profile_rows} profile rows; 2 plans, 288 water rounds; no field claims")


if __name__ == "__main__":
    main()
