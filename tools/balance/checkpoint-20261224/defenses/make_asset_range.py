from pathlib import Path
d = Path(r'C:/BALANCE_LAB\defenses')
src = d / 'arena_asset.lua'
out = d / 'arena_asset_range.lua'
assert not out.exists()
s = src.read_text(encoding='utf-8-sig')
s = s.replace('local firstDefenseHit, defenseDamage, nearestTower',
              'local firstDefenseHit, defenseDamage, nearestTower, minTowerSpacing')
old = '    print("ASSET_INIT "..ix..","..asset.Type..","..asset.Location.X..","..asset.Location.Y..","..asset.MaxHealth..","..nearestTower)'
new = '''    minTowerSpacing=999
    for i=1,#left do
        for j=i+1,#left do
            local dx=math.abs(left[i].Location.X-left[j].Location.X)
            local dy=math.abs(left[i].Location.Y-left[j].Location.Y)
            minTowerSpacing=math.min(minTowerSpacing,math.max(dx,dy))
        end
    end
    if minTowerSpacing==999 then minTowerSpacing=0 end
    print("ASSET_INIT "..ix..","..asset.Type..","..asset.Location.X..","..asset.Location.Y..","..asset.MaxHealth..","..nearestTower..","..minTowerSpacing)'''
assert old in s
s = s.replace(old, new)
old = '                print("DEFENSE_HIT "..ix..","..firstDefenseHit..","..by.Type..","..v.Type..","..d)'
new = '''                print("DEFENSE_HIT "..ix..","..firstDefenseHit..","..by.Type..","..v.Type..","..d..","..by.Location.X..","..by.Location.Y..","..v.Location.X..","..v.Location.Y)'''
assert old in s
s = s.replace(old, new)
old = '        print("ASSET_END "..ix..","..t..","..hp..","..assetHP0..","..firstAssetHurt..","..assetDamage..","..firstDefenseHit..","..defenseDamage..","..nearestTower)'
new = '''        local minDistance,withinOne,live=999,0,0
        for _,u in ipairs(right) do
            if u.IsInWorld and not u.IsDead then
                live=live+1
                local dx=math.max(asset.Location.X-u.Location.X,0,u.Location.X-(asset.Location.X+1))
                local dy=math.max(asset.Location.Y-u.Location.Y,0,u.Location.Y-(asset.Location.Y+2))
                local distance=math.max(dx,dy)
                minDistance=math.min(minDistance,distance)
                if distance<=1 then withinOne=withinOne+1 end
            end
        end
        if minDistance==999 then minDistance=-1 end
        print("ASSET_PATH "..ix..","..minDistance..","..withinOne..","..live)
        print("ASSET_END "..ix..","..t..","..hp..","..assetHP0..","..firstAssetHurt..","..assetDamage..","..firstDefenseHit..","..defenseDamage..","..nearestTower..","..minTowerSpacing)'''
assert old in s
s = s.replace(old, new)
out.write_text(s, encoding='utf-8')
src = d / 'powered_asset_arena.py'
out = d / 'powered_asset_arena_range.py'
assert not out.exists()
w = src.read_text(encoding='utf-8-sig').replace("arena_asset.lua", "arena_asset_range.lua")
w = w.replace(
    "init=re.findall(r'^ASSET_INIT (\\d+),([^,]+),(-?\\d+),(-?\\d+),(\\d+),(\\d+)$',log,re.M)",
    "init=re.findall(r'^ASSET_INIT (\\d+),([^,]+),(-?\\d+),(-?\\d+),(\\d+),(\\d+),(\\d+)$',log,re.M)")
w = w.replace(
    "end=re.findall(r'^ASSET_END (\\d+),(\\d+),(\\d+),(\\d+),(-?\\d+),(\\d+),(-?\\d+),(\\d+),(\\d+)$',log,re.M)",
    "end=re.findall(r'^ASSET_END (\\d+),(\\d+),(\\d+),(\\d+),(-?\\d+),(\\d+),(-?\\d+),(\\d+),(\\d+),(\\d+)$',log,re.M)")
needle = "    hits=re.findall(r'^ASSET_HIT (\\d+),(-?\\d+),([^,]+),(\\d+)$',log,re.M)"
assert needle in w
w = w.replace(needle, needle + "\n    paths=re.findall(r'^ASSET_PATH (\\d+),(-?\\d+),(\\d+),(\\d+)$',log,re.M)")
w = w.replace(
    "defense=re.findall(r'^DEFENSE_HIT (\\d+),(-?\\d+),([^,]+),([^,]+),(\\d+)$',log,re.M)",
    "defense=re.findall(r'^DEFENSE_HIT (\\d+),(-?\\d+),([^,]+),([^,]+),(\\d+),(-?\\d+),(-?\\d+),(-?\\d+),(-?\\d+)$',log,re.M)")
w = w.replace("assert len(init)==len(expected_fixtures)==len(end),'protected-asset event count mismatch'",
              "assert len(init)==len(expected_fixtures)==len(end)==len(paths),'protected-asset event count mismatch'")
w = w.replace("    by_hit={int(x[0]):x for x in hits}\n    by_defense={int(x[0]):x for x in defense}",
              "    by_hit={int(x[0]):x for x in hits}\n    by_defense={int(x[0]):x for x in defense}\n    by_path={int(x[0]):x for x in paths}")
w = w.replace("for i,(start,finish,fixture_row,receipt) in enumerate(zip(init,end,expected_fixtures,receipts),1):",
              "for i,(start,finish,pathrow,fixture_row,receipt) in enumerate(zip(init,end,paths,expected_fixtures,receipts),1):")
w = w.replace("            defense_hit=dict(ticks=int(hit[1]),source=hit[2],target=hit[3],damage=int(hit[4]))",
              "            sx,sy,tx,ty=map(int,hit[5:9])\n            import math\n            defense_hit=dict(ticks=int(hit[1]),source=hit[2],target=hit[3],damage=int(hit[4]),\n                source_cell=[sx,sy],target_cell=[tx,ty],distance_cells=round(math.hypot(sx-tx,sy-ty),2))")
w = w.replace("            hp_start=int(start[4]),nearest_tower_cells=int(start[5]),hp_end=e[1],ticks=e[0],",
              "            hp_start=int(start[4]),nearest_tower_cells=int(start[5]),minimum_tower_spacing=int(start[6]),hp_end=e[1],ticks=e[0],")
w = w.replace("            first_defense_damage_ticks=e[5] if e[5]>=0 else None,total_defense_damage=e[6])",
              "            first_defense_damage_ticks=e[5] if e[5]>=0 else None,total_defense_damage=e[6],\n            closest_enemy_cells=int(pathrow[1]),attackers_within_one_cell=int(pathrow[2]),live_attackers_at_end=int(pathrow[3]),\n            minimum_tower_spacing_end=e[8])")
out.write_text(w, encoding='utf-8')
print('created', d / 'arena_asset_range.lua', d / 'powered_asset_arena_range.py')
