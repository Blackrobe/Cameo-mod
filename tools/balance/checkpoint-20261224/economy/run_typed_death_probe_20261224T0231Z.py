from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys, time
source = Path(r"C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy")
sys.path.insert(0, str(source / "tools" / "ai"))
import run_ai_match_batch as duel
root = Path(r"C:/BALANCE_LAB")
runtime = root / "economy/runtime-harkonnen-candidate-20261224T0210Z"
output = root / "economy/death-siblings-probe-20261224T0231Z"
output.mkdir(parents=True, exist_ok=False)
tag = "death-siblings-typed-20261224T0231Z"
duel.REPO_ROOT = source
duel.DEFAULT_MAP = source / "mods/cameo/maps/_ra_a-nuclear-winter.oramap"
duel.TEMPLATE_MAP = source / "mods/cameo/maps/ai_duel_gate_20260928"
duel.UNIT_GROUP_SEARCH = (source / "mods/cameo/rules", source / "mods/cameo/ContentPacks")
variant = output / "variants" / tag
matchup = {"side_a": {"faction": "atreides", "bot": "hard"}, "side_b": {"faction": "harkonnen", "bot": "hard"}, "variant": tag}
duel.write_variant_from_oramap(duel.DEFAULT_MAP, variant, matchup, 1)
rules = variant / duel.HARNESS_RULES_NAME
text = rules.read_text(encoding="utf-8")
if not text.startswith("World:"):
    raise ValueError("Unexpected generated death fixture rules")
text = text.replace("World:", "World:\n\tLuaScript:\n\t\tScripts: death_siblings_probe.lua", 1)
rules.write_text(text, encoding="utf-8")
script_text = '''local p, q, objective, objectiveQ, targets, killedAt, done
WorldLoaded = function()
  p = Player.GetPlayer("Multi0")
  q = Player.GetPlayer("Multi1")
  objective = p.AddPrimaryObjective("Typed death sequence probe")
  objectiveQ = q.AddPrimaryObjective("Typed death sequence probe opponent")
  targets = {
    { name = "ordos_facedancer", actor = Actor.Create("ordos_facedancer", true, { Owner = p, Location = CPos.New(48, 48) }), damage = "SmallExplosionDeath" },
    { name = "ts_nod_engineer", actor = Actor.Create("ts_nod_engineer", true, { Owner = p, Location = CPos.New(52, 48) }), damage = "SmallExplosionDeath" },
    { name = "moebius", actor = Actor.Create("moebius", true, { Owner = p, Location = CPos.New(56, 48) }), damage = "ElectricityDeath" },
    { name = "chan", actor = Actor.Create("chan", true, { Owner = p, Location = CPos.New(60, 48) }), damage = "ElectricityDeath" },
    { name = "harkonnen_sardaukar", actor = Actor.Create("harkonnen_sardaukar", true, { Owner = q, Location = CPos.New(64, 48) }), damage = "SmallExplosionDeath" }
  }
  print("[DEATH-PROBE] created=" .. #targets)
end
Tick = function()
  if not killedAt and DateTime.GameTime >= 2 then
    for _, spec in ipairs(targets) do spec.actor.Kill(spec.damage) end
    killedAt = DateTime.GameTime
    print("[DEATH-PROBE] typed-kills-issued tick=" .. killedAt)
  elseif killedAt and not done and DateTime.GameTime >= killedAt + 10 then
    local allDead = true
    local states = {}
    for _, spec in ipairs(targets) do
      local dead = spec.actor.IsDead
      allDead = allDead and dead
      table.insert(states, spec.name .. "=" .. tostring(dead))
    end
    done = true
    print("[DEATH-PROBE] result=" .. table.concat(states, ","))
    q.MarkFailedObjective(objectiveQ)
    p.MarkFailedObjective(objective)
  end
end
'''
(variant / "death_siblings_probe.lua").write_text(script_text, encoding="utf-8")
leaf = duel.prepare_match_support(output, output / "variants", tag, 1, 0, 1, "dev")
args = ["Game.Mod=cameo-dev", "Sound.Device=none", "Game.Platform=Null",
        f"Engine.EngineDir={runtime}", f"Engine.ModSearchPaths={runtime / 'mods'}",
        f"Engine.SupportDir={leaf}", f"Launch.Map={tag}", f"Launch.Benchmark={duel.BENCHMARK_PREFIX}"]
def sha(path): return hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
sequence_hashes = {
    "ordos_sequences": sha(runtime / "mods/cameo/ContentPacks/D2k/Ordos/yaml/sequences.yaml"),
    "tiberiansun_sequences": sha(runtime / "mods/cameo/sequences/tiberiansun.yaml"),
    "civilian_sequences": sha(runtime / "mods/cameo/sequences/civilian.yaml"),
    "harkonnen_infantry": sha(runtime / "mods/cameo/ContentPacks/D2k/Harkonnen/yaml/infantry.yaml"),
}
started = datetime.now(timezone.utc).isoformat()
wall = time.monotonic()
code, console, status = duel.run_match(runtime / "OpenRA.exe", runtime, args, 300, leaf / "Logs" / "debug.log", 120)
elapsed = round(time.monotonic() - wall, 2)
(output / "console.log").write_text(console, encoding="utf-8")
logs = leaf / "Logs"
exceptions = sorted(p.name for p in logs.glob("exception-*.log"))
debug = (logs / "debug.log").read_text(encoding="utf-8", errors="replace") if (logs / "debug.log").exists() else ""
marker = "[DEATH-PROBE] result=ordos_facedancer=true,ts_nod_engineer=true,moebius=true,chan=true,harkonnen_sardaukar=true"
proof = {
    "started_utc": started, "fixture": tag, "runtime": str(runtime),
    "sequence_and_actor_sha256": sequence_hashes, "exit_code": code, "status": status,
    "elapsed_seconds": elapsed, "exceptions": exceptions,
    "result_marker_found": marker in debug or marker in console,
    "logs": str(logs), "typed_targets": {
      "ordos_facedancer": "SmallExplosionDeath", "ts_nod_engineer": "SmallExplosionDeath",
      "moebius": "ElectricityDeath", "chan": "ElectricityDeath",
      "harkonnen_sardaukar": "SmallExplosionDeath"
    }
}
(output / "proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
print(json.dumps(proof, indent=2), flush=True)
if code != 0 or status != "ok" or exceptions or not proof["result_marker_found"]:
    raise RuntimeError(f"Typed death probe invalid: {output}")