from pathlib import Path
p=Path(r'C:/BALANCE_LAB\economy\prepare_fusion01_probe_20261224T0528Z.py')
s=p.read_text(encoding='utf-8')
needle='  pobj = p.AddPrimaryObjective("Check the Fusion Reactor research path")'
insert='''  local ownedP, ownedQ = 0, 0
  for _, a in ipairs(p.GetActors()) do if a.Type ~= "player" then ownedP = ownedP + 1 end end
  for _, a in ipairs(q.GetActors()) do if a.Type ~= "player" then ownedQ = ownedQ + 1 end end
  if ownedP ~= 0 or ownedQ ~= 0 then
    print("[FUSION01] end success=false reason=initial-owned-actors p=" .. ownedP .. " q=" .. ownedQ)
    return
  end
  local clear, cells = 0, 0
  for y = 4, 30 do
    for x = 4, 58 do
      cells = cells + 1
      if Map.TerrainType(CPos.New(x, y)) == "Clear" then clear = clear + 1 end
    end
  end
  if clear ~= cells then
    print("[FUSION01] end success=false reason=fixture-terrain-clear-count-" .. clear .. "-of-" .. cells)
    return
  end
'''
if s.count(needle)!=1: raise SystemExit('objective guard anchor missing')
s=s.replace(needle,insert+needle)
old='  log("players p=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " q=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot) .. " reactor-count={count}")'
new='  log("players p=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " q=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot) .. " reactor-count={count} initial-owned=0 terrain-clear=1485/1485")'
if s.count(old)!=1: raise SystemExit('identity log anchor missing')
s=s.replace(old,new)
p.write_text(s,encoding='utf-8')
print('patched',p.stat().st_size)
