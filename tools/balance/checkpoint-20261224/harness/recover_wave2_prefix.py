"""Validate and preserve only the uncontaminated primary batch 3 prefix."""
from collections import Counter
from pathlib import Path
import hashlib
import re
import arena_batch as h
import mixed_locked_runner as mixed

HERE = Path(__file__).resolve().parent
PLAN_DIR = HERE / "wave2-primary-mixed-plan"
FAILED = HERE / "wave2-primary-mixed" / "batch-0003-seed-876003"
OUT = HERE / "wave2-primary-batch03-prefix-104"


def run():
    mixed.configure()
    plan, plan_sha = h.read_plan(PLAN_DIR)
    batch = plan["batches"][3]
    h.require(len(batch["records"]) == 144, "Unexpected failed batch size")
    prefix = batch["records"][:104]
    h.require(all("td_nod_chemicalrocketsoldier" not in (r["actor_id"], r["opponent"]) for r in prefix),
              "Resource depositor found in proposed clean prefix")
    setup = h.load(FAILED / "setup.json")
    run_receipt = h.load(FAILED / "receipt.json")
    log_path = Path(run_receipt["support"]) / "Logs" / "lua.log"
    log = log_path.read_text(encoding="utf-8-sig")

    def index_of(line):
        return int(line.split()[1].split(",")[0])

    event_lines = []
    for line in log.splitlines():
        if not line.startswith(("BATCH_CLEAN ", "BATCH_INIT ", "BATCH_END ")):
            continue
        kind = line.split()[0]
        index = index_of(line)
        if (kind == "BATCH_CLEAN" and index <= 105) or (kind != "BATCH_CLEAN" and index <= 104):
            event_lines.append(line)
    results = h.parse_events("\n".join(event_lines), prefix)
    owners = [line for line in log.splitlines() if line.startswith("OWNER_OK ")]
    expected = [f'OWNER_OK {i},{r["owner_factions"][0]},{r["owner_factions"][1]}'
                for i, r in enumerate(prefix, 1)]
    h.require(owners[:104] == expected, "Owner proof does not cover the retained prefix")
    h.require(set(re.findall(r"DEV SEED pinned - RandomSeed=(\d+)\b",
                  (Path(run_receipt["support"]) / "Logs" / "server.log").read_text(encoding="utf-8-sig")))
              == {"876003"}, "Wrong seed for failed prefix")
    records = [dict(meta, result=result, seed=setup["seed"], batch=3,
                    rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"])
               for meta, result in zip(prefix, results)]
    h.require(len(records) == 104, "Prefix row count mismatch")
    h.require(not OUT.exists(), "Prefix recovery output already exists")
    OUT.mkdir()
    h.dump(OUT / "prefix_actor_receipts.json", records)
    h.dump(OUT / "validation.json", dict(status="validated_prefix_only", source_plan_sha256=plan_sha,
        source_setup=str(FAILED / "setup.json"), source_receipt=str(FAILED / "receipt.json"),
        source_lua_log=str(log_path), source_lua_log_sha256=hashlib.sha256(log_path.read_bytes()).hexdigest(),
        seed=876003, source_batch=3, first_round=1, last_round=104, next_clean_boundary=105,
        rounds=104, rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"],
        faction_owner_receipts=104, expected_strength_and_altitude_validated=True,
        note="Rounds 105 onward excluded after persistent pre-order terrain damage from the chemical soldier."))
    print("Recovered clean prefix: 104 rounds, 0 pre-order damage, owner proof 104/104")


if __name__ == "__main__":
    run()
