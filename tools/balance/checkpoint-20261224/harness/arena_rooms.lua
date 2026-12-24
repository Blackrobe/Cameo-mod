-- Restricted ground rooms. All damage must originate in the same room.
local cases = FIXTURES
local roomCount = ROOM_COUNT
local centers = roomCount==2 and {{48,24},{48,72}} or {{24,24},{72,24},{24,72},{72,72}}
local ix, wave, player, opponent, objective, slots, actorRoom, active, failed
local function fail(reason)
    if failed then return end
    failed=true; active=false
    print("BATCH_FAIL "..reason); player.MarkFailedObjective(objective)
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
local function state(us)
    local n,h,hurt=0,0,false
    for _,u in ipairs(us) do
        if u.IsDead or not u.IsInWorld then hurt=true
        else n=n+1; h=h+u.Health; if u.Health<u.MaxHealth then hurt=true end end
    end
    return n,h,hurt
end
local function team(name,n,x,y,owner,face,room,cx)
    local us={}
    for i=1,n do
        local col=x+(x<cx and -1 or 1)*math.floor((i-1)/7)
        local row=y+(i-1)%7-math.floor(math.min(n,7)/2)
        local u=Actor.Create(name,true,{Owner=owner,Location=CPos.New(col,row),Facing=face})
        if u.Health~=u.MaxHealth then fail("spawn_health"); return us end
        us[i]=u; actorRoom[#actorRoom+1]={u,room}
        Trigger.OnDamaged(u,function(me,by,amount)
            if active and amount>0 then
                local sourceRoom=nil
                for _,entry in ipairs(actorRoom) do if entry[1]==by then sourceRoom=entry[2]; break end end
                if sourceRoom~=room then fail("cross_room_damage_"..room.."_"..tostring(sourceRoom).."_"..(by and by.Type or "nil")) end
            end
        end)
    end
    return us
end
local begin
local function empty(delay)
    local prev,checks,stamp=-1,0,-1
    local function check()
        if failed then return end
        local n=clear(); checks=checks+1
        if n==0 and prev==0 then
            print("BATCH_CLEAN "..(ix+1)..","..stamp..","..DateTime.GameTime..",0,0")
            begin()
        elseif checks>50 then fail("cleanup")
        else prev=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check) end
    end
    Trigger.AfterDelay(delay,check)
end
begin=function()
    if ix>=#cases then player.MarkFailedObjective(objective); return end
    slots={}; actorRoom={}; wave=math.min(roomCount,#cases-ix)
    for room=1,wave do
        local i=ix+room; local c=cases[i]; local cx,cy=centers[room][1],centers[room][2]
        local x1,x2=cx-c[5]*c[6]/2,cx+c[5]*c[6]/2
        local east=c[6]==1 and Angle.East or Angle.West
        local west=c[6]==1 and Angle.West or Angle.East
        slots[room]={i=i,cy=cy,x1=x1,x2=x2,firstA=-1,firstB=-1,lostA=-1,lostB=-1,
            left=team(c[1],c[2],x1,cy,player,c[5]>=12 and west or east,room,cx),
            right=team(c[3],c[4],x2,cy,opponent,west,room,cx)}
    end
    ix=ix+wave
    Trigger.AfterDelay(1,function()
        if failed then return end
        for room=1,wave do
            local s=slots[room]
            local a,ha=state(s.left); local b,hb=state(s.right)
            print("BATCH_INIT "..s.i..","..a..","..ha..","..b..","..hb..",0,0")
            for _,u in ipairs(s.left) do if not u.IsDead then u.AttackMove(CPos.New(s.x2,s.cy)) end end
            for _,u in ipairs(s.right) do if not u.IsDead then u.AttackMove(CPos.New(s.x1,s.cy)) end end
            s.started=DateTime.GameTime; s.done=false
        end
        active=true
    end)
end
WorldLoaded=function()
    player=Player.GetPlayer("Player"); opponent=Player.GetPlayer("Opponent")
    objective=player.AddPrimaryObjective("Measure isolated ground rooms.")
    ix=0; active=false; failed=false; empty(10)
end
Tick=function()
    if not active or failed then return end
    local remaining=0
    for room=1,wave do
        local s=slots[room]
        if not s.done then
            local a,ha,hurtA=state(s.left); local b,hb,hurtB=state(s.right)
            local t=DateTime.GameTime-s.started
            if hurtA and s.firstA<0 then s.firstA=t end
            if hurtB and s.firstB<0 then s.firstB=t end
            if a<#s.left and s.lostA<0 then s.lostA=t end
            if b<#s.right and s.lostB<0 then s.lostB=t end
            if a==0 or b==0 or t>=1250 then
                print("BATCH_END "..s.i..","..t..","..a..","..ha..","..b..","..hb..","..s.firstA..","..s.firstB..","..s.lostA..","..s.lostB)
                s.done=true
            else remaining=remaining+1 end
        end
    end
    if remaining==0 then active=false; clear(); empty(245) end
end
