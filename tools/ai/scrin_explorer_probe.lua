-- Diagnostic only: force a transform without changing normal bot decisions.
local player, objective, started, explorer, deployed, finished
local attempts = 0

WorldLoaded = function()
    player = Player.GetPlayer("Multi0")
    objective = player.AddPrimaryObjective("End the Explorer observation")
    started = DateTime.GameTime
end

Tick = function()
    local t = DateTime.GameTime - started
    if t >= 2000 and t % 250 == 0 and not deployed and attempts < 4 then
        if explorer and not explorer.IsDead then explorer.Destroy() end
        attempts = attempts + 1
        local home = player.HomeLocation
        local cell = CPos.New(home.X + 4 + attempts, home.Y - 2)
        if Map.TerrainType(cell) == "Clear" and
            #Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.FromCells(1)) == 0 then
            explorer = Actor.Create("scrin_explorer", true, { Owner = player, Location = cell })
            print("EXPLORER_PROBE created attempt=" .. attempts .. " tick=" .. t)
            Trigger.AfterDelay(5, function()
                if explorer and not explorer.IsDead then explorer.Deploy() end
            end)
        end
    end
    if not deployed and t >= 2000 and #player.GetActorsByType("scrin_outpost") > 0 then
        deployed = true
        print("EXPLORER_PROBE outpost observed tick=" .. t)
    end
    if t >= __HORIZON__ and not finished then
        finished = true
        print("EXPLORER_PROBE end attempts=" .. attempts .. " deployed=" .. tostring(deployed == true))
        player.MarkFailedObjective(objective)
    end
end
