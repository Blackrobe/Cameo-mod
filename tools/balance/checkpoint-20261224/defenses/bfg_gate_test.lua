local mode = "BFG_MODE_PLACEHOLDER"
local ix, active, p, q, objective, bfg, target, started
local firstTargetDamage, totalBfgDamage, supportActivated, activationTick
local bfgStartHP, targetStartHP

WorldLoaded = function()
    p = Player.GetPlayer("Player")
    q = Player.GetPlayer("Opponent")
    objective = p.AddPrimaryObjective("Measure BFG support power gating.")
    print("BFG_TEST_MODE " .. mode)

    if string.lower(p.Faction) ~= "td_gdi" or string.lower(q.Faction) ~= "steelconsortium" then
        print("BFG_FACTION_FAIL " .. p.Faction .. "," .. q.Faction)
        p.MarkFailedObjective(objective)
        return
    end
    print("BFG_FACTION_OK " .. string.lower(p.Faction) .. "," .. string.lower(q.Faction))

    Actor.Create("NUKE", true, { Owner = p, Location = CPos.New(8, 8) })
    for i = 1, 4 do
        Actor.Create("steelconsortium_consortiumpowerplant", true,
            { Owner = q, Location = CPos.New(8 + 6 * i, 8) })
    end
    target = Actor.Create("td_gdi_barracks", true,
        { Owner = p, Location = CPos.New(44, 40) })

    if not target or target.Health ~= target.MaxHealth then
        print("BFG_SETUP_FAIL")
        p.MarkFailedObjective(objective)
        return
    end

    Trigger.AfterDelay(5, function()
        if not target.IsInWorld or target.IsDead then
            print("BFG_SETUP_FAIL delayed-init")
            p.MarkFailedObjective(objective)
            return
        end
        bfg = Actor.Create("steelconsortium_bfg10000", true,
            { Owner = q, Location = CPos.New(40, 40) })
        if not bfg or bfg.Health ~= bfg.MaxHealth then
            print("BFG_SETUP_FAIL bfg-create")
            p.MarkFailedObjective(objective)
            return
        end
        firstTargetDamage = -1
        totalBfgDamage = 0
        supportActivated = 0
        activationTick = -1
        started = DateTime.GameTime
        Trigger.OnSupportPowerActivated(bfg, function(self, orderName)
            supportActivated = supportActivated + 1
            activationTick = DateTime.GameTime - started
            print("BFG_SUPPORT_ACTIVATED " .. orderName .. "," .. activationTick)
        end)
        Trigger.OnDamaged(target, function(v, by, damage)
            if damage <= 0 then return end
            if firstTargetDamage < 0 then firstTargetDamage = DateTime.GameTime - started end
            if not by or by.Type ~= "steelconsortium_bfg10000" then
                print("BFG_OTHER_TARGET_HIT " .. (DateTime.GameTime - started) .. "," .. damage .. "," .. (by and by.Type or "unknown"))
                return
            end
            totalBfgDamage = totalBfgDamage + damage
            print("BFG_TARGET_HIT " .. (DateTime.GameTime - started) .. "," .. damage .. "," .. by.Type)
        end)
        if p.PowerState ~= "Normal" or q.PowerState ~= "Normal" then
            print("BFG_POWER_FAIL " .. p.PowerState .. "," .. q.PowerState .. "," ..
                p.PowerProvided .. "," .. p.PowerDrained .. "," .. q.PowerProvided .. "," .. q.PowerDrained)
            p.MarkFailedObjective(objective)
            return
        end
        print("BFG_POWER_OK " .. p.PowerProvided .. "," .. p.PowerDrained .. "," .. p.PowerState .. "," ..
            q.PowerProvided .. "," .. q.PowerDrained .. "," .. q.PowerState)
        bfgStartHP = bfg.Health
        targetStartHP = target.Health
        started = DateTime.GameTime
        active = true
        print("BATCH_CLEAN 1,0,5,0,0")
        print("BATCH_INIT 1,1," .. bfgStartHP .. ",1," .. targetStartHP .. ",0,0")
    end)
end

Tick = function()
    if not active then return end
    local elapsed = DateTime.GameTime - started
    local bfgAlive = bfg.IsInWorld and not bfg.IsDead
    local targetAlive = target.IsInWorld and not target.IsDead
    if elapsed >= 1250 or not bfgAlive or (not targetAlive and elapsed >= 10) then
        local bfgHP = bfgAlive and bfg.Health or 0
        local targetHP = targetAlive and target.Health or 0
        local bfgCount = bfgAlive and 1 or 0
        local targetCount = targetAlive and 1 or 0
        local bfgLoss = bfgAlive and -1 or elapsed
        local targetLoss = targetAlive and -1 or elapsed
        local bfgFirst = bfgHP < bfgStartHP and 0 or -1
        local targetFirst = firstTargetDamage >= 0 and firstTargetDamage or -1
        print("BATCH_END 1," .. elapsed .. "," .. bfgCount .. "," .. bfgHP .. "," .. targetCount .. "," ..
            targetHP .. "," .. bfgFirst .. "," .. targetFirst .. "," .. bfgLoss .. "," .. targetLoss)
        print("BFG_TEST_RESULT " .. mode .. "," .. supportActivated .. "," .. activationTick .. "," ..
            totalBfgDamage .. "," .. targetStartHP .. "," .. targetHP)
        print("BATCH_CLEAN 2," .. elapsed .. "," .. (elapsed + 5) .. ",0,0")
        active = false
        p.MarkCompletedObjective(objective)
    end
end
