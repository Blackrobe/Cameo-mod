-- Direct structure siege with optional, stationary infantry screen.
local cases = {{"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 4, 1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "open", 0, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 4, -1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "open", 0, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 12, 1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "open", 0, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 12, -1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "open", 0, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 4, 1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "screen", 5, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 4, -1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "screen", 5, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 12, 1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "screen", 5, 120000, 16000, 18750}, {"scrin_disintegrator", 8, "ts_nod_powerplant", 1, 12, -1, "inf", "fixed", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "screen", 5, 120000, 16000, 18750}}
local ix, active, halted, left, screen, target, p, q, objective, started
local firstA, firstTarget, lostA, lostTarget, firstScreen
local targetMax, previousTargetHP, screenStartHP, directOrders
local function fail(reason)
    if halted then return end
    halted=true; active=false
    print("BATCH_FAIL "..ix..","..reason)
    if p and objective then p.MarkFailedObjective(objective) end
end
local function state(us)
    local n,h,hurt=0,0,false
    for _,u in ipairs(us) do
        if u.IsDead or not u.IsInWorld then hurt=true
        else n=n+1; h=h+u.Health; if u.Health<u.MaxHealth then hurt=true end end
    end
    return n,h,hurt
end
local function hp_list(us)
    local x={}
    for i,u in ipairs(us) do
        if u.IsDead or not u.IsInWorld then x[i]=0 else x[i]=u.Health end
    end
    return table.concat(x,",")
end
local function positions(us)
    local x={}
    for i,u in ipairs(us) do
        if u.IsDead or not u.IsInWorld then x[i]=i..":dead"
        else x[i]=i..":"..u.CenterPosition.X..":"..u.CenterPosition.Y end
    end
    return table.concat(x,";")
end
local function clear()
    local n=0
    for _,u in ipairs(Map.ActorsInWorld) do
        if u.IsInWorld and not u.IsDead and u.HasProperty("Health") then
            n=n+1; u.Stop(); u.Destroy()
        end
    end
    return n
end
local function team(name,n,x,y,owner,face)
    local us={}
    local side=(x<48 and -1 or 1)
    for i=1,n do
        local col=x+side*math.floor((i-1)/7)
        local row=y+((i-1)%7-math.floor(math.min(n,7)/2))
        local u=Actor.Create(name,true,{Owner=owner,Location=CPos.New(col,row),Facing=face})
        if u.HasProperty("Stance") then u.Stance="HoldFire" end
        us[i]=u
    end
    return us
end
local function set_stance(us,wanted)
    local n=0
    for _,u in ipairs(us) do
        if not u.IsInWorld or u.IsDead or not u.HasProperty("Stance") then return false end
        u.Stance=wanted
        if u.Stance~=wanted then return false end
        n=n+1
    end
    return n
end
local function begin()
    if halted then return end
    ix=ix+1
    if ix>#cases then p.MarkFailedObjective(objective); return end
    local c=cases[ix]
    local ownerA=Player.GetPlayer(c[9]); local ownerB=Player.GetPlayer(c[10])
    if not ownerA or not ownerB or ownerA.Faction~=c[11] or ownerB.Faction~=c[12] then
        fail("owner-faction"); return
    end
    print("OWNER_OK "..ix..","..ownerA.Faction..","..ownerB.Faction)
    local x1,x2=48-c[5]*c[6]/2,48+c[5]*c[6]/2
    local face=x1<x2 and Angle.East or Angle.West
    left=team(c[1],c[2],x1,48,ownerA,face)
    target=Actor.Create(c[3],true,{Owner=ownerB,Location=CPos.New(x2,48)})
    screen={}
    if c[14]>0 then
        local screenX=x2+(x1<x2 and -2 or 2)
        local screenFace=x1<x2 and Angle.West or Angle.East
        screen=team("ts_nod_lightinfantry",c[14],screenX,48,ownerB,screenFace)
    end
    Trigger.AfterDelay(1,function()
        if halted then return end
        local a,ah=state(left)
        local sn,sh=state(screen)
        if a~=c[2] or ah~=c[2]*c[17] or not target or not target.IsInWorld or target.IsDead then
            fail("invalid-initial-state"); return
        end
        for _,u in ipairs(left) do
            if not u.IsInWorld or u.IsDead or u.Health~=c[17] or not u.HasProperty("Stance") or u.Stance~="HoldFire" then
                fail("attacker-initial-health-or-stance"); return
            end
        end
        for _,u in ipairs(screen) do
            if not u.IsInWorld or u.IsDead or u.Health~=c[16] or not u.HasProperty("Stance") or u.Stance~="HoldFire" then
                fail("screen-initial-health-or-stance"); return
            end
        end
        targetMax=target.MaxHealth
        if target.Health~=targetMax or targetMax~=c[15] then fail("target-initial-health"); return end
        if sn~=c[14] or sh~=c[14]*c[16] then fail("screen-initial-count-or-health"); return end
        if ah~=150000 or (c[14]>0 and sh~=80000) or (c[14]==0 and sh~=0) then fail("declared-group-start"); return end
        print("BATCH_INIT "..ix..","..a..","..ah..",1,"..target.Health..",0,0")
        print("SIEGE_PRE "..ix..","..targetMax..","..hp_list(left).."|"..hp_list(screen))
        print("SIEGE_POS_PRE "..ix..","..positions(left).."|"..positions(screen)..","..target.Location.X..":"..target.Location.Y)
        local na=set_stance(left,"Defend")
        local ns=set_stance(screen,"Defend")
        if na~=c[2] or (c[14]>0 and ns~=c[14]) then fail("stance-setter-or-getter"); return end
        print("SIEGE_STANCE_OK "..ix..",Defend,"..na..","..ns..",HoldFire->Defend")
        firstA=-1; firstTarget=-1; lostA=-1; lostTarget=-1; firstScreen=-1
        directOrders=0
        for _,u in ipairs(left) do if u.IsInWorld and not u.IsDead then u.Attack(target,true,true); directOrders=directOrders+1 end end
        previousTargetHP=target.Health; screenStartHP=sh
        started=DateTime.GameTime
        print("SIEGE_ORDER "..ix..","..c[1]..","..c[3]..","..directOrders..","..target.Type..","..target.Health..","..target.Location.X..","..target.Location.Y..","..c[14])
        active=true
    end)
end
local function empty(delay)
    local prev,checks,stamp=-1,0,-1
    local function check()
        local n=clear(); checks=checks+1
        if n==0 and prev==0 then
            print("BATCH_CLEAN "..(ix+1)..","..stamp..","..DateTime.GameTime..",0,0")
            begin()
        elseif checks>60 then fail("cleanup-timeout")
        else prev=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check) end
    end
    Trigger.AfterDelay(delay,check)
end
WorldLoaded=function()
    p=Player.GetPlayer("Player"); q=Player.GetPlayer("Opponent")
    if not p or not q then return end
    objective=p.AddPrimaryObjective("Measure direct structure siege and screen effect.")
    print("SIEGE_BASE_FACTION "..string.lower(p.Faction)..","..string.lower(q.Faction))
    ix=0; active=false; halted=false; empty(10)
end
Tick=function()
    if not active or halted then return end
    local c=cases[ix]
    local a,ah,hurtA=state(left)
    local sn,sh,hurtScreen=state(screen)
    local targetDead=not target.IsInWorld or target.IsDead
    local targetHP=targetDead and 0 or target.Health
    if not targetDead and targetHP>previousTargetHP then fail("target-healed"); return end
    local t=DateTime.GameTime-started
    if targetHP<previousTargetHP and firstTarget<0 then
        firstTarget=t; print("SIEGE_FIRST_TARGET "..ix..","..t..","..previousTargetHP..","..targetHP)
    end
    if hurtA and firstA<0 then firstA=t end
    if hurtScreen and firstScreen<0 then
        firstScreen=t; print("SIEGE_FIRST_SCREEN "..ix..","..t..","..screenStartHP..","..sh)
    end
    previousTargetHP=targetHP
    if a<c[2] and lostA<0 then lostA=t end
    if targetDead and lostTarget<0 then lostTarget=t end
    if a==0 or targetDead or t>=1250 then
        print("SIEGE_ATTACKER_HP "..ix..","..hp_list(left))
        print("SIEGE_SCREEN_HP "..ix..","..hp_list(screen))
        print("SIEGE_POS_END "..ix..","..positions(left).."|"..positions(screen)..","..(targetDead and "dead" or target.Location.X..":"..target.Location.Y))
        print("SIEGE_RESULT "..ix..","..c[13]..","..targetMax..","..targetHP..","..firstTarget..","..(targetDead and t or -1)..","..directOrders..","..a..","..ah..","..sn..","..sh..","..t)
        print("BATCH_END "..ix..","..t..","..a..","..ah..","..(targetDead and 0 or 1)..","..targetHP..","..firstA..","..firstTarget..","..lostA..","..lostTarget)
        active=false; clear(); empty(245)
    end
end
