"""Run the corrected 28-case one-sided escort delivery controls."""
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
SOURCE_PLAN = HERE / "escort-delivery-native-plan"
PACKED = HERE / "escort-passive-native-plan"
EXPECTED_RULES = "d9bca9e2fa09800d"
EXPECTED_DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"
SEED = 880901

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
    h.require(rooms == 1, "Passive escort controls are serial")
    template = (HERE / "escort_passive.lua").read_text(encoding="utf-8-sig")
    h.require(template.count("FIXTURES") == 1, "Invalid passive escort Lua template")
    return template.replace("FIXTURES", json.dumps(cases).replace("[", "{").replace("]", "}"))


def make_plan():
    manifest = load(COVERAGE / "order.json")
    for name, expected in manifest["files"].items():
        h.require(sha(COVERAGE / name) == expected, f"Frozen escort input changed: {name}")
    with (COVERAGE / "pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    with (COVERAGE / "stances.csv").open(encoding="utf-8-sig", newline="") as f:
        stance_rows = list(csv.DictReader(f))
    passive_keys = {(r["actor_id"], r["opponent"], r["role"]) for r in pairs if r["role"] == "peer"}
    h.require(len(pairs) == len(stance_rows) == 28 and len(passive_keys) == 14,
              "Escort source is not 14 peer pairs")
    h.require(manifest["rounds"] == 56, "Frozen escort manifest has changed")

    stances = {}
    for r in stance_rows:
        key = (r["actor_id"], r["opponent"], r["role"])
        h.require(key not in stances, f"Duplicate stance row: {key}")
        h.require(r["subject_stance"] == "AttackAnything", f"Unexpected subject stance: {key}")
        h.require(r["opponent_stance"] == ("HoldFire" if r["role"] == "peer" else "AttackAnything"),
                  f"Unexpected opponent stance: {key}")
        stances[key] = r
    h.require(passive_keys == {k for k in stances if k[2] == "peer"}, "Pair and stance keys differ")
    h.require(not PACKED.exists(), f"Refusing to overwrite {PACKED}")

    source, source_sha = h.read_plan(SOURCE_PLAN)
    h.require(len(source["batches"]) == 1 and len(source["batches"][0]["records"]) == 56,
              "Source plan is not the frozen 56-case escort plan")
    records = [dict(r) for r in source["batches"][0]["records"] if r["role"] == "peer"]
    h.require(len(records) == 28, "Peer filter did not yield 28 cases")
    seen = {}
    for r in records:
        key = (r["actor_id"], r["opponent"], r["role"])
        h.require(key in stances and key in passive_keys, f"Unexpected passive case: {key}")
        h.require(r["gap"] == 4 and r["subject_stance"] == "AttackAnything" and
                  r["opponent_stance"] == "HoldFire", f"Unexpected passive fixture: {key}")
        h.require(r["kind"] not in ("bld", "def") and r["enemy_kind"] not in ("bld", "def"),
                  f"A passive escort case is not mobile: {key}")
        seen.setdefault(key, []).append(r["orientation"])
    h.require(set(seen) == passive_keys and all(v == [1, -1] for v in seen.values()),
              "Passive cases do not retain both matched orientations")

    plan = source
    batch = dict(plan["batches"][0])
    batch["records"] = records
    plan["batches"] = [batch]
    plan["sha256"] = h.digest(plan)
    PACKED.mkdir(parents=True)
    h.dump(PACKED / "plan.json", plan)
    packed, plan_sha = h.read_plan(PACKED)
    h.require(len(packed["batches"][0]["records"]) == 28, "Packed plan count mismatch")
    h.require(all(r["role"] == "peer" for r in packed["batches"][0]["records"]),
              "Non-peer record in passive plan")
    h.dump(HERE / "escort-passive-preflight.json", dict(
        status="preflight-verified", seed=SEED, cases=28, unique_actor_opponent_peer_pairs=14,
        orientations=[1, -1], gap=4, active_side="subject AttackAnything plus AttackMove",
        passive_side="peer HoldFire with no movement or attack order",
        source_plan_sha256=source_sha, plan_sha256=plan_sha,
        rules_hash=EXPECTED_RULES, dll_hash=EXPECTED_DLL, runtime=str(DEV),
        order_sha256=sha(COVERAGE / "order.json"), pairs_sha256=sha(COVERAGE / "pairs.csv"),
        stances_sha256=sha(COVERAGE / "stances.csv"),
        requirement="zero return damage, active contact, exact native stances, zero passive movement"))
    print(f"Passive escort preflight passed: 28 cases, seed {SEED}, plan {plan_sha}")


def parse_positions(raw):
    result = {}
    if not raw:
        return result
    for item in raw.split(";"):
        index, *coords = item.split(":")
        result[int(index)] = None if coords == ["dead"] else tuple(map(int, coords))
    return result


def validate(args):
    m.validate(args)
    out = args.out.resolve()
    plan, checksum = h.read_plan(args.plan)
    records = plan["batches"][0]["records"]
    setup, receipt = load(out / "setup.json"), load(out / "receipt.json")
    h.require(setup["seed"] == SEED, "Wrong passive-control seed")
    log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
    lines = log.splitlines()
    prefixes = ("OWNER_OK ", "DELIVERY_PRE ", "DELIVERY_POS_PRE ", "DELIVERY_STANCE_OK ",
                "DELIVERY_ORDERS ", "DELIVERY_HP ", "DELIVERY_POS_END ", "DELIVERY_PASSIVE_MOTION ")
    events = {prefix: [x[len(prefix):] for x in lines if x.startswith(prefix)] for prefix in prefixes}
    n = len(records)
    h.require(n == 28, "Wrong passive round count")
    for prefix in prefixes:
        expected = 2*n if prefix == "DELIVERY_HP " else n
        h.require(len(events[prefix]) == expected, f"Missing {prefix.strip()} receipts")
    h.require(sum(1 for x in lines if x.startswith("BATCH_CLEAN ")) == n+1, "Cleanup receipts missing")
    h.require(not any(x.startswith("BATCH_FAIL ") for x in lines), "Lua batch failure")

    owners = {}
    for item in events["OWNER_OK "]:
        i, fa, fb = item.split(",")
        owners[int(i)] = (fa, fb)
    pre = {}
    for item in events["DELIVERY_PRE "]:
        i, sides = item.split(",", 1); a, b = sides.split("|")
        pre[int(i)] = ([int(x) for x in a.split(",")], [int(x) for x in b.split(",")])
    pos_pre = {}
    for item in events["DELIVERY_POS_PRE "]:
        i, sides = item.split(",", 1); a, b = sides.split("|")
        pos_pre[int(i)] = (a, b)
    pos_end = {}
    for item in events["DELIVERY_POS_END "]:
        i, sides = item.split(",", 1); a, b = sides.split("|")
        pos_end[int(i)] = (a, b)
    hp = {}
    for item in events["DELIVERY_HP "]:
        i, side, body = item.split(",", 2)
        hp[(int(i), side)] = [int(x) for x in body.split(",")]
    stance = {}
    for item in events["DELIVERY_STANCE_OK "]:
        i, sa, sb, na, nb = item.split(",")
        stance[int(i)] = (sa, sb, int(na), int(nb))
    orders = {}
    for item in events["DELIVERY_ORDERS "]:
        i, active_order, passive_order, x2, y2, x1, y1 = item.split(",")
        h.require((active_order, passive_order, y2, y1) == ("AttackMove", "none", "48", "48"),
                  f"Passive side received an order in case {i}")
        orders[int(i)] = (int(x2), int(x1))
    motion = {}
    for item in events["DELIVERY_PASSIVE_MOTION "]:
        i, moved = item.split(",")
        motion[int(i)] = int(moved)

    actor_receipts = load(out / "actor_receipts.json")
    h.require(len(actor_receipts) == n, "Actor receipt count mismatch")
    cases = []
    for i, (meta, row) in enumerate(zip(records, actor_receipts), 1):
        h.require(meta["role"] == "peer" and row["role"] == "peer", f"Non-peer case {i}")
        h.require(row["result"]["round"] == i and row["actor_id"] == meta["actor_id"] and
                  row["opponent"] == meta["opponent"], f"Case order mismatch at {i}")
        expected_owner = tuple(meta["owner_factions"])
        h.require(owners[i] == expected_owner, f"Wrong actual owners at {i}: {owners[i]}")
        a0, b0 = pre[i]
        h.require(len(a0) == meta["count"] and len(b0) == meta["enemy_count"] and
                  all(x == meta["hp"] for x in a0) and all(x == meta["enemy_hp"] for x in b0),
                  f"Invalid initial per-unit HP at {i}")
        sa, sb, na, nb = stance[i]
        h.require((sa, sb, na, nb) == ("AttackAnything", "HoldFire", meta["count"], meta["enemy_count"]),
                  f"Native stance mismatch at {i}")
        a_hp, b_hp = hp[(i, "A")], hp[(i, "B")]
        result = row["result"]
        h.require(len(a_hp) == meta["count"] and len(b_hp) == meta["enemy_count"] and
                  sum(a_hp) == result["hp"] and sum(b_hp) == result["enemy_hp"],
                  f"Per-actor HP does not match end receipt at {i}")
        h.require(result["first_hurt"] == -1 and result["hp"] == meta["hp"]*meta["count"],
                  f"Passive return damage reached the active escort at {i}")
        h.require(result["enemy_first_hurt"] >= 0 and result["enemy_hp"] < meta["enemy_hp"]*meta["enemy_count"],
                  f"No active contact in case {i}")
        h.require(motion[i] == 0, f"Passive team moved in case {i}")
        start = parse_positions(pos_pre[i][1]); end = parse_positions(pos_end[i][1])
        h.require(set(start) == set(end), f"Passive position count changed at {i}")
        h.require(all(end[k] is None or end[k] == start[k] for k in start),
                  f"Passive unit approached or was displaced in case {i}")
        cases.append(dict(round=i, actor_id=meta["actor_id"], opponent=meta["opponent"],
            seed=setup["seed"], gap=meta["gap"], orientation=meta["orientation"],
            start_subject_positions=pos_pre[i][0], start_passive_positions=pos_pre[i][1],
            end_subject_positions=pos_end[i][0], end_passive_positions=pos_end[i][1],
            subject_hp=a_hp, passive_hp=b_hp, subject_damage_tick=result["first_hurt"],
            passive_damage_tick=result["enemy_first_hurt"], subject_stance=sa, passive_stance=sb,
            subject_order="AttackMove", passive_order="none", passive_moved=bool(motion[i]),
            ticks=result["ticks"], subject_alive=result["survived"], passive_alive=result["enemy_survived"]))
    evidence = dict(status="mechanics-verified", passive_controls_valid=True,
        started_utc=setup["started_utc"], ended_utc=receipt["ended_utc"],
        active_seconds=receipt["active_seconds"], seed=setup["seed"], plan_sha256=checksum,
        rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"], runtime=str(DEV),
        rounds=n, peer_pairs=len({(r["actor_id"],r["opponent"]) for r in records}),
        owner_receipts=len(owners), stance_receipts=len(stance), order_receipts=len(orders),
        passive_motion_receipts=len(motion), cleanup_receipts=n+1, cases=cases)
    h.dump(out / "escort-passive-evidence.json", evidence)
    print(f"Corrected passive escort verified: {n} rounds; zero return damage, contact and no passive orders/movement")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plan")
    q = sub.add_parser("run")
    q.add_argument("--seed", type=int, default=SEED)
    q.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    configure()
    if args.command == "plan":
        make_plan(); return
    h.require(args.seed == SEED, "Corrected passive control requires matched seed 880901")
    h.require(PACKED.is_dir(), "Passive escort plan has not been preflighted")
    h.require(not args.out.exists(), f"Refusing to overwrite: {args.out}")
    h.run(SimpleNamespace(plan=PACKED, batch=0, seed=args.seed, out=args.out.resolve(), rooms=1))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
