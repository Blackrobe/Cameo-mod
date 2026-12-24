-- Per-case, owner-locked passive/live escort delivery probe.
local cases = {{"tkm_quadtruck", 2, "td_gdi_minigunner", 16, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "AttackAnything"}, {"tkm_quadtruck", 2, "td_gdi_minigunner", 16, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "AttackAnything"}, {"tkm_quadtruck", 2, "td_gdi_minigunner", 16, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "HoldFire"}, {"tkm_quadtruck", 2, "td_gdi_minigunner", 16, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "HoldFire"}, {"tkm_technical", 4, "td_gdi_minigunner", 15, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "AttackAnything"}, {"tkm_technical", 4, "td_gdi_minigunner", 15, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "AttackAnything"}, {"tkm_technical", 4, "td_gdi_minigunner", 15, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "HoldFire"}, {"tkm_technical", 4, "td_gdi_minigunner", 15, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_td_gdi", "tkm", "td_gdi", "AttackAnything", "HoldFire"}, {"tkm_quadtruck", 2, "ts_nod_lightinfantry", 15, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "AttackAnything"}, {"tkm_quadtruck", 2, "ts_nod_lightinfantry", 15, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "AttackAnything"}, {"tkm_quadtruck", 2, "ts_nod_lightinfantry", 15, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "HoldFire"}, {"tkm_quadtruck", 2, "ts_nod_lightinfantry", 15, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "HoldFire"}, {"tkm_technical", 5, "ts_nod_lightinfantry", 16, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "AttackAnything"}, {"tkm_technical", 5, "ts_nod_lightinfantry", 16, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "AttackAnything"}, {"tkm_technical", 5, "ts_nod_lightinfantry", 16, 4, 1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "HoldFire"}, {"tkm_technical", 5, "ts_nod_lightinfantry", 16, 4, -1, "veh", "inf", "ArenaA_tkm", "ArenaB_ts_nod", "tkm", "ts_nod", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverine", 3, "td_gdi_minigunner", 15, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverine", 3, "td_gdi_minigunner", 15, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverine", 3, "td_gdi_minigunner", 15, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverine", 3, "td_gdi_minigunner", 15, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverinemkii", 1, "td_gdi_minigunner", 9, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverinemkii", 1, "td_gdi_minigunner", 9, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverinemkii", 1, "td_gdi_minigunner", 9, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverinemkii", 1, "td_gdi_minigunner", 9, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_td_gdi", "ts_gdi", "td_gdi", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverine", 3, "ts_nod_lightinfantry", 14, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverine", 3, "ts_nod_lightinfantry", 14, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverine", 3, "ts_nod_lightinfantry", 14, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverine", 3, "ts_nod_lightinfantry", 14, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverinemkii", 2, "ts_nod_lightinfantry", 16, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverinemkii", 2, "ts_nod_lightinfantry", 16, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "AttackAnything"}, {"ts_gdi_wolverinemkii", 2, "ts_nod_lightinfantry", 16, 4, 1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "HoldFire"}, {"ts_gdi_wolverinemkii", 2, "ts_nod_lightinfantry", 16, 4, -1, "veh", "inf", "ArenaA_ts_gdi", "ArenaB_ts_nod", "ts_gdi", "ts_nod", "AttackAnything", "HoldFire"}, {"cabal_laserspider", 1, "td_gdi_minigunner", 11, 4, 1, "veh", "inf", "ArenaA_cabal", "ArenaB_td_gdi", "cabal", "td_gdi", "AttackAnything", "AttackAnything"}, {"cabal_laserspider", 1, "td_gdi_minigunner", 11, 4, -1, "veh", "inf", "ArenaA_cabal", "ArenaB_td_gdi", "cabal", "td_gdi", "AttackAnything", "AttackAnything"}, {"cabal_laserspider", 1, "td_gdi_minigunner", 11, 4, 1, "veh", "inf", "ArenaA_cabal", "ArenaB_td_gdi", "cabal", "td_gdi", "AttackAnything", "HoldFire"}, {"cabal_laserspider", 1, "td_gdi_minigunner", 11, 4, -1, "veh", "inf", "ArenaA_cabal", "ArenaB_td_gdi", "cabal", "td_gdi", "AttackAnything", "HoldFire"}, {"cabal_laserspider", 1, "ts_nod_lightinfantry", 10, 4, 1, "veh", "inf", "ArenaA_cabal", "ArenaB_ts_nod", "cabal", "ts_nod", "AttackAnything", "AttackAnything"}, {"cabal_laserspider", 1, "ts_nod_lightinfantry", 10, 4, -1, "veh", "inf", "ArenaA_cabal", "ArenaB_ts_nod", "cabal", "ts_nod", "AttackAnything", "AttackAnything"}, {"cabal_laserspider", 1, "ts_nod_lightinfantry", 10, 4, 1, "veh", "inf", "ArenaA_cabal", "ArenaB_ts_nod", "cabal", "ts_nod", "AttackAnything", "HoldFire"}, {"cabal_laserspider", 1, "ts_nod_lightinfantry", 10, 4, -1, "veh", "inf", "ArenaA_cabal", "ArenaB_ts_nod", "cabal", "ts_nod", "AttackAnything", "HoldFire"}, {"ra1_soviets_gatlingtank", 1, "td_gdi_minigunner", 10, 4, 1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_td_gdi", "ra1_soviets", "td_gdi", "AttackAnything", "AttackAnything"}, {"ra1_soviets_gatlingtank", 1, "td_gdi_minigunner", 10, 4, -1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_td_gdi", "ra1_soviets", "td_gdi", "AttackAnything", "AttackAnything"}, {"ra1_soviets_gatlingtank", 1, "td_gdi_minigunner", 10, 4, 1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_td_gdi", "ra1_soviets", "td_gdi", "AttackAnything", "HoldFire"}, {"ra1_soviets_gatlingtank", 1, "td_gdi_minigunner", 10, 4, -1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_td_gdi", "ra1_soviets", "td_gdi", "AttackAnything", "HoldFire"}, {"ra1_soviets_gatlingtank", 1, "ts_nod_lightinfantry", 9, 4, 1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_ts_nod", "ra1_soviets", "ts_nod", "AttackAnything", "AttackAnything"}, {"ra1_soviets_gatlingtank", 1, "ts_nod_lightinfantry", 9, 4, -1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_ts_nod", "ra1_soviets", "ts_nod", "AttackAnything", "AttackAnything"}, {"ra1_soviets_gatlingtank", 1, "ts_nod_lightinfantry", 9, 4, 1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_ts_nod", "ra1_soviets", "ts_nod", "AttackAnything", "HoldFire"}, {"ra1_soviets_gatlingtank", 1, "ts_nod_lightinfantry", 9, 4, -1, "veh", "inf", "ArenaA_ra1_soviets", "ArenaB_ts_nod", "ra1_soviets", "ts_nod", "AttackAnything", "HoldFire"}, {"scrin_gun_walker", 3, "td_gdi_minigunner", 14, 4, 1, "veh", "inf", "ArenaA_scrin", "ArenaB_td_gdi", "scrin", "td_gdi", "AttackAnything", "AttackAnything"}, {"scrin_gun_walker", 3, "td_gdi_minigunner", 14, 4, -1, "veh", "inf", "ArenaA_scrin", "ArenaB_td_gdi", "scrin", "td_gdi", "AttackAnything", "AttackAnything"}, {"scrin_gun_walker", 3, "td_gdi_minigunner", 14, 4, 1, "veh", "inf", "ArenaA_scrin", "ArenaB_td_gdi", "scrin", "td_gdi", "AttackAnything", "HoldFire"}, {"scrin_gun_walker", 3, "td_gdi_minigunner", 14, 4, -1, "veh", "inf", "ArenaA_scrin", "ArenaB_td_gdi", "scrin", "td_gdi", "AttackAnything", "HoldFire"}, {"scrin_gun_walker", 4, "ts_nod_lightinfantry", 16, 4, 1, "veh", "inf", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "AttackAnything", "AttackAnything"}, {"scrin_gun_walker", 4, "ts_nod_lightinfantry", 16, 4, -1, "veh", "inf", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "AttackAnything", "AttackAnything"}, {"scrin_gun_walker", 4, "ts_nod_lightinfantry", 16, 4, 1, "veh", "inf", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "AttackAnything", "HoldFire"}, {"scrin_gun_walker", 4, "ts_nod_lightinfantry", 16, 4, -1, "veh", "inf", "ArenaA_scrin", "ArenaB_ts_nod", "scrin", "ts_nod", "AttackAnything", "HoldFire"}}
local ix, active, halted, left, right, p, q, objective, started
local firstA, firstB, lostA, lostB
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
local function healths(us)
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
    end
    return us
end
local function apply(us,wanted)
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
    local ownerA=Player.GetPlayer(c[9])
    local ownerB=Player.GetPlayer(c[10])
    if not ownerA or not ownerB or ownerA.Faction~=c[11] or ownerB.Faction~=c[12] then
        fail("owner-faction"); return
    end
    print("OWNER_OK "..ix..","..ownerA.Faction..","..ownerB.Faction)
    local x1,x2=48-c[5]*c[6]/2,48+c[5]*c[6]/2
    local east=c[6]==1 and Angle.East or Angle.West
    local west=c[6]==1 and Angle.West or Angle.East
    left=team(c[1],c[2],x1,ownerA,c[7],c[5]>=12 and west or east)
    right=team(c[3],c[4],x2,ownerB,c[8],west)
    Trigger.AfterDelay(1,function()
        if halted then return end
        local a,ha=state(left)
        local b,hb=state(right)
        if a~=c[2] or b~=c[4] or ha~=c[2]*left[1].MaxHealth or hb~=c[4]*right[1].MaxHealth then
            fail("invalid-initial-health-or-world-state"); return
        end
        for _,u in ipairs(left) do if not u.HasProperty("Stance") or u.Stance~="HoldFire" then fail("initial-left-stance"); return end end
        for _,u in ipairs(right) do if not u.HasProperty("Stance") or u.Stance~="HoldFire" then fail("initial-right-stance"); return end end
        print("BATCH_INIT "..ix..","..a..","..ha..","..b..","..hb..","..left[1].CenterPosition.Z..","..right[1].CenterPosition.Z)
        print("DELIVERY_PRE "..ix..","..healths(left).."|"..healths(right))
        print("DELIVERY_POS_PRE "..ix..","..positions(left).."|"..positions(right))
        local na=apply(left,c[13]); local nb=apply(right,c[14])
        if not na or not nb or na~=c[2] or nb~=c[4] then fail("stance-setter-or-getter"); return end
        print("DELIVERY_STANCE_OK "..ix..","..c[13]..","..c[14]..","..na..","..nb)
        if c[7]~="fixed" then for _,u in ipairs(left) do u.AttackMove(CPos.New(x2,48)) end end
        if c[8]~="fixed" then for _,u in ipairs(right) do u.AttackMove(CPos.New(x1,48)) end end
        print("DELIVERY_ORDERS "..ix..",AttackMove,AttackMove,"..x2..",48,"..x1..",48")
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
        elseif checks>50 then fail("cleanup-timeout")
        else prev=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check) end
    end
    Trigger.AfterDelay(delay,check)
end
WorldLoaded=function()
    p=Player.GetPlayer("Player"); q=Player.GetPlayer("Opponent")
    if not p or not q then return end
    objective=p.AddPrimaryObjective("Measure paired escort delivery.")
    ix=0; active=false; halted=false; empty(10)
end
Tick=function()
    if not active or halted then return end
    local a,ha,hurtA=state(left)
    local b,hb,hurtB=state(right)
    local t=DateTime.GameTime-started
    if hurtA and firstA<0 then firstA=t end
    if hurtB and firstB<0 then firstB=t end
    if a<cases[ix][2] and lostA<0 then lostA=t end
    if b<cases[ix][4] and lostB<0 then lostB=t end
    if a==0 or b==0 or t>=1250 then
        print("DELIVERY_HP "..ix..",A,"..healths(left))
        print("DELIVERY_HP "..ix..",B,"..healths(right))
        print("DELIVERY_POS_END "..ix..","..positions(left).."|"..positions(right))
        print("BATCH_END "..ix..","..t..","..a..","..ha..","..b..","..hb..","..firstA..","..firstB..","..lostA..","..lostB)
        active=false; clear(); empty(245)
    end
end
