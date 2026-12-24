"""Run a frozen sequence from a local JSON manifest, one game at a time."""
import hashlib
import json
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import arena_batch as h

HERE = Path(__file__).resolve().parent


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def parse_utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(spec, out):
    receipt = read(out / "receipt.json")
    setup = read(out / "setup.json")
    h.require(receipt.get("status") == "ok" and receipt.get("exit_code") == 0,
              f"{spec['name']}: run receipt failed")
    for key, expected in spec["expected_setup"].items():
        h.require(setup.get(key) == expected, f"{spec['name']}: setup {key} mismatch")
    h.require(receipt.get("support"), f"{spec['name']}: support path missing")
    for name in spec.get("required_files", []):
        h.require((out / name).is_file(), f"{spec['name']}: missing {name}")

    rows = read(out / "actor_receipts.json") if (out / "actor_receipts.json").is_file() else []
    if "rounds" in spec:
        h.require(len(rows) == spec["rounds"], f"{spec['name']}: actor receipt round count mismatch")
    stance = None
    if spec.get("native_stance", False):
        stance = read(out / "stance-validation.json")
        units = sum(r["count"] + r["enemy_count"] for r in rows)
        h.require(stance.get("status") == "verified" and
                  stance.get("native_applied_unit_receipts") == units and
                  stance.get("end_state_samples", 0) >= spec["rounds"],
                  f"{spec['name']}: native stance or end-state receipts incomplete")

    support = Path(receipt["support"])
    for filename in ("lua.log", "client.log", "debug.log", "server.log"):
        path = support / "Logs" / filename
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        failures = [line for line in lines if line.startswith("BATCH_FAIL ") or
                    line.startswith("Fatal Lua Error:") or "Unhandled Exception" in line or
                    "StackOverflowException" in line]
        h.require(not failures, f"{spec['name']}: raw fatal marker in {filename}: {failures[:1]}")
    h.require(not list((support / "Logs").glob("exception-*.log")),
              f"{spec['name']}: exception log present")

    init_count = clean_count = 0
    log = support / "Logs" / "lua.log"
    if log.is_file():
        lines = log.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        init_count = sum(x.startswith("BATCH_INIT ") for x in lines)
        clean_count = sum(x.startswith("BATCH_CLEAN ") for x in lines)
        if "rounds" in spec:
            h.require(init_count == spec["rounds"] and clean_count == spec["rounds"] + 1,
                      f"{spec['name']}: raw init/cleanup marker count mismatch")

    units = stance["native_applied_unit_receipts"] if stance else len(rows)
    sim_ticks = sum(r.get("result", {}).get("ticks", 0) for r in rows)
    return dict(receipt=receipt, setup=setup, stance=stance, rows=rows,
        native_units=units, sim_ticks=sim_ticks, init_count=init_count, clean_count=clean_count)


def run_one(spec, manifest, index, report, progress_path):
    ready = parse_utc(manifest["ready_utc"])
    out = HERE / spec["output"]
    h.require(not out.exists(), f"{spec['name']}: output already exists; refusing rerun")
    preflight = HERE / spec["preflight"]
    h.require(preflight.is_file() and sha(preflight) == spec["preflight_sha256"],
              f"{spec['name']}: frozen preflight changed")
    script = (HERE / spec["runner"]).resolve()
    h.require(script.is_relative_to(HERE) and script.is_file(), f"{spec['name']}: invalid local runner")
    command = [sys.executable, str(script), *spec["args"]]
    launched = datetime.now(timezone.utc)
    timer = time.monotonic()
    support = out / "games" / "trial" / "match-0001-repeat-00-attempt-01" / "Logs"
    markers = {"first_init": None, "last_clean": None, "init_count": 0, "clean_count": 0}
    stopping = threading.Event()

    def follow_lua():
        path = support / "lua.log"
        offset = 0
        pending = b""
        while not stopping.is_set():
            try:
                with path.open("rb") as f:
                    f.seek(offset)
                    chunk = f.read()
                    offset = f.tell()
                if chunk:
                    pending += chunk
                    pieces = pending.split(b"\n")
                    pending = pieces.pop()
                    for raw in pieces:
                        line = raw.decode("utf-8", errors="replace").strip()
                        now = datetime.now(timezone.utc).isoformat()
                        if line.startswith("BATCH_INIT "):
                            markers["init_count"] += 1
                            if markers["first_init"] is None:
                                markers["first_init"] = now
                        elif line.startswith("BATCH_CLEAN ") and markers["first_init"] is not None:
                            markers["clean_count"] += 1
                            markers["last_clean"] = now
            except OSError:
                pass
            stopping.wait(0.1)

    watcher = threading.Thread(target=follow_lua, daemon=True)
    process = subprocess.Popen(command, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace")
    watcher.start()
    output_lines = []
    def drain():
        for line in process.stdout:
            output_lines.append(line)
            print(line.rstrip(), flush=True)
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    code = process.wait()
    reader.join(timeout=10)
    stopping.set()
    watcher.join(timeout=2)
    wrapper_wall = round(time.monotonic() - timer, 2)
    h.require(code == 0, f"{spec['name']}: runner exited {code}; output tail={''.join(output_lines[-12:])}")
    measured = verify(spec, out)
    setup, receipt = measured["setup"], measured["receipt"]
    server_ready = None
    server_path = Path(receipt["support"]) / "Logs" / "server.log"
    if server_path.is_file():
        for line in server_path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if " is Ready" not in line:
                continue
            match = re.match(r"\[(\d{4}-\d\d-\d\dT\d\d\.\d\d\.\d\d)\]", line)
            if match:
                naive = datetime.strptime(match.group(1), "%Y-%m-%dT%H.%M.%S")
                server_ready = naive.replace(tzinfo=datetime.now().astimezone().tzinfo).astimezone(timezone.utc)
            break

    def delta(a, b):
        return round((parse_utc(b) - parse_utc(a)).total_seconds(), 3) if a and b else None

    trace_capture_complete = (markers["init_count"] == spec.get("rounds", 0) and
                              markers["clean_count"] == spec.get("rounds", 0))
    trace_seconds = delta(markers["first_init"], markers["last_clean"]) if trace_capture_complete else None
    entry = dict(name=spec["name"], output=str(out), preflight=spec["preflight"],
        preflight_sha256=spec["preflight_sha256"], ready_utc=manifest["ready_utc"],
        launched_utc=launched.isoformat(), ready_to_launch_seconds=round((launched - ready).total_seconds(), 3),
        setup_started_utc=setup["started_utc"], receipt_ended_utc=receipt["ended_utc"],
        setup_to_server_ready_seconds=delta(setup.get("started_utc"), server_ready.isoformat() if server_ready else None),
        server_ready_utc=server_ready.isoformat() if server_ready else None,
        server_ready_to_first_order_seconds=delta(server_ready.isoformat() if server_ready else None, markers["first_init"]),
        first_batch_init_utc=markers["first_init"], last_batch_clean_utc=markers["last_clean"],
        gameplay_trace_wall_seconds=trace_seconds, native_trace_init_count=markers["init_count"],
        native_trace_cleanup_count=markers["clean_count"], live_trace_capture_complete=trace_capture_complete,
        arena_run_elapsed_seconds=receipt["active_seconds"],
        wrapper_wall_seconds=wrapper_wall, native_units=measured["native_units"],
        simulation_ticks=measured["sim_ticks"],
        wrapper_seconds_per_unit=round(wrapper_wall / measured["native_units"], 6) if measured["native_units"] else None,
        trace_seconds_per_unit=round(trace_seconds / measured["native_units"], 6)
            if trace_seconds is not None and measured["native_units"] else None,
        setup=setup, stance=measured["stance"])
    report["completed"].append(entry)
    h.dump(progress_path, dict(status="running", updated_utc=utc_now(), next_index=index + 1,
        total=len(manifest["jobs"]), completed=report["completed"]))
    print(f"{spec['name']} verified: {spec.get('rounds')} rounds, {measured['native_units']} units, "
          f"wall {wrapper_wall}s, trace {trace_seconds}s", flush=True)


def main():
    h.require(len(sys.argv) == 2, "usage: run_serial_manifest.py manifest.json")
    manifest_path = (HERE / sys.argv[1]).resolve()
    h.require(manifest_path.is_relative_to(HERE), "Manifest must stay in the private harness folder")
    manifest = read(manifest_path)
    h.require(manifest.get("version") == 1 and manifest.get("jobs"), "Invalid serial manifest")
    progress_path = HERE / manifest["progress"]
    report_path = HERE / manifest["report"]
    h.require(not progress_path.exists() and not report_path.exists(), "Manifest already has progress/results")
    h.dump(progress_path, dict(status="running", started_utc=utc_now(), next_index=0,
        total=len(manifest["jobs"]), completed=[]))
    report = dict(status="running", manifest=str(manifest_path), ready_utc=manifest["ready_utc"], completed=[])
    for i, spec in enumerate(manifest["jobs"]):
        run_one(spec, manifest, i, report, progress_path)
    entries = report["completed"]
    h.dump(report_path, dict(status="validated serial manifest queue", manifest=str(manifest_path),
        completed=entries, total_rounds=sum(x.get("native_trace_init_count", 0) for x in entries),
        total_native_units=sum(x["native_units"] for x in entries),
        total_wrapper_wall_seconds=round(sum(x["wrapper_wall_seconds"] for x in entries), 2),
        total_arena_run_elapsed_seconds=round(sum(x["arena_run_elapsed_seconds"] for x in entries), 2),
        meaning="Queue-level run timing, server-ready timestamps and observed Lua trace span; no quality reduction or role claim."))
    h.dump(progress_path, dict(status="complete", ended_utc=utc_now(), total=len(entries), completed=entries,
        report=str(report_path)))
    print(f"serial manifest complete: {len(entries)} games", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        try:
            p = HERE / sys.argv[1]
            manifest = read(p)
            progress_path = HERE / manifest["progress"]
            state = read(progress_path) if progress_path.is_file() else dict(completed=[])
            state.update(status="stopped_on_failure", failed_utc=utc_now(), error=str(exc))
            h.dump(progress_path, state)
        except Exception:
            pass
        raise SystemExit(str(exc))
