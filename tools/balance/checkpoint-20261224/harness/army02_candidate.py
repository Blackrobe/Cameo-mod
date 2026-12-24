"""Run Army-02 candidate-only matched MG blocks against the v1 receipts."""
from pathlib import Path
from types import SimpleNamespace
import csv
import hashlib
import json
import shutil

import arena_batch as h
import locked_trial as l

HERE = l.HERE
ARMY02 = HERE.parent / "combat-coverage" / "army-02"
PLAN = HERE / "more-v2-candidate-plan"
OUT = HERE / "army-02-candidate"
INSTALL_RECEIPT = HERE / "army-02-install.json"
REL = Path("mods/cameo/ContentPacks/ArmyMen/yaml/weapons.yaml")
V1_SHA = "04242efc450af9c71fcb2730cde48ea1225f2c984ddb89a33f62d1039fe62d6d"
V2_SHA = "ec43dfc21ead53f8fe2d4c27de5d08bfd3531ff2234367a20dffb87a8b39f2cc"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configure():
    h.arena.make_map = l.make_map
    h.fixture = l.fixture
    h.render = l.render
    h.validate = l.validate
    h.checked_fingerprint = lambda: l.runtime_fingerprint(h)


def verify_plan():
    plan, _ = h.read_plan(PLAN)
    rows = list(csv.DictReader((ARMY02 / "pairs.csv").open(encoding="utf-8-sig", newline="")))
    expected = {(r["actor_id"], r["opponent"], r["role"]):
                (int(r["na"]), int(r["nb"])) for r in rows}
    seen = set()
    for i in (0, 1):
        batch = plan["batches"][i]
        expected_factions = ["armymen", "td_gdi"] if i == 0 else ["armymen", "td_nod"]
        h.require(batch["factions"] == expected_factions, f"Unexpected Army-02 batch {i} factions")
        h.require(len(batch["records"]) == 16, f"Unexpected Army-02 batch {i} round count")
        for rec in batch["records"]:
            key = (rec["actor_id"], rec["opponent"], rec["role"])
            h.require(key in expected, f"Army-02 pair missing from locked plan: {key}")
            h.require((rec["count"], rec["enemy_count"]) == expected[key], f"Army-02 count mismatch: {key}")
            h.require(rec["gap"] in (4, 12) and rec["orientation"] in (1, -1), f"Bad repeat control: {rec}")
            seen.add(key)
    h.require(len(seen) == 8, "Expected all eight GDI/Nod Army-02 matchups")
    return plan


def install():
    """Replace only private candidate runtime's v1 weapon file after v1 queue ends."""
    progress = HERE / "army-more-locked-lean-v2" / "progress.json"
    done = h.load(progress)
    required = {(arm, i) for arm in ("baseline", "candidate") for i in range(5)}
    present = {(x["arm"], x["batch"]) for x in done}
    h.require(required <= present, "Army v1 queue is not complete; will not alter the candidate runtime")
    candidate = HERE / "lean-candidate" / REL
    source_path = ARMY02 / "candidate" / REL
    h.require(sha(candidate) == V1_SHA, "Candidate runtime is not the sealed v1 state")
    h.require(sha(source_path) == V2_SHA, "Army-02 weapons source does not match its provenance")
    receipt = dict(old_sha256=sha(candidate), new_sha256=sha(source_path), source=str(source_path),
                   destination=str(candidate), installed=False)
    shutil.copy2(source_path, candidate)
    h.require(sha(candidate) == V2_SHA, "Army-02 install hash mismatch")
    receipt["installed"] = True
    h.dump(INSTALL_RECEIPT, receipt)


def run():
    configure()
    h.require(not OUT.exists(), "Army-02 output already exists; refusing to overwrite evidence")
    h.require(sha(HERE / "lean-candidate" / REL) == V2_SHA,
              "Private candidate runtime does not contain the Army-02 weapon file")
    install_receipt = h.load(INSTALL_RECEIPT)
    h.require(install_receipt["installed"] and install_receipt["new_sha256"] == V2_SHA,
              "Army-02 install receipt is missing or inconsistent")
    OUT.mkdir()
    plan = verify_plan()
    for i in (0, 1):
        l.factions = plan["batches"][i]["factions"]
        h.arena.DEV = HERE / "lean-candidate"
        h._fingerprint = h._stat = None
        h.run(SimpleNamespace(plan=PLAN, batch=i, seed=871030 + i,
                              out=OUT / f"candidate-batch-{i:02}", rooms=1))
    v1 = HERE / "army-more-locked-lean-v2"
    for i in (0, 1):
        old = h.load(v1 / f"candidate-batch-{i:02}" / "actor_receipts.json")
        new = h.load(OUT / f"candidate-batch-{i:02}" / "actor_receipts.json")
        h.require(len(old) == len(new) == 16, f"Army-02 receipt count mismatch in batch {i}")
        for a, b in zip(old, new):
            keys = ("actor_id", "opponent", "role", "gap", "orientation", "count", "enemy_count")
            h.require(tuple(a[k] for k in keys) == tuple(b[k] for k in keys), f"v1/v2 fixture mismatch in batch {i}")
        h.dump(OUT / f"paired-batch-{i:02}.json", dict(
            seed=871030 + i, v1_seconds=h.load(v1 / f"candidate-batch-{i:02}" / "receipt.json")["active_seconds"],
            v2_seconds=h.load(OUT / f"candidate-batch-{i:02}" / "receipt.json")["active_seconds"],
            rounds=len(old), v1_receipts=str(v1 / f"candidate-batch-{i:02}" / "actor_receipts.json"),
            v2_receipts=str(OUT / f"candidate-batch-{i:02}" / "actor_receipts.json")))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["install"]:
        configure()
        verify_plan()
        install()
    elif sys.argv[1:] == ["run"]:
        run()
    else:
        raise SystemExit("Use install or run after Army v1 queue completion")
