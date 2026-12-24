local cases={{id="buzzer-normal",owner="Multi0",enemy="Multi1",faction="scrin",enemy_faction="td_gdi",row=8,tower="scrin_buzzer_hive",tower_count=1,tower_hp=90000,tower_cost=500,draw=10,target="td_gdi_minigunner",target_count=5,target_hp=22000,target_cost=110,source="scrin_reactor",expected="Normal",restore=false,air=false},{id="buzzer-critical-recovery",owner="Multi0",enemy="Multi1",faction="scrin",enemy_faction="td_gdi",row=17,tower="scrin_buzzer_hive",tower_count=1,tower_hp=90000,tower_cost=500,draw=10,target="td_gdi_minigunner",target_count=5,target_hp=22000,target_cost=110,source=nil,restore_actor="scrin_reactor",expected="Critical",restore=true,air=false},{id="photon-normal",owner="Multi0",enemy="Multi1",faction="scrin",enemy_faction="td_gdi",row=26,tower="scrin_photon_cannon",tower_count=4,tower_hp=105000,tower_cost=1000,draw=25,target="td_gdi_battletank",target_count=3,target_hp=151000,target_cost=1300,source="scrin_reactor",expected="Normal",restore=false,air=false},{id="photon-critical-recovery",owner="Multi0",enemy="Multi1",faction="scrin",enemy_faction="td_gdi",row=35,tower="scrin_photon_cannon",tower_count=4,tower_hp=105000,tower_cost=1000,draw=25,target="td_gdi_battletank",target_count=3,target_hp=151000,target_cost=1300,source=nil,restore_actor="scrin_reactor",expected="Critical",restore=true,air=false},{id="plasma-normal-orca",owner="Multi2",enemy="Multi3",faction="scrin",enemy_faction="ts_gdi",row=44,tower="scrin_plasma_missile_battery",tower_count=1,tower_hp=120000,tower_cost=1000,draw=40,target="ts_gdi_orcafighter",target_count=1,target_hp=62500,target_cost=2200,source="scrin_reactor",expected="Normal",restore=false,air=true},{id="plasma-critical-recovery-orca",owner="Multi2",enemy="Multi3",faction="scrin",enemy_faction="ts_gdi",row=53,tower="scrin_plasma_missile_battery",tower_count=1,tower_hp=120000,tower_cost=1000,draw=40,target="ts_gdi_orcafighter",target_count=1,target_hp=62500,target_cost=2200,source=nil,restore_actor="scrin_reactor",expected="Critical",restore=true,air=true},{id="vulcan-normal",owner="Multi4",enemy="Multi5",faction="ts_gdi",enemy_faction="td_nod",row=62,tower="ts_gdi_vulcantower",tower_count=1,tower_hp=80000,tower_cost=600,draw=20,target="td_nod_minigunner",target_count=5,target_hp=22000,target_cost=130,source="ts_gdi_powerplant",expected="Normal",restore=false,air=false},{id="vulcan-critical-recovery",owner="Multi4",enemy="Multi5",faction="ts_gdi",enemy_faction="td_nod",row=71,tower="ts_gdi_vulcantower",tower_count=1,tower_hp=80000,tower_cost=600,draw=20,target="td_nod_minigunner",target_count=5,target_hp=22000,target_cost=130,source=nil,restore_actor="ts_gdi_powerplant",expected="Critical",restore=true,air=false},{id="sam-normal-orca",owner="Multi6",enemy="Multi7",faction="ts_gdi",enemy_faction="ts_gdi",row=80,tower="ts_gdi_samtower",tower_count=1,tower_hp=100000,tower_cost=800,draw=30,target="ts_gdi_orcafighter",target_count=1,target_hp=62500,target_cost=2200,source="ts_gdi_powerplant",expected="Normal",restore=false,air=true},{id="sam-critical-recovery-orca",owner="Multi6",enemy="Multi7",faction="ts_gdi",enemy_faction="ts_gdi",row=88,tower="ts_gdi_samtower",tower_count=1,tower_hp=100000,tower_cost=800,draw=30,target="ts_gdi_orcafighter",target_count=1,target_hp=62500,target_cost=2200,source=nil,restore_actor="ts_gdi_powerplant",expected="Critical",restore=true,air=true}}

local ix, active, failed, finished = 0, false, false, false
local p, q, towers, targets, powerActor, case, started, objectiveOwner
local firstDamage, targetInitial, lastTargetHp, restored, preRestoreHp
local objective

local function log(c, event, detail)
  print("[POWERPACK] case=" .. c.id .. " event=" .. event .. " tick=" .. DateTime.GameTime .. " " .. detail)
end
local function live(a) return a and a.IsInWorld and not a.IsDead end
local function count_units(us)
  local n, hp, maxhp = 0, 0, 0
  for _, a in ipairs(us) do
    if live(a) then n=n+1; hp=hp+a.Health; maxhp=maxhp+a.MaxHealth end
  end
  return n, hp, maxhp
end
local function fail(reason)
  if failed then return end
  failed=true; active=false
  print("[POWERPACK_FAIL] case=" .. tostring(ix) .. " reason=" .. tostring(reason))
  for _, a in ipairs(Map.ActorsInWorld) do
    if a.Type ~= "player" and a.IsInWorld and not a.IsDead and a.HasProperty("Health") then
      a.Stop(); a.Destroy()
    end
  end
  if objectiveOwner and objective then objectiveOwner.MarkFailedObjective(objective) end
end
local function clear_all()
  local n=0
  for _, a in ipairs(Map.ActorsInWorld) do
    if a.Type ~= "player" and a.IsInWorld and not a.IsDead and a.HasProperty("Health") then
      n=n+1; a.Stop(); a.Destroy()
    end
  end
  return n
end
local function spawn(id, owner, x, y, air)
  local init={Owner=owner,Location=CPos.New(x,y),Facing=Angle.East}
  if air then
    local altitude=Actor.CruiseAltitude(id)
    if altitude<=0 then fail("invalid-cruise-altitude:"..id); return nil end
    init.CenterPosition=Map.CenterOfCell(CPos.New(x,y))+WVec.New(0,0,altitude)
  end
  local a=Actor.Create(id,true,init)
  if a and a.HasProperty("Stance") then a.Stance="HoldFire" end
  return a
end
local begin
local function empty(delay)
  local previous,checks,stamp=-1,0,-1
  local function check()
    local n=clear_all(); checks=checks+1
    if n==0 and previous==0 then
      log(case or {id="setup"},"cleanup","stamp="..stamp.." now="..DateTime.GameTime.." actors=0")
      begin()
    elseif checks>60 then fail("cleanup-timeout actors="..n)
    else previous=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check) end
  end
  Trigger.AfterDelay(delay,check)
end
local function owner_ok(name, faction)
  local pl=Player.GetPlayer(name)
  return pl and pl.InternalName==name and pl.Faction==faction and not pl.IsBot
end
local function setup_case(c)
  p=Player.GetPlayer(c.owner); q=Player.GetPlayer(c.enemy)
  if not p or not q or p.Faction~=c.faction or q.Faction~=c.enemy_faction or p.IsBot or q.IsBot then
    fail("seat-mismatch:"..c.owner..":"..tostring(p and p.Faction)..":"..c.enemy..":"..tostring(q and q.Faction)); return
  end
  case=c
  log(c,"seat","owner="..p.InternalName.." faction="..p.Faction.." enemy="..q.InternalName.." enemyFaction="..q.Faction)
  local source
  if c.source then
    source=spawn(c.source,p,5,c.row,false)
    if not source then fail("power-source-create:"..c.source); return end
  end
  towers={}; targets={}; powerActor=source
  for i=1,c.tower_count do
    local x=15+((i-1)%2); local y=c.row+math.floor((i-1)/2)
    local a=spawn(c.tower,p,x,y,false)
    if not a then fail("tower-create:"..c.tower); return end
    towers[#towers+1]=a
  end
  for i=1,c.target_count do
    local x=21; local y=c.row+((i-1)%5)-2
    local a=spawn(c.target,q,x,y,c.air)
    if not a then fail("target-create:"..c.target); return end
    targets[#targets+1]=a
  end
  Trigger.AfterDelay(1,function()
    if failed then return end
    local tn,th,tm=count_units(towers); local en,eh,em=count_units(targets)
    local expectedTower=c.tower_count*c.tower_hp; local expectedTarget=c.target_count*c.target_hp
    if tn~=c.tower_count or th~=expectedTower or tm~=expectedTower then fail("tower-initial-hp:"..tn..":"..th..":"..tm); return end
    if en~=c.target_count or eh~=expectedTarget or em~=expectedTarget then fail("target-initial-hp:"..en..":"..eh..":"..em); return end
    local targetZ=0
    if c.air then targetZ=targets[1].CenterPosition.Z; if targetZ<=0 then fail("air-target-not-airborne:"..targetZ); return end end
    if p.PowerState~=c.expected or p.PowerDrained<c.draw*c.tower_count then
      fail("power-gate:"..tostring(p.PowerState)..":"..p.PowerDrained..":"..p.PowerProvided); return
    end
    for _,a in ipairs(towers) do a.Stance="Defend"; if a.Stance~="Defend" then fail("tower-stance"); return end end
    for _,a in ipairs(targets) do if a.HasProperty("Stance") and a.Stance~="HoldFire" then fail("target-holdfire"); return end end
    targetInitial=eh; lastTargetHp=eh; firstDamage=-1; restored=false; preRestoreHp=eh
    log(c,"init","tower="..c.tower.." n="..tn.." hp="..th.." spend="..(c.tower_count*c.tower_cost)..
      " draw="..p.PowerDrained.." supplied="..p.PowerProvided.." power="..p.PowerState..
      " stance=Defend target="..c.target.." n="..en.." hp="..eh.." nominalSpend="..(c.target_count*c.target_cost)..
      " targetStance=HoldFire targetAltitude="..targetZ.." source="..tostring(c.source))
    started=DateTime.GameTime; active=true
  end)
end
begin=function()
  if failed or finished then return end
  ix=ix+1
  if ix>#cases then
    finished=true; print("[POWERPACK_DONE] success=true cases="..#cases)
    if objectiveOwner and objective then objectiveOwner.MarkFailedObjective(objective) end
    return
  end
  case=cases[ix]
  setup_case(case)
end
WorldLoaded=function()
  objectiveOwner=Player.GetPlayer("Multi0")
  p=objectiveOwner
  if not objectiveOwner then print("[POWERPACK_FAIL] case=setup reason=missing-Multi0"); return end
  objective=objectiveOwner.AddPrimaryObjective("Measure fixed-defense power response.")
  empty(10)
end
Tick=function()
  if not active or failed then return end
  local elapsed=DateTime.GameTime-started
  local n,hp=count_units(targets)
  if case.air and elapsed%50==0 then
    for _,a in ipairs(targets) do
      if live(a) and a.CenterPosition.Z<=0 then fail("air-target-landed:"..elapsed..":"..a.CenterPosition.Z); return end
    end
  end
  if hp<lastTargetHp and firstDamage<0 then
    firstDamage=elapsed; log(case,"first-damage","elapsed="..elapsed.." targetHp="..hp.." previous="..lastTargetHp)
  end
  lastTargetHp=hp
  if case.restore and not restored and elapsed>=120 then
    local a=spawn(case.restore_actor,p,5,case.row,false)
    if not a then fail("restore-source-create:"..tostring(case.restore_actor)); return end
    powerActor=a; restored=true
    Trigger.AfterDelay(1,function()
      if failed then return end
      log(case,"restore","power="..p.PowerState.." drained="..p.PowerDrained.." supplied="..p.PowerProvided.." targetHp="..select(2,count_units(targets)))
      if p.PowerState~="Normal" then fail("restore-not-normal:"..tostring(p.PowerState)); return end
    end)
  end
  if case.restore and not restored and elapsed==119 then preRestoreHp=hp end
  local cap=350
  if elapsed>=cap or (n==0 and (not case.restore or restored)) then
    active=false
    local tn,th=count_units(towers); local en,eh=count_units(targets)
    local targetZ=0
    if case.air and live(targets[1]) then targetZ=targets[1].CenterPosition.Z end
    log(case,"end","elapsed="..elapsed.." firstDamage="..firstDamage.." preRestoreTargetHp="..preRestoreHp..
      " targetAlive="..en.." targetHp="..eh.." towerAlive="..tn.." towerHp="..th.." restored="..tostring(restored).." targetAltitude="..targetZ)
    empty(10)
  end
end
