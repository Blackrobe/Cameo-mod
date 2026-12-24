"""Build and run the 56-case owner-locked escort-delivery diagnostic."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COVERAGE = ROOT / "combat-coverage" / "escort-delivery-01"
HARNESS = ROOT / "harness"
DEV = HERE / "runtime-lean-paired"
SOURCE = HERE / "escort-delivery-source-plan"
PACKED = HERE / "escort-delivery-native-plan"
EXPECTED_RULES = "d9bca9e2fa09800d"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"

sys.path.insert(0, str(HARNESS))
import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked
import army_trial as arm


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def configure():
    locked.configure()
    h.arena.DEV = DEV
    h.fixture = fixture
    h.render = render
    h.validate = validate
    h.checked_fingerprint = lambda: arm.runtime_fingerprint(h)
    h._fingerprint = h._stat = None
    rules, dll = h.checked_fingerprint()
    h.require(rules == EXPECTED_RULES, f"Wrong W3 rules fingerprint: {rules}")
    h.require(dll == EXPECTED_DLL, f"Wrong W3 DLL fingerprint: {dll}")
    h.require(DEV.is_dir(), f"Private runtime missing: {DEV}")
    return rules, dll


def fixture(record):
    a, b = record["owner_factions"]
    return m.original_fixture(record) + ["ArenaA_" + a, "ArenaB_" + b, a, b,
        record["subject_stance"], record["opponent_stance"]]


def render(cases, rooms=1):
    h.require(rooms == 1, "Escort diagnostic is serial")
    template = (HERE / "escort_delivery.lua").read_text(encoding="utf-8-sig")
    h.require(template.count("FIXTURES") == 1, "Invalid escort Lua template")
    return template.replace("FIXTURES", json.dumps(cases).replace("[", "{").replace("]", "}"))


def make_plan():
    manifest = load(COVERAGE / "order.json")
    for name, expected in manifest["files"].items():
        h.require(sha(COVERAGE / name) == expected, f"Frozen escort input changed: {name}")
    with (COVERAGE / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with (COVERAGE / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    ids = [x.strip() for x in (COVERAGE / "ids.txt").read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    h.require(manifest["rounds"] == 56 and len(pairs) == len(stance_rows) == 28,
              "Escort manifest is not 28 paired cases / 56 rounds")
    h.require(len(ids) == 7 and len(set(ids)) == len(ids), "Unexpected escort actor denominator")
    stances = {}
    for r in stance_rows:
        key = (r["actor_id"], r["opponent"], r["role"])
        h.require(key not in stances, f"Duplicate stance row: {key}")
        h.require(r["subject_stance"] == "AttackAnything", f"Unexpected subject stance: {key}")
        expected = "AttackAnything" if r["role"] == "intended" else "HoldFire"
        h.require(r["opponent_stance"] == expected, f"Unexpected opponent stance: {key}")
        stances[key] = r
    pair_keys = {(r["actor_id"], r["opponent"], r["role"]) for r in pairs}
    h.require(pair_keys == set(stances), "Pair and stance keys differ")
    h.require(all(r["role"] in ("intended", "peer") for r in pairs), "Unexpected role in escort source")
    h.require(set(ids) == {r["actor_id"] for r in pairs}, "Escort id list differs from source")
    h.require(not SOURCE.exists() and not PACKED.exists(), "Refusing to overwrite escort plans")

    h.plan(SimpleNamespace(actors=ROOT / "combat-coverage" / "actors.csv", ids=None,
        ids_file=COVERAGE / "ids.txt", pairs=COVERAGE / "pairs.csv", exclude_runs=None,
        roles=["intended", "peer"], budget=3000, no_controls=True, out=SOURCE))
    plan, source_sha = h.read_plan(SOURCE)
    h.require(not plan["skipped"], f"Escort source plan skipped actors: {plan['skipped']}")
    seen = {}
    for batch in plan["batches"]:
        kept = []
        for r in batch["records"]:
            if r["gap"] != 4:
                continue
            key = (r["actor_id"], r["opponent"], r["role"])
            h.require(key in stances, f"No stance record for generated case: {key}")
            st = stances[key]
            r["subject_stance"] = st["subject_stance"]
            r["opponent_stance"] = st["opponent_stance"]
            r["stance_case"] = st["case"]
            r["reference_rounds"] = st["rounds"]
            r["control_seed"] = int(st["control_seed"])
            r["control_sha256"] = st["control_sha256"]
            seen.setdefault(key, []).append(r["orientation"])
            kept.append(r)
        batch["records"] = kept
    h.require(set(seen) == set(stances), "Generated plan omits curated pairs")
    h.require(all(v == [1, -1] for v in seen.values()), f"Wrong orientation order: {seen}")
    h.require(sum(len(b["records"]) for b in plan["batches"]) == manifest["rounds"],
              "Gap-4 filter did not yield exactly 56 cases")
    plan["sha256"] = h.digest(plan)
    h.dump(SOURCE / "plan.json", plan)
    m.mixed_plan(SOURCE, PACKED)
    packed, packed_sha = h.read_plan(PACKED)
    h.require(len(packed["batches"]) == 1 and len(packed["batches"][0]["records"]) == 56,
              "Escort pack is not one 56-case game")
    records = packed["batches"][0]["records"]
    h.require(all(r["subject_stance"] == "AttackAnything" for r in records), "Subject stance lost")
    h.require(all(r["opponent_stance"] == ("HoldFire" if r["role"] == "peer" else "AttackAnything")
                  for r in records), "Opponent stance lost")
    receipt = dict(status="preflight-verified", plan_sha256=packed_sha,
        source_plan_sha256=source_sha, rules_hash=EXPECTED_RULES, dll_hash=EXPECTED_DLL,
        runtime=str(DEV), order_sha256=sha(COVERAGE / "order.json"),
        pairs_sha256=sha(COVERAGE / "pairs.csv"), stances_sha256=sha(COVERAGE / "stances.csv"),
        ids_sha256=sha(COVERAGE / "ids.txt"), source_pairs=len(pairs), cases=len(records),
        actor_ids=ids, gap=4, orientations=[1, -1], seed=880901,
        stance="Apply HoldFire before first tick; verify native stance getter; then AttackMove both sides.")
    h.dump(HERE / "escort-delivery-preflight.json", receipt)
    print(f"Escort preflight passed: {len(records)} cases, rules {EXPECTED_RULES}, plan {packed_sha}")


def validate(args):
    m.validate(args)
    out = args.out.resolve() if hasattr(args, "out") else args.run.resolve()
    plan, checksum = h.read_plan(args.plan)
    records = plan["batches"][0]["records"]
    setup, receipt = load(out / "setup.json"), load(out / "receipt.json")
    log_path = Path(receipt["support"]) / "Logs" / "lua.log"
    log = log_path.read_text(encoding="utf-8-sig")
    lines = log.splitlines()
    by_prefix = {}
    for prefix in ("DELIVERY_PRE ", "DELIVERY_POS_PRE ", "DELIVERY_STANCE_OK ",
                   "DELIVERY_ORDERS ", "DELIVERY_HP ", "DELIVERY_POS_END "):
        by_prefix[prefix] = [x[len(prefix):] for x in lines if x.startswith(prefix)]
    h.require(len(by_prefix["DELIVERY_PRE "]) == len(records), "Missing initial per-actor health")
    h.require(len(by_prefix["DELIVERY_POS_PRE "]) == len(records), "Missing initial positions")
    h.require(len(by_prefix["DELIVERY_STANCE_OK "]) == len(records), "Missing native stance receipts")
    h.require(len(by_prefix["DELIVERY_ORDERS "]) == len(records), "Missing attack-move orders")
    h.require(len(by_prefix["DELIVERY_HP "]) == 2 * len(records), "Missing per-actor final health")
    h.require(len(by_prefix["DELIVERY_POS_END "]) == len(records), "Missing final positions")
    stance_map = {}; pre_map = {}; end_map = {}; hp_map = {}; pos_pre = {}; pos_end = {}; order_map = {}
    for item in by_prefix["DELIVERY_STANCE_OK "]:
        i, sa, sb, na, nb = item.split(",")
        stance_map[int(i)] = (sa, sb, int(na), int(nb))
    for item in by_prefix["DELIVERY_PRE "]:
        i, body = item.split(",", 1); a, b = body.split("|")
        pre_map[int(i)] = ([int(x) for x in a.split(",")], [int(x) for x in b.split(",")])
    for item in by_prefix["DELIVERY_POS_PRE "]:
        i, body = item.split(",", 1); a, b = body.split("|")
        pos_pre[int(i)] = (a, b)
    for item in by_prefix["DELIVERY_HP "]:
        i, side, body = item.split(",", 2)
        hp_map[(int(i), side)] = [int(x) for x in body.split(",")]
    for item in by_prefix["DELIVERY_POS_END "]:
        i, body = item.split(",", 1); a, b = body.split("|")
        pos_end[int(i)] = (a, b)
    for item in by_prefix["DELIVERY_ORDERS "]:
        i, a, b, x2, y2, x1, y1 = item.split(",")
        h.require((a, b, y2, y1) == ("AttackMove", "AttackMove", "48", "48"),
                  f"Wrong order in case {i}")
        order_map[int(i)] = (x2, x1)
    actor_receipts = load(out / "actor_receipts.json")
    h.require(len(actor_receipts) == len(records), "Actor receipt count mismatch")
    cases = []
    invalid_passive = []
    no_contact = []
    for i, (meta, row) in enumerate(zip(records, actor_receipts), 1):
        h.require(row["result"]["round"] == i and row["actor_id"] == meta["actor_id"] and
                  row["opponent"] == meta["opponent"] and row["role"] == meta["role"],
                  f"Case order mismatch at {i}")
        sa, sb, na, nb = stance_map[i]
        h.require((sa, sb, na, nb) == (meta["subject_stance"], meta["opponent_stance"],
                  meta["count"], meta["enemy_count"]), f"Stance getter mismatch at {i}")
        pa, pb = pre_map[i]
        h.require(len(pa) == meta["count"] and len(pb) == meta["enemy_count"] and
                  all(x == meta["hp"] for x in pa) and all(x == meta["enemy_hp"] for x in pb),
                  f"Pre-order damage or unit loss in case {i}")
        a_hp, b_hp = hp_map[(i, "A")], hp_map[(i, "B")]
        result = row["result"]
        h.require(len(a_hp) == meta["count"] and len(b_hp) == meta["enemy_count"] and
                  sum(a_hp) == result["hp"] and sum(b_hp) == result["enemy_hp"],
                  f"Per-actor HP does not match end receipt at {i}")
        if meta["role"] == "peer":
            if result["first_hurt"] != -1 or result["hp"] != meta["hp"] * meta["count"]:
                invalid_passive.append(i)
            if result["enemy_first_hurt"] < 0:
                no_contact.append(i)
        cases.append(dict(round=i, actor_id=meta["actor_id"], opponent=meta["opponent"],
            role=meta["role"], stance=[sa, sb], ticks=result["ticks"],
            first_subject_damage=result["first_hurt"], first_opponent_damage=result["enemy_first_hurt"],
            subject_hp=a_hp, opponent_hp=b_hp, subject_positions_start=pos_pre[i][0],
            opponent_positions_start=pos_pre[i][1], subject_positions_end=pos_end[i][0],
            opponent_positions_end=pos_end[i][1], subject_alive=result["survived"],
            opponent_alive=result["enemy_survived"], outcome=result["outcome"],
            passive_valid=(meta["role"] != "peer" or i not in invalid_passive),
            opponent_contact=(result["enemy_first_hurt"] >= 0)))
    evidence = dict(status="mechanics-verified", started_utc=setup["started_utc"],
        ended_utc=receipt["ended_utc"], wall_seconds=receipt["active_seconds"], seed=setup["seed"],
        plan_sha256=checksum, rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"],
        runtime=str(DEV), rounds=len(cases), passive_cases=sum(r["role"] == "peer" for r in records),
        invalid_passive_rounds=invalid_passive, no_contact_rounds=no_contact,
        passive_controls_valid=not invalid_passive and not no_contact,
        cleanup_receipts=sum(1 for x in lines if x.startswith("BATCH_CLEAN ")),
        stance_receipts=len(stance_map), owner_receipts=sum(1 for x in lines if x.startswith("OWNER_OK ")),
        per_actor_health_receipts=len(hp_map), cases=cases)
    h.dump(out / "escort-delivery-evidence.json", evidence)
    print(f"Escort mechanics verified: {len(cases)} rounds; valid passive controls={evidence['passive_controls_valid']}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plan")
    q = sub.add_parser("run")
    q.add_argument("--seed", type=int, default=880901)
    q.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    configure()
    if args.command == "plan":
        make_plan(); return
    h.require(PACKED.is_dir(), "Escort plan has not been preflighted")
    h.require(not args.out.exists(), f"Refusing to overwrite: {args.out}")
    h.run(SimpleNamespace(plan=PACKED, batch=0, seed=args.seed, out=args.out.resolve(), rooms=1))

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
