from pathlib import Path
p=Path(r'C:/BALANCE_LAB\economy\run_palace_airstrike_probe_20261224T0504Z.py')
s=p.read_text(encoding='utf-8')
repls=[
('''actorAt("atreides_windtrap", p, powerCell)
  actorAt("atreides_palace", p, palaceCell)
  target = actorAt("harkonnen_windtrap", q, targetCell)
  palace = p.GetActorsByType("atreides_palace")[1]''','''actorAt("atreides_windtrap", p, powerCell)
  palace = actorAt("atreides_palace", p, palaceCell)
  target = actorAt("harkonnen_windtrap", q, targetCell)'''),
('''            local c = CPos.New(x, y)
            table.insert(powerCells, c)
            if #powerCells >= 7 then break end''','''            local spaced = true
            for _, prior in ipairs(powerCells) do
              if math.abs(x - prior.X) < 5 and math.abs(y - prior.Y) < 5 then spaced = false; break end
            end
            if spaced then table.insert(powerCells, CPos.New(x, y)) end
            if #powerCells >= 7 then break end'''),
('interceptHit, interceptDown, interceptPassCount, interceptExitCount = 0, 0, 0, 0','interceptHit, interceptDown, interceptPassCount, interceptExitCount = {}, {}, 0, 0'),
('''    if passed[i] then passCount = passCount + 1 end
    if removed[i] and plane.Health > 0 then exitCount = exitCount + 1 end
    if removed[i] and plane.Health <= 0 then downCount = downCount + 1 end
    if intercepting and interceptHit[i] then hitCount = hitCount + 1 end''','''    if passed[i] then passCount = passCount + 1 end
    if intercepting and interceptHit[i] then hitCount = hitCount + 1 end'''),
]
for old,new in repls:
    if old not in s: raise SystemExit('pattern not found: '+old[:80])
    s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8')
print('patched',p)
