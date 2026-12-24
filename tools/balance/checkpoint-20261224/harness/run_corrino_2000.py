"""Run a same-seed Corrino extension at 2000 ticks, with an explicit timeout status."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked

HERE = Path(__file__).resolve().parent
SOURCE_PLAN = HERE / "corrino-extended-01-mixed-plan"
PLAN_DIR = HERE / "corrino-extended-01-2000-plan"
CONTROL = HERE / "corrino-extended-01-candidate-seed-880201"
OUT = HERE / "corrino-extended-01-candidate-2000-seed-880201"
DEV = HERE / "corrino-01-candidate-dev-v2"
SEED = 880201
CAP = 2000
EXPECTED_RULES = "37089fc4e67837f9"
RECORDS = []
PLAN_SHA = ""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_plan():
    source, source_sha = h.read_plan(SOURCE_PLAN)
    h.require(len(source["batches"]) == 1 and len(source["batches"][0]["records"]) == 48,
              "Unexpected 1250-tick control plan")
    if PLAN_DIR.exists():
        prepared, prepared_sha = h.read_plan(PLAN_DIR)
        h.require(prepared.get("source_plan_sha256") == source_sha and prepared.get("cap_ticks") == CAP,
                  "Existing 2000 plan has unexpected source or cap")
        h.require(len(prepared["batches"]) == 1 and
                  all(r.get("cap_ticks") == CAP for r in prepared["batches"][0]["records"]),
                  "Existing 2000 plan does not carry every per-record cap")
        for before, after in zip(source["batches"][0]["records"], prepared["batches"][0]["records"]):
            h.require(before == {k: v for k, v in after.items() if k != "cap_ticks"},
                      "Existing 2000 plan changed a case outside the cap")
        return prepared, prepared_sha, source_sha
    for record in source["batches"][0]["records"]:
        record["cap_ticks"] = CAP
    source["source_plan_sha256"] = source_sha
    source["cap_ticks"] = CAP
    source["sha256"] = h.digest(source)
    PLAN_DIR.mkdir()
    h.dump(PLAN_DIR / "plan.json", source)
    return source, source["sha256"], source_sha


def build_template():
    template = (HERE / "arena_mixed_pursuit.lua").read_text(encoding="utf-8")
    stop = "if a==0 or b==0 or t>=1250 then"
    phase = 'local phase=t>=1250 and "TIMEOUT" or "END"'
    h.require(template.count(stop) == template.count(phase) == 1, "Unexpected original cap template")
    template = template.replace(stop, "if a==0 or b==0 or t>=2000 then")
    template = template.replace(phase,
        'local phase=(t>=2000 and a>0 and b>0) and "TIMEOUT" or "END"')
    h.require(template.count("started=DateTime.GameTime; active=true") == 1,
              "Could not place per-round cap record")
    template = template.replace("started=DateTime.GameTime; active=true",
        'print("TRACE_CAP "..ix..",2000"); started=DateTime.GameTime; active=true')
    finish = "trace_time(phase,t); trace_closest(phase,t); trace_positions(phase,t)"
    h.require(template.count(finish) == 1, "Could not place per-round terminal status")
    template = template.replace(finish,
        'print("TRACE_FINAL_STATUS "..ix..","..phase..",2000,"..t..","..a..","..b); '
        "trace_time(phase,t); trace_closest(phase,t); trace_positions(phase,t)")
    h.require("t>=1250" not in template and template.count("t>=2000") == 2,
              "Rendered template does not use exactly the 2000-tick cap and status")
    h.require('print("BATCH_END "..ix..","..t..","..a..",' in template,
              "BATCH_END numeric event was changed")
    return template


TEMPLATE = ""


def render(cases, rooms=1):
    h.require(rooms == 1, "Corrino extension uses a serial owner map")
    h.require(len(cases) == len(RECORDS) == 48, "Unexpected Corrino 2000 fixture count")
    traced = []
    for case, record in zip(cases, RECORDS):
        h.require(case == m.fixture(record), "A/B base fixture or order changed")
        h.require(record.get("cap_ticks") == CAP, "Record cap is not 2000")
        traced.append(case + ["AttackAnything", "AttackAnything"])
    return TEMPLATE.replace("FIXTURES", json.dumps(traced).replace("[", "{").replace("]", "}"))


def parse_2000(log, records):
    lines = [line for line in log.splitlines() if line.startswith("BATCH_")]
    pos, last = 0, -1

    def take(kind):
        nonlocal pos
        h.require(pos < len(lines) and lines[pos].startswith(kind + " "), f"Missing {kind} at {pos}")
        line = lines[pos]
        pos += 1
        return line[len(kind) + 1:].split(",")

    output = []
    for i in range(len(records) + 1):
        index, start, end, x, y = map(int, take("BATCH_CLEAN"))
        h.require(index == i + 1 and end - start == 5 and start > last and x == y == 0,
                  "Invalid cleanup proof")
        last = end
        if i == len(records):
            break
        r = records[i]
        cap = int(r["cap_ticks"])
        h.require(cap == CAP, f"Unexpected record cap in round {i + 1}")
        index, n, hp, m_count, enemy_hp, z, ez = map(int, take("BATCH_INIT"))
        h.require((index, n, hp, m_count, enemy_hp) ==
                  (i + 1, r["count"], r["hp"] * r["count"], r["enemy_count"],
                   r["enemy_hp"] * r["enemy_count"]), f"Invalid start strength in round {i + 1}")
        h.require((z > 0) == (r["kind"] == "air") and (ez > 0) == (r["enemy_kind"] == "air"),
                  f"Invalid altitude in round {i + 1}")
        index, ticks, alive_a, hp_a, alive_b, hp_b, hurt_a, hurt_b, loss_a, loss_b = map(int, take("BATCH_END"))
        h.require(index == i + 1 and 0 <= ticks <= cap and
                  (not alive_a or not alive_b or ticks == cap), f"Premature round {i + 1} result")
        for alive, health, count, maximum, first, killed in (
                (alive_a, hp_a, n, hp, hurt_a, loss_a),
                (alive_b, hp_b, m_count, enemy_hp, hurt_b, loss_b)):
            h.require(0 <= alive <= count and (alive > 0) == (health > 0) and
                      0 <= health <= maximum and -1 <= first <= ticks and -1 <= killed <= ticks and
                      (alive == count) == (killed == -1) and (first != -1 or health == maximum),
                      f"Invalid result health in round {i + 1}")
        if alive_a and alive_b:
            h.require(ticks == cap, f"Both sides alive before timeout in round {i + 1}")
        outcome = "timeout" if alive_a and alive_b and ticks == cap else \
                  "won" if alive_a and not alive_b else \
                  "lost" if alive_b and not alive_a else "mutual"
        output.append(dict(round=i + 1, ticks=ticks, survived=alive_a, enemy_survived=alive_b,
            hp=hp_a, enemy_hp=hp_b, first_hurt=hurt_a, enemy_first_hurt=hurt_b,
            first_loss=loss_a, enemy_first_loss=loss_b,
            hp_pct=round(100 * hp_a / hp, 3), enemy_hp_pct=round(100 * hp_b / enemy_hp, 3),
            outcome=outcome, cap_ticks=cap,
            final_status="timeout" if outcome == "timeout" else "elimination"))
    h.require(pos == len(lines), "Extra batch events")
    return output


def validate(args, original_validate):
    original_validate(args)
    setup, control_setup = h.load(OUT / "setup.json"), h.load(CONTROL / "setup.json")
    h.require(setup["cap_ticks"] == CAP and setup["seed"] == control_setup["seed"] == SEED,
              "Recorded cap or seed mismatch")
    h.require(setup["fixtures_sha256"] == control_setup["fixtures_sha256"],
              "Same-seed A/B fixture mismatch")
    h.require(setup["factions"] == control_setup["factions"], "Owner factions differ from control")
    h.require(setup["rules_hash"] == control_setup["rules_hash"] == EXPECTED_RULES and
              setup["dll_hash"] == control_setup["dll_hash"], "Runtime differs from 1250 control")
    h.require({k: v for k, v in setup["map_hashes"].items() if k != "test.lua"} ==
              {k: v for k, v in control_setup["map_hashes"].items() if k != "test.lua"},
              "Map differs outside the cap-controlled test script")
    receipt = h.load(OUT / "receipt.json")
    log = (Path(receipt["support"]) / "Logs" / "lua.log").read_text(encoding="utf-8-sig")
    caps = [line for line in log.splitlines() if line.startswith("TRACE_CAP ")]
    statuses = [line for line in log.splitlines() if line.startswith("TRACE_FINAL_STATUS ")]
    h.require(len(caps) == len(statuses) == len(RECORDS) == 48, "Missing per-round cap/status trace")
    for i, (cap_line, status_line) in enumerate(zip(caps, statuses), 1):
        h.require(cap_line == f"TRACE_CAP {i},2000", "Wrong emitted cap record")
        _, data = status_line.split(" ", 1)
        index, status, cap, ticks, alive_a, alive_b = data.split(",")
        index, cap, ticks, alive_a, alive_b = map(int, (index, cap, ticks, alive_a, alive_b))
        h.require(index == i and cap == CAP and 0 <= ticks <= CAP, "Bad terminal status record")
        timed_out = ticks == CAP and alive_a > 0 and alive_b > 0
        h.require((status == "TIMEOUT") == timed_out, "Timeout status does not match both live teams")
        h.require(status in ("TIMEOUT", "END"), "Unknown terminal status")
    h.dump(OUT / "cap-validation.json", dict(status="verified", cap_ticks=CAP,
        timeout_definition="both sides still alive at cap; elimination at the cap remains END",
        caps=len(caps), terminal_statuses=len(statuses),
        matched_control=str(CONTROL), plan_sha256=PLAN_SHA, seed=SEED,
        fixtures_sha256=setup["fixtures_sha256"], test_lua_sha256=setup["map_hashes"]["test.lua"]))
    rows = h.load(OUT / "actor_receipts.json")
    h.require(len(rows) == 48 and all(r["result"]["cap_ticks"] == CAP for r in rows),
              "Actor receipt cap fields missing")
    print(f"2000-tick cap/status verified: 48 rounds, {sum(r['result']['outcome']=='timeout' for r in rows)} timeouts")


def main():
    global RECORDS, PLAN_SHA, TEMPLATE
    locked.configure()
    base_validate = h.validate
    h.validate = lambda run_args: validate(run_args, base_validate)
    h.parse_events = parse_2000
    h.render = render
    plan, PLAN_SHA, source_sha = prepare_plan()
    RECORDS = plan["batches"][0]["records"]
    h.require(len(RECORDS) == 48 and all(r["cap_ticks"] == CAP for r in RECORDS),
              "2000-tick per-record caps missing")
    TEMPLATE = build_template()
    cases = [m.fixture(record) for record in RECORDS]
    emitted = render(cases)
    h.require("t>=2000" in emitted and "t>=1250" not in emitted and
              "TRACE_FINAL_STATUS" in emitted and "TRACE_CAP" in emitted,
              "2000 cap/status missing from rendered Lua")
    h.require(emitted.count('print("BATCH_END "..ix..","..t..","..a..",') == 1,
              "Numeric BATCH_END was not preserved")

    h.require(not OUT.exists(), "2000-tick output exists; refusing to overwrite")
    h.arena.DEV = DEV.resolve()
    h._fingerprint = h._stat = None
    rules_hash, dll_hash = h.checked_fingerprint()
    h.require(rules_hash == EXPECTED_RULES, "Corrino candidate runtime fingerprint changed")
    control_setup = h.load(CONTROL / "setup.json")
    h.require(control_setup["seed"] == SEED and control_setup["rules_hash"] == rules_hash and
              control_setup["dll_hash"] == dll_hash, "1250 control runtime or seed mismatch")
    control_plan, control_sha = h.read_plan(SOURCE_PLAN)
    c_records = control_plan["batches"][0]["records"]
    h.require(len(c_records) == len(RECORDS) == 48, "Control/candidate record count mismatch")
    for before, after in zip(c_records, RECORDS):
        h.require(before == {k: v for k, v in after.items() if k != "cap_ticks"},
                  "Matched 48-case plan changed outside the cap")
    h.require([m.fixture(r) for r in c_records] == cases, "Fixture/order differs from 1250 control")

    preflight = dict(status="verified before launch", source_plan_sha256=control_sha,
        plan_sha256=PLAN_SHA, cases=len(RECORDS), rounds=48, seed=SEED, cap_ticks=CAP,
        rules_hash=rules_hash, dll_hash=dll_hash, fixture_sha256=h.digest(cases),
        test_lua_sha256=hashlib.sha256(emitted.encode("utf-8")).hexdigest(),
        template_replacements=dict(stop="t>=2000", timeout_status="both alive at cap",
                                  eliminated_at_cap_status="END", batch_end="numeric fields unchanged"))
    h.dump(HERE / "corrino-extended-01-2000-preflight.json", preflight)

    old_dump = h.dump
    def dump_with_cap(path, value):
        target = Path(path)
        if target.resolve() == (OUT / "setup.json").resolve():
            value = dict(value, cap_ticks=CAP, timeout_status="TIMEOUT only when both teams survive at cap")
        old_dump(path, value)
    h.dump = dump_with_cap

    original_match = h.arena.runner.run_match
    def guarded_match(*match_args, **match_kwargs):
        map_path = OUT / "variants" / h.arena.VARIANT / "test.lua"
        setup = h.load(OUT / "setup.json")
        actual = map_path.read_text(encoding="utf-8")
        actual_sha = hashlib.sha256(actual.encode("utf-8")).hexdigest()
        h.require(actual == emitted and actual_sha == preflight["test_lua_sha256"],
                  "Emitted test.lua differs from the checked 2000-cap render")
        h.require(setup.get("cap_ticks") == CAP and setup["seed"] == SEED and
                  setup["plan_sha256"] == PLAN_SHA, "Setup does not record 2000 cap before launch")
        launch_manifest = dict(status="verified immediately before launch", output=str(OUT),
            test_lua=str(map_path), test_lua_sha256=actual_sha, plan_sha256=PLAN_SHA,
            source_plan_sha256=control_sha, seed=SEED, cap_ticks=CAP,
            record_caps=sorted({r["cap_ticks"] for r in RECORDS}), rules_hash=rules_hash, dll_hash=dll_hash)
        old_dump(OUT / "launch-preflight.json", launch_manifest)
        print(f"PRELAUNCH cap 2000 verified: {map_path} sha256={actual_sha}", flush=True)
        return original_match(*match_args, **match_kwargs)
    h.arena.runner.run_match = guarded_match

    h.run(SimpleNamespace(plan=PLAN_DIR, batch=0, seed=SEED, out=OUT, rooms=1))
    receipt = h.load(OUT / "receipt.json")
    print(f"validated 48 Corrino 2000-cap cases; {receipt['active_seconds']} active seconds; output {OUT}")


if __name__ == "__main__":
    main()
