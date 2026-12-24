-- Controlled direct attacks against one fixed structure. No bot or external orders.
local cases = {{"scrin_disintegrator", 13, "td_gdi_weaponsfactory", 1, 4, 1, "inf", "fixed"}, {"scrin_disintegrator", 13, "td_gdi_weaponsfactory", 1, 4, -1, "inf", "fixed"}, {"scrin_disintegrator", 13, "td_gdi_weaponsfactory", 1, 12, 1, "inf", "fixed"}, {"scrin_disintegrator", 13, "td_gdi_weaponsfactory", 1, 12, -1, "inf", "fixed"}}
local ix, active, p, q, objective, started = 0, false
local left, target
local firstA, firstB, lostA, lostB
local targetMax, previousTargetHP, directOrders
local function state(us)
    local n,health,hurt=0,0,false
    for _,u in ipairs(us) do
        if not u or u.IsDead or not u.IsInWorld then hurt=true
        else
            n=n+1; health=health+u.Health
            if u.Health<u.MaxHealth then hurt=true end
        end
    end
    return n,health,hurt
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
local function attackers(name,n,x,owner,face)
    local us={}
    local side=x<48 and -1 or 1
    for i=1,n do
        local col=x+side*math.floor((i-1)/7)
        local row=48+((i-1)%7-math.floor(math.min(n,7)/2))
        local u=Actor.Create(name,true,{Owner=owner,Location=CPos.New(col,row),Facing=face})
        if u.HasProperty("Stance") then u.Stance="HoldFire" end
        us[i]=u
    end
    return us
end
local function begin()
    ix=ix+1
    if ix>#cases then p.MarkFailedObjective(objective); return end
    local c=cases[ix]
    local x1,x2=48-c[5]*c[6]/2,48+c[5]*c[6]/2
    local targetX=x2
    local face=c[6]==1 and Angle.East or Angle.West
    left=attackers(c[1],c[2],x1,p,face)
    target=Actor.Create(c[3],true,{Owner=q,Location=CPos.New(targetX,48)})
    Trigger.AfterDelay(1,function()
        local a,ah=state(left)
        if a~=c[2] then print("BATCH_FAIL attacker spawn "..ix); p.MarkFailedObjective(objective); return end
        for _,u in ipairs(left) do
            if not u.IsInWorld or u.IsDead or u.Health~=u.MaxHealth then
                print("BATCH_FAIL attacker full health "..ix); p.MarkFailedObjective(objective); return
            end
        end
        if not target or not target.IsInWorld or target.IsDead then
            print("BATCH_FAIL target spawn "..ix); p.MarkFailedObjective(objective); return
        end
        targetMax=target.MaxHealth
        if target.Health~=targetMax then
            print("BATCH_FAIL target full health "..ix); p.MarkFailedObjective(objective); return
        end
        print("BATCH_INIT "..ix..","..a..","..ah..",1,"..target.Health..",0,0")
        for _,u in ipairs(left) do
            if u.IsInWorld and not u.IsDead then
                if u.HasProperty("Stance") then u.Stance="Defend" end
                u.Attack(target,true,true)
            end
        end
        firstA,firstB,lostA,lostB=-1,-1,-1,-1
        directOrders=#left
        previousTargetHP=target.Health
        started=DateTime.GameTime
        print("SIEGE_ORDER "..ix..","..c[1]..","..c[3]..","..directOrders..","..target.Type..","..target.Health..","..target.Location.X..","..target.Location.Y)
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
        elseif checks>60 then
            print("BATCH_FAIL cleanup "..ix); p.MarkFailedObjective(objective)
        else
            prev=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check)
        end
    end
    Trigger.AfterDelay(delay,check)
end
WorldLoaded=function()
    p=Player.GetPlayer("Player"); q=Player.GetPlayer("Opponent")
    objective=p.AddPrimaryObjective("Measure direct structure siege.")
    print("SIEGE_FACTION "..string.lower(p.Faction)..","..string.lower(q.Faction))
    ix=0; active=false; empty(10)
end
Tick=function()
    if not active then return end
    local c=cases[ix]
    local a,ah,hurtA=state(left)
    local targetDead=not target.IsInWorld or target.IsDead
    local targetHP=targetDead and 0 or target.Health
    if not targetDead and targetHP>previousTargetHP then
        print("BATCH_FAIL target healed "..ix); p.MarkFailedObjective(objective); active=false; return
    end
    if targetHP<previousTargetHP and firstB<0 then
        firstB=DateTime.GameTime-started
        print("SIEGE_FIRST_DAMAGE "..ix..","..firstB..","..previousTargetHP..","..targetHP)
    end
    previousTargetHP=targetHP
    local t=DateTime.GameTime-started
    if hurtA and firstA<0 then firstA=t end
    if a<c[2] and lostA<0 then lostA=t end
    if targetDead and lostB<0 then lostB=t end
    if a==0 or targetDead or t>=1250 then
        print("SIEGE_RESULT "..ix..","..c[3]..","..targetMax..","..targetHP..","..firstB..","..(targetDead and t or -1)..","..directOrders..","..a..","..ah..","..t)
        print("BATCH_END "..ix..","..t..","..a..","..ah..","..(targetDead and 0 or 1)..","..targetHP..","..firstA..","..firstB..","..lostA..","..lostB)
        active=false; clear(); empty(245)
    end
end
