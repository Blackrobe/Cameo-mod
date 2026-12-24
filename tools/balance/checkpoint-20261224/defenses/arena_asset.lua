-- Protected-asset tower scenario. Fixed towers screen attackers moving to a friendly structure.
local cases = FIXTURES
local ix, active, left, right, p, q, objective, started
local asset, assetHP0, firstAssetHurt, assetDamage, firstAssetSource
local firstDefenseHit, defenseDamage, nearestTower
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
        if us[i].Health~=us[i].MaxHealth then print("BATCH_FAIL spawn "..name); p.MarkFailedObjective(objective); return us end
    end
    return us
end

local function begin()
    ix=ix+1
    if ix>#cases then p.MarkFailedObjective(objective); return end
    local c=cases[ix]
    local x1,x2=48-c[5]*c[6]/2,48+c[5]*c[6]/2
    local east=c[6]==1 and Angle.East or Angle.West
    local west=c[6]==1 and Angle.West or Angle.East
    -- One fixed, GDI-owned protected asset sits four cells behind the tower line.
    local rear=c[6]==1 and -1 or 1
    local behind=c[2]>7 and 8 or 4
    asset=Actor.Create(c[9],true,{Owner=p,Location=CPos.New(x1+rear*behind,48)})
    if not asset then print("ASSET_FAIL "..ix..",create"); p.MarkFailedObjective(objective); return end


    left=team(c[1],c[2],x1,p,c[7],c[5]>=12 and west or east)
    right=team(c[3],c[4],x2,q,c[8],west)
    nearestTower=999
    for _,u in ipairs(left) do
        local dx=math.abs(u.Location.X-asset.Location.X)
        local dy=math.abs(u.Location.Y-asset.Location.Y)
        nearestTower=math.min(nearestTower,math.max(dx,dy))
    end
    Trigger.AfterDelay(1,function()
        if not asset or asset.IsDead or not asset.IsInWorld or asset.Health~=asset.MaxHealth then
            print("ASSET_FAIL "..ix..",not-ready")
            p.MarkFailedObjective(objective)
            return
        end
        assetHP0=asset.Health
        print("ASSET_INIT "..ix..","..asset.Type..","..asset.Location.X..","..asset.Location.Y..","..asset.MaxHealth..","..nearestTower)
        firstAssetHurt=-1; assetDamage=0; firstAssetSource=""
        firstDefenseHit=-1; defenseDamage=0
        Trigger.OnDamaged(asset,function(v,by,d)
            if not active or d<=0 or not by or by.Owner~=q then return end
            assetDamage=assetDamage+d
            if firstAssetHurt<0 then
                firstAssetHurt=DateTime.GameTime-started
                firstAssetSource=by.Type
                print("ASSET_HIT "..ix..","..firstAssetHurt..","..by.Type..","..d)
            end
        end)
        for _,u in ipairs(right) do
            Trigger.OnDamaged(u,function(v,by,d)
                if not active or d<=0 or not by or by.Owner~=p then return end
                defenseDamage=defenseDamage+d
                if firstDefenseHit<0 then
                    firstDefenseHit=DateTime.GameTime-started
                    print("DEFENSE_HIT "..ix..","..firstDefenseHit..","..by.Type..","..v.Type..","..d)
                end
            end)
        end
        local a,ha=state(left)
        local b,hb=state(right)
        print("BATCH_INIT "..ix..","..a..","..ha..","..b..","..hb..","..left[1].CenterPosition.Z..","..right[1].CenterPosition.Z)
        for _,u in ipairs(left) do if not u.IsDead and u.HasProperty("Stance") then u.Stance="Defend" end end
        for _,u in ipairs(right) do if not u.IsDead and u.HasProperty("Stance") then u.Stance="Defend" end end
        if c[8]~="fixed" then for _,u in ipairs(right) do if not u.IsDead then u.AttackMove(CPos.New(asset.Location.X,asset.Location.Y)) end end end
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
    objective=p.AddPrimaryObjective("Measure protected-asset defense.")
    ix=0; active=false; empty(10)
end

Tick=function()
    if not active then return end
    if p.PowerState~="Normal" then print("BATCH_FAIL power "..ix); p.MarkFailedObjective(objective); active=false; return end
    local a,ha,hurtA=state(left)
    local b,hb,hurtB=state(right)
    local t=DateTime.GameTime-started
    if hurtA and firstA<0 then firstA=t end
    if hurtB and firstB<0 then firstB=t end
    if a<cases[ix][2] and lostA<0 then lostA=t end
    if b<cases[ix][4] and lostB<0 then lostB=t end
    if a==0 or b==0 or t>=1250 then
        local hp=asset.IsInWorld and not asset.IsDead and asset.Health or 0
        print("BATCH_END "..ix..","..t..","..a..","..ha..","..b..","..hb..","..firstA..","..firstB..","..lostA..","..lostB)
        print("ASSET_END "..ix..","..t..","..hp..","..assetHP0..","..firstAssetHurt..","..assetDamage..","..firstDefenseHit..","..defenseDamage..","..nearestTower)
        active=false; clear(); empty(245)
    end
end





