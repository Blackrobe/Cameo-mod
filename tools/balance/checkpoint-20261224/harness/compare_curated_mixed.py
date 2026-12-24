"""Verify two matched mixed-owner run folders and summarize paired outcomes."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def signature(row):
    return tuple(row[k] for k in (
        "actor_id", "opponent", "role", "gap", "orientation", "count", "enemy_count", "owner_factions"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()

    bsetup, csetup = load(args.baseline / "setup.json"), load(args.candidate / "setup.json")
    bprov = load(args.baseline.with_name(args.baseline.name + ".provenance.json"))
    cprov = load(args.candidate.with_name(args.candidate.name + ".provenance.json"))
    for key in ("batch", "seed", "plan_sha256"):
        if bsetup[key] != csetup[key]:
            raise ValueError(f"Matched setup differs at {key}: {bsetup[key]} vs {csetup[key]}")
    if bsetup["fixtures_sha256"] != csetup["fixtures_sha256"]:
        raise ValueError("Fixture bytes differ between arms")
    for key in ("map_hashes", "factions", "rooms"):
        if bsetup[key] != csetup[key]:
            raise ValueError(f"Map setup differs at {key}")
    if bsetup["dll_hash"] != csetup["dll_hash"]:
        raise ValueError("DEV DLL fingerprint differs between arms")
    if bprov["plan_sha256"] != cprov["plan_sha256"] or bprov["seed"] != cprov["seed"]:
        raise ValueError("Run provenance plan or seed mismatch")

    b = load(args.baseline / "actor_receipts.json")
    c = load(args.candidate / "actor_receipts.json")
    if len(b) != len(c) or [signature(x) for x in b] != [signature(x) for x in c]:
        raise ValueError("Actor receipt fixtures or order differ")

    groups = defaultdict(lambda: {"baseline": [], "candidate": []})
    for arm, rows in (("baseline", b), ("candidate", c)):
        for row in rows:
            key = (row["actor_id"], row["opponent"], row["role"])
            groups[key][arm].append(row["result"])

    comparisons = []
    for key, arms in sorted(groups.items()):
        left, right = arms["baseline"], arms["candidate"]
        if len(left) != len(right):
            raise ValueError(f"Pair sample count mismatch: {key}")
        comparisons.append(dict(
            actor_id=key[0], opponent=key[1], role=key[2], samples=len(left),
            baseline_outcomes=dict(Counter(x["outcome"] for x in left)),
            candidate_outcomes=dict(Counter(x["outcome"] for x in right)),
            baseline_avg_hp_pct=round(mean(x["hp_pct"] for x in left), 3),
            candidate_avg_hp_pct=round(mean(x["hp_pct"] for x in right), 3),
            baseline_avg_opponent_hp_pct=round(mean(x["enemy_hp_pct"] for x in left), 3),
            candidate_avg_opponent_hp_pct=round(mean(x["enemy_hp_pct"] for x in right), 3),
        ))

    report = dict(status="matched_receipts_verified", rounds=len(b), pairs=len(groups),
                  seed=bsetup["seed"], plan_sha256=bsetup["plan_sha256"],
                  fixture_sha256=bsetup["fixtures_sha256"],
                  baseline_rules_hash=bsetup["rules_hash"], candidate_rules_hash=csetup["rules_hash"],
                  dll_hash=bsetup["dll_hash"], baseline_seconds=load(args.baseline / "receipt.json")["active_seconds"],
                  candidate_seconds=load(args.candidate / "receipt.json")["active_seconds"],
                  baseline_path=str(args.baseline.resolve()), candidate_path=str(args.candidate.resolve()),
                  comparisons=comparisons)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"verified {len(b)} matched rounds across {len(groups)} pairs; wrote {args.out}")


if __name__ == "__main__":
    main()
