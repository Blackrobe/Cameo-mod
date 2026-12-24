-- Owner-locked serial trial with subject AttackAnything and target Defend.
-- Trace events are observational only and do not add orders or consume RNG.
local cases = FIXTURES
local ix, active, left, right, nativeA, nativeB, p, q, objective, started
local firstA, firstB, lostA, lostB
local firstLossLogged, lastTrace, previousHA, previousHB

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

local function team(name,n,x,owner,kind,face,stanceMode)
    local us,defaults={},{}
    local space=(kind=="fixed" and 4 or 1)
    local side=(x<48 and -1 or 1)
    for i=1,n do
        local col=x+side*math.floor((i-1)/7)*space
        local row=48+((i-1)%7-math.floor(math.min(n,7)/2))*space
        local cell=CPos.New(col,row)
        local init={Owner=owner,Location=cell,Facing=face}
        if kind=="air" then init.CenterPosition=Map.CenterOfCell(cell)+WVec.New(0,0,Actor.CruiseAltitude(name)) end
        us[i]=Actor.Create(name,true,init)
        if us[i].HasProperty("Stance") then
            local value=us[i].Stance
            defaults[i]=value==nil and "nil" or value
            if stanceMode~="unavailable" then us[i].Stance="HoldFire" end
        else
            defaults[i]="none"
        end
        if us[i].Health~=us[i].MaxHealth then error("spawn health "..name) end
    end
    return us,defaults
end

local function trace_positions(phase,tick)
    local function emit(side,us)
        for i,u in ipairs(us) do
            if not u.IsDead and u.IsInWorld then
                local pos=u.CenterPosition
                print("TRACE_POS "..ix..","..phase..","..tick..","..side..","..i..","..
                    pos.X..","..pos.Y..","..pos.Z..","..u.Health..","..u.MaxHealth)
            end
        end
    end
    emit("A",left); emit("B",right)
end

local function trace_closest(phase,tick)
    local best=-1
    local ai,bi,ax,ay,az,bx,by,bz,ah,bh
    for i,u in ipairs(left) do
        if not u.IsDead and u.IsInWorld then
            local up=u.CenterPosition
            for j,v in ipairs(right) do
                if not v.IsDead and v.IsInWorld then
                    local vp=v.CenterPosition
                    local dx,dy,dz=up.X-vp.X,up.Y-vp.Y,up.Z-vp.Z
                    local d2=dx*dx+dy*dy+dz*dz
                    if best<0 or d2<best then
                        best=d2; ai,bi=i,j; ax,ay,az=up.X,up.Y,up.Z; bx,by,bz=vp.X,vp.Y,vp.Z
                        ah,bh=u.Health,v.Health
                    end
                end
            end
        end
    end
    if best>=0 then
        local dist=math.floor(math.sqrt(best)+0.5)
        print("TRACE_CLOSE "..ix..","..phase..","..tick..","..ai..","..bi..","..
            dist..","..string.format("%.3f",dist/1024)..","..ax..","..ay..","..az..","..
            bx..","..by..","..bz..","..ah..","..bh)
    end
end

local function trace_time(phase,tick)
    print("TRACE_TIME "..ix..","..phase..","..tick..","..firstA..","..firstB..","..lostA..","..lostB)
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
    left,nativeA=team(c[1],c[2],x1,ownerA,c[7],c[5]>=12 and west or east,c[13])
    right,nativeB=team(c[3],c[4],x2,ownerB,c[8],west,c[14])
    Trigger.AfterDelay(1,function()
        local a,ha=state(left)
        local b,hb=state(right)
        print("BATCH_INIT "..ix..","..a..","..ha..","..b..","..hb..","..left[1].CenterPosition.Z..","..right[1].CenterPosition.Z)
        local desiredA=c[13] or "AttackAnything"
        local desiredB=c[14] or "Defend"
        for i,u in ipairs(left) do
            if desiredA=="unavailable" then
                local native=nativeA[i]
                local state=native=="nil" and "getter-nil" or native=="none" and "property-absent" or nil
                if not state then error("expected unavailable subject stance at "..ix..":"..i) end
                print("TRACE_NATIVE_STANCE_UNAVAILABLE "..ix..",A,"..i..","..c[1]..","..state)
            elseif not u.IsDead and u.HasProperty("Stance") then
                local native=nativeA[i]
                print("TRACE_NATIVE_STANCE "..ix..",A,"..i..","..native)
                if desiredA=="AttackAnything" then
                    if native~="AttackAnything" then error("native subject stance mismatch at "..ix..":"..i..":"..native) end
                    u.Stance=native
                elseif desiredA=="Defend" then
                    u.Stance="Defend"
                else
                    error("unsupported subject stance "..tostring(desiredA))
                end
                if u.Stance~=desiredA then error("subject stance getter mismatch at "..ix..":"..i) end
                print("TRACE_STANCE "..ix..",A,"..i..","..native..","..u.Stance)
            elseif desiredA~="fixed" then
                error("subject lacks Stance property at "..ix)
            end
        end
        for i,u in ipairs(right) do
            if c[8]=="fixed" then
                if desiredB~="fixed" then error("fixed target stance is not fixed at "..ix) end
            elseif desiredB=="unavailable" then
                local native=nativeB[i]
                local state=native=="nil" and "getter-nil" or native=="none" and "property-absent" or nil
                if not state then error("expected unavailable opponent stance at "..ix..":"..i) end
                print("TRACE_NATIVE_STANCE_UNAVAILABLE "..ix..",B,"..i..","..c[3]..","..state)
            elseif not u.IsDead and u.HasProperty("Stance") then
                local native=nativeB[i]
                print("TRACE_NATIVE_STANCE "..ix..",B,"..i..","..native)
                if desiredB=="AttackAnything" then
                    if native~="AttackAnything" then error("native opponent stance mismatch at "..ix..":"..i..":"..native) end
                    u.Stance=native
                elseif desiredB=="Defend" then
                    u.Stance="Defend"
                else
                    error("unsupported opponent stance "..tostring(desiredB))
                end
                if u.Stance~=desiredB then error("opponent stance getter mismatch at "..ix..":"..i) end
                print("TRACE_STANCE "..ix..",B,"..i..","..native..","..u.Stance)
            else
                error("opponent lacks Stance property at "..ix)
            end
        end
        if c[7]~="fixed" then for _,u in ipairs(left) do if not u.IsDead then u.AttackMove(CPos.New(x2,48)) end end end
        if c[8]~="fixed" then for _,u in ipairs(right) do if not u.IsDead then u.AttackMove(CPos.New(x1,48)) end end end
        firstA=-1; firstB=-1; lostA=-1; lostB=-1
        firstLossLogged=false; lastTrace=-1; previousHA=ha; previousHB=hb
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
    if ha<previousHA then print("TRACE_DMG "..ix..","..t..",A,"..(previousHA-ha)..","..a) end
    if hb<previousHB then print("TRACE_DMG "..ix..","..t..",B,"..(previousHB-hb)..","..b) end
    previousHA,previousHB=ha,hb
    if not firstLossLogged and (lostA>=0 or lostB>=0) then
        firstLossLogged=true; lastTrace=t
        trace_time("FIRST_KILL",t); trace_closest("FIRST_KILL",t); trace_positions("FIRST_KILL",t)
    elseif firstLossLogged and t-lastTrace>=25 then
        lastTrace=t; trace_closest("PURSUIT",t)
    end
    if a==0 or b==0 or t>=1250 then
        local phase=t>=1250 and "TIMEOUT" or "END"
        trace_time(phase,t); trace_closest(phase,t); trace_positions(phase,t)
        print("BATCH_END "..ix..","..t..","..a..","..ha..","..b..","..hb..","..firstA..","..firstB..","..lostA..","..lostB)
        active=false; clear(); empty(245)
    end
end
