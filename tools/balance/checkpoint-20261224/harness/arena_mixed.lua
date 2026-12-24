-- Adapted from the validated six-hour single.lua. No bot or external orders.
local cases = FIXTURES
local ix, active, left, right, p, q, objective, started
local firstA, firstB, lostA, lostB
local function state(us)
    local n,h,hurt=0,0,false
    for _,u in ipairs(us) do
        if u.IsDead or not u.IsInWorld then hurt=true
        else n=n+1; h=h+u.Health; if u.Health<u.MaxHealth then hurt=true end end
    end
    return n,h,hurt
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
local function team(name,n,x,owner,kind,face)
    local us={}
    local space=(kind=="fixed" and 4 or 1)
    local side=(x<48 and -1 or 1)
    for i=1,n do
        local col=x+side*math.floor((i-1)/7)*space
        local row=48+((i-1)%7-math.floor(math.min(n,7)/2))*space
        local cell=CPos.New(col,row)
        local init={Owner=owner,Location=cell,Facing=face}
        if kind=="air" then init.CenterPosition=Map.CenterOfCell(cell)+WVec.New(0,0,Actor.CruiseAltitude(name)) end
        us[i]=Actor.Create(name,true,init)
        if us[i].HasProperty("Stance") then us[i].Stance="HoldFire" end
        if us[i].Health~=us[i].MaxHealth then error("spawn health "..name) end
    end
    return us
end
local function begin()
    ix=ix+1
    if ix>#cases then p.MarkFailedObjective(objective); return end
    local c=cases[ix]
    local ownerA=Player.GetPlayer(c[9])
    local ownerB=Player.GetPlayer(c[10])
    if not ownerA or not ownerB or ownerA.Faction~=c[11] or ownerB.Faction~=c[12] then
        error("owner faction mismatch at "..ix)
    end
    print("OWNER_OK "..ix..","..ownerA.Faction..","..ownerB.Faction)
    local x1,x2=48-c[5]*c[6]/2,48+c[5]*c[6]/2
    local east=c[6]==1 and Angle.East or Angle.West
    local west=c[6]==1 and Angle.West or Angle.East
    -- In the adverse start the subject faces away from its opponent.
    left=team(c[1],c[2],x1,ownerA,c[7],c[5]>=12 and west or east)
    right=team(c[3],c[4],x2,ownerB,c[8],west)
    Trigger.AfterDelay(1,function()
        local a,ha=state(left)
        local b,hb=state(right)
        print("BATCH_INIT "..ix..","..a..","..ha..","..b..","..hb..","..left[1].CenterPosition.Z..","..right[1].CenterPosition.Z)
        for _,u in ipairs(left) do if not u.IsDead and u.HasProperty("Stance") then u.Stance="Defend" end end
        for _,u in ipairs(right) do if not u.IsDead and u.HasProperty("Stance") then u.Stance="Defend" end end
        if c[7]~="fixed" then for _,u in ipairs(left) do if not u.IsDead then u.AttackMove(CPos.New(x2,48)) end end end
        if c[8]~="fixed" then for _,u in ipairs(right) do if not u.IsDead then u.AttackMove(CPos.New(x1,48)) end end end
        firstA=-1; firstB=-1; lostA=-1; lostB=-1
        started=DateTime.GameTime; active=true
    end)
end
local function empty(delay)
    local prev,checks,stamp=-1,0,-1
    local function check()
        local n=clear(); checks=checks+1
        if n==0 and prev==0 then
            print("BATCH_CLEAN "..(ix+1)..","..stamp..","..DateTime.GameTime..",0,0")
            begin()
        elseif checks>50 then
            print("BATCH_FAIL cleanup "..ix); p.MarkFailedObjective(objective)
        else
            prev=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check)
        end
    end
    Trigger.AfterDelay(delay,check)
end
WorldLoaded=function()
    p=Player.GetPlayer("Player"); q=Player.GetPlayer("Opponent")
    objective=p.AddPrimaryObjective("Measure controlled exchanges.")
    ix=0; active=false; empty(10)
end
Tick=function()
    if not active then return end
    local a,ha,hurtA=state(left)
    local b,hb,hurtB=state(right)
    local t=DateTime.GameTime-started
    if hurtA and firstA<0 then firstA=t end
    if hurtB and firstB<0 then firstB=t end
    if a<cases[ix][2] and lostA<0 then lostA=t end
    if b<cases[ix][4] and lostB<0 then lostB=t end
    if a==0 or b==0 or t>=1250 then
        print("BATCH_END "..ix..","..t..","..a..","..ha..","..b..","..hb..","..firstA..","..firstB..","..lostA..","..lostB)
        active=false; clear(); empty(245)
    end
end
