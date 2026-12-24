"""Run the frozen tripod/Wave-3/combined stock buffer serially after compact arms."""
import json
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent
QUEUE = h.load(HERE / "wave3-19-22-queue-preflight-v2.json")
TRIPOD = h.load(HERE / "tripod-price-01-preflight-v2.json")
PROGRESS = HERE / "post-compact-stock-buffer-progress.json"
REPORT = HERE / "post-compact-stock-buffer-results.json"
DLL = "9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def raw_log_audit(receipt, name):
    support = Path(receipt["support"])
    for filename in ("lua.log", "client.log", "debug.log", "server.log"):
        path = support / "Logs" / filename
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        failures = [line for line in text.splitlines() if
            line.startswith("BATCH_FAIL ") or line.startswith("Fatal Lua Error:") or
            "Unhandled Exception" in line or "StackOverflowException" in line]
        h.require(not failures, f"{name}: raw log fatal marker in {filename}: {failures[:1]}")
    h.require(not list((support / "Logs").glob("exception-*.log")), f"{name}: exception log present")


def summarize_pairs(rows):
    grouped = {}
    for row in rows:
        key = (row["actor_id"], row["opponent"], row["role"])
        grouped.setdefault(key, []).append(row)
    return [dict(actor_id=key[0], opponent=key[1], role=key[2], samples=len(group),
        outcomes=dict(Counter(r["result"]["outcome"] for r in group)),
        avg_subject_hp_pct=round(sum(r["result"]["hp_pct"] for r in group) / len(group), 3),
        avg_opponent_hp_pct=round(sum(r["result"]["enemy_hp_pct"] for r in group) / len(group), 3),
        rounds=[dict(gap=r["gap"], orientation=r["orientation"], outcome=r["result"]["outcome"],
                     own_hp_pct=r["result"]["hp_pct"], enemy_hp_pct=r["result"]["enemy_hp_pct"],
                     ticks=r["result"]["ticks"]) for r in group]) for key, group in sorted(grouped.items())]


def verify_native(name, out, plan_sha, seed, round_count, expected_rules):
    receipt, setup, stance = read(out / "receipt.json"), read(out / "setup.json"), read(out / "stance-validation.json")
    rows = read(out / "actor_receipts.json")
    h.require(receipt["status"] == "ok" and receipt["exit_code"] == 0 and len(rows) == round_count,
              f"{name}: receipt/round count mismatch")
    h.require(setup["plan_sha256"] == plan_sha and setup["seed"] == seed and
              setup["rules_hash"] == expected_rules and setup["dll_hash"] == DLL,
              f"{name}: plan, seed or stock fingerprint mismatch")
    expected_units = sum(r["count"] + r["enemy_count"] for r in rows)
    h.require(stance["status"] == "verified" and stance["plan_sha256"] == plan_sha and
              stance["seed"] == seed and stance["native_applied_unit_receipts"] == expected_units and
              stance["end_state_samples"] >= round_count, f"{name}: incomplete native receipts")
    raw_log_audit(receipt, name)
    return dict(name=name, seed=seed, rounds=round_count, units=expected_units, plan_sha256=plan_sha,
        rules_hash=expected_rules, dll_hash=DLL, active_seconds=receipt["active_seconds"],
        receipt_ended_utc=receipt["ended_utc"], setup_started_utc=setup["started_utc"],
        native_stance_receipts=stance["native_applied_unit_receipts"],
        end_state_samples=stance["end_state_samples"], results=summarize_pairs(rows), output=str(out))


def run_native(name, plan_name, plan_sha, seed, rounds, expected_rules, completed):
    plan_dir = HERE / plan_name
    plan, digest = h.read_plan(plan_dir)
    h.require(digest == plan_sha and len(plan["batches"]) == 1 and
              len(plan["batches"][0]["records"]) == rounds, f"{name}: plan preflight changed")
    out = HERE / f"{name}-seed-{seed}"
    h.require(not out.exists(), f"{name}: output already exists; no rerun")
    process_started = utc_now()
    timer = time.monotonic()
    result = subprocess.run([sys.executable, str(HERE / "run_wave3_native.py"),
        str(plan_dir), "--seed", str(seed), "--out", out.name,
        "--runtime", str(HERE / "lean-baseline"), "--rules-hash", expected_rules],
        cwd=HERE, check=False)
    wall = round(time.monotonic() - timer, 2)
    h.require(result.returncode == 0, f"{name}: run_wave3_native exited {result.returncode}")
    report = verify_native(name, out, plan_sha, seed, rounds, expected_rules)
    report["process_started_utc"] = process_started
    report["wall_seconds"] = wall
    report["boot_and_validation_seconds"] = round(wall - report["active_seconds"], 2)
    if completed:
        prev_end = completed[-1]["receipt_ended_utc"]
        next_start = report["setup_started_utc"]
        report["gap_after_previous_seconds"] = round((datetime.fromisoformat(next_start) -
            datetime.fromisoformat(prev_end)).total_seconds(), 2)
    completed.append(report)
    h.dump(PROGRESS, dict(status="running", updated_utc=utc_now(), compact_status=read(
        HERE / "rifle-compact-progress.json")["status"], completed=completed, next=name))
    print(f"{name} valid: {rounds} rounds, {report['active_seconds']} active sec, "
          f"{report['boot_and_validation_seconds']} sec boot/validation", flush=True)


def run_combined(name, script, preflight_path, completed):
    pre = read(HERE / preflight_path)
    out = HERE / f"{name}-field-seed-{pre['seed']}"
    h.require(not out.exists(), f"{name}: output already exists; no rerun")
    started = utc_now()
    timer = time.monotonic()
    result = subprocess.run([sys.executable, str(HERE / script)], cwd=HERE, check=False)
    wall = round(time.monotonic() - timer, 2)
    h.require(result.returncode == 0, f"{name}: field runner exited {result.returncode}")
    receipt, setup, summary = read(out / "receipt.json"), read(out / "setup.json"), read(out / "field-summary.json")
    h.require(receipt["status"] == "ok" and receipt["exit_code"] == 0 and
              setup["seed"] == pre["seed"] and setup["plan_sha256"] == pre["plan_sha256"] and
              setup["rules_hash"] == "d9bca9e2fa09800d" and setup["dll_hash"] == DLL,
              f"{name}: setup/receipt/fingerprint mismatch")
    h.require(summary["status"].startswith("validated field-only") and summary["cases"] == pre["cases"] and
              summary["unit_indices"] == pre["units"] and summary["native_stance_units"] == pre["units"] and
              summary["applied_stance"] == "AttackAnything", f"{name}: per-unit field summary mismatch")
    raw_log_audit(receipt, name)
    report = dict(name=name, seed=pre["seed"], rounds=pre["cases"], units=pre["units"],
        plan_sha256=pre["plan_sha256"], rules_hash=setup["rules_hash"], dll_hash=setup["dll_hash"],
        active_seconds=receipt["active_seconds"], wall_seconds=wall,
        boot_and_validation_seconds=round(wall - receipt["active_seconds"], 2),
        setup_started_utc=setup["started_utc"], receipt_ended_utc=receipt["ended_utc"],
        damage_events=summary["damage_events"], death_events=summary["death_events"], output=str(out))
    if completed:
        report["gap_after_previous_seconds"] = round((datetime.fromisoformat(setup["started_utc"]) -
            datetime.fromisoformat(completed[-1]["receipt_ended_utc"])).total_seconds(), 2)
    completed.append(report)
    h.dump(PROGRESS, dict(status="running", updated_utc=utc_now(), completed=completed, next=name))
    print(f"{name} valid: {pre['cases']} cases / {pre['units']} units, {receipt['active_seconds']} active sec", flush=True)


def main():
    h.require(not PROGRESS.exists() and not REPORT.exists(), "Post-compact buffer already started")
    compact = read(HERE / "rifle-compact-progress.json")
    h.require(compact["status"] in ("complete", "stopped_on_failure"),
              "Compact runner has not reached a finite boundary")
    h.require(QUEUE["status"] == "prepacked stock queue; not launched", "Stock buffer preflight changed")
    completed = []
    h.dump(PROGRESS, dict(status="running", started_utc=utc_now(), compact_status=compact["status"],
        queued=["tripod-price-01", "wave3-19", "wave3-20", "wave3-21", "wave3-22", "combined-07", "combined-08"],
        completed=[]))
    run_native("tripod-price-01", "tripod-price-01-mixed-plan-v2",
        TRIPOD["packed_plan_sha256"], 880619, 32, "d9bca9e2fa09800d", completed)
    for row in QUEUE["wave3"]:
        run_native(row["name"], Path(row["plan"]).name, row["packed_plan_sha256"],
                   row["seed"], row["rounds"], "d9bca9e2fa09800d", completed)
    run_combined("combined-07", "run_combined07.py", "combined-07-plan-preflight.json", completed)
    run_combined("combined-08", "run_combined08.py", "combined-08-plan-preflight.json", completed)
    h.dump(REPORT, dict(status="validated post-compact stock buffer", compact_status=compact["status"],
        completed=completed, total_rounds=sum(row["rounds"] for row in completed),
        total_active_seconds=round(sum(row["active_seconds"] for row in completed), 2),
        rules_hash="d9bca9e2fa09800d", dll_hash=DLL,
        scope="Diagnostic field tests only; no production, intake or common-random-number claims."))
    h.dump(PROGRESS, dict(status="complete", ended_utc=utc_now(), compact_status=compact["status"],
        completed=completed, total_rounds=sum(row["rounds"] for row in completed),
        total_active_seconds=round(sum(row["active_seconds"] for row in completed), 2), report=str(REPORT)))
    print(f"post-compact buffer complete: {len(completed)} games, "
          f"{sum(row['rounds'] for row in completed)} rounds", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        try:
            state = read(PROGRESS)
        except Exception:
            state = dict(status="not started", completed=[])
        state.update(status="stopped_on_failure", failed_utc=utc_now(), error=str(exc))
        h.dump(PROGRESS, state)
        raise SystemExit(str(exc))
