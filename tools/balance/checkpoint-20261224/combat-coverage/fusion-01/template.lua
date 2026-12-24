-- Controlled non-bot queue and transformation test. Only source buildings are fixtures.
local count = REACTOR_COUNT
local p, q, pobj, qobj, yard, otherYard, center, radar, gate
local first, peer, ended, phase, at, began, limit, s0, t0, post, paidS, paidT
local base = "scrin_reactor"
local fusion = "scrin_fusion_reactor"
local research = "scrin_upgrade_fusion_reactor"
local basicN = "ts_nod_powerplant"
local advancedN = "ts_nod_advancedpowerplant"
local escort = "scrin_gun_walker"
local function clock() return DateTime.GameTime end
local function log(kind, msg)
  print("[FUSION01] tick=" .. clock() .. " n=" .. count .. " event=" .. kind .. " " .. msg)
end
local function finish(ok, why)
  if ended then return end
  ended = true
  log("end", "success=" .. tostring(ok) .. " reason=" .. why .. " phase=" .. tostring(phase))
  q.MarkFailedObjective(qobj)
  p.MarkFailedObjective(pobj)
end
local function check(ok, why)
  if not ok then finish(false, why) end
  return ok
end
local function enter(name, timeout)
  phase = name
  at = clock()
  limit = at + timeout
end
local function amount(a) return a.Cash + a.Resources end
local function owned(pl, id) return pl.GetActorsByType(id) end
local function total(pl, id) return #owned(pl, id) end
local function has(pl, name) return pl.HasPrerequisites({name}) end
local function snapshot(event)
  log(event, "cashS=" .. p.Cash .. " cashT=" .. q.Cash .. " resS=" .. p.Resources .. " resT=" .. q.Resources ..
    " supplyS=" .. p.PowerProvided .. " drainS=" .. p.PowerDrained .. " stateS=" .. p.PowerState ..
    " supplyT=" .. q.PowerProvided .. " drainT=" .. q.PowerDrained .. " stateT=" .. q.PowerState ..
    " basic=" .. total(p, base) .. " fusion=" .. total(p, fusion) .. " prerequisite=" .. tostring(has(p,base)) ..
    " tech=" .. tostring(has(p,research)) .. " nerve=" .. tostring(has(p,"scrin_nerve_center")) ..
    " nodPlants=" .. total(q,basicN) .. " advanced=" .. total(q,advancedN) .. " walkers=" .. total(p,escort))
end
local function make(pl, name, x, y)
  log("fixture", "owner=" .. pl.InternalName .. " id=" .. name .. " x=" .. x .. " y=" .. y .. " paid=false")
  return Actor.Create(name, true, {Owner=pl, Location=CPos.New(x,y)})
end
local function order(producer, id, label, want)
  local returned = producer.Build({id})
  local busy = producer.IsProducing(id)
  log("order", "label=" .. label .. " id=" .. id .. " returned=" .. tostring(returned) .. " busy=" .. tostring(busy) .. " expected=" .. tostring(want))
  -- Build() can return true on an attempted but rejected order. Never use it alone.
  return check(busy == want and (not want or returned), label .. "-queue")
end
local function fusionMatch()
  local seen, hp = {}, 0
  for _,a in ipairs(owned(p,fusion)) do
    local y = a.Location.Y
    if a.Location.X ~= 7 or y < 7 or y > 7+5*(count-1) or (y-7)%5 ~= 0 or seen[y] then return false end
    seen[y] = true
    local expected = 240000
    if y == 7 then expected = 180000 end
    log("transfer", "x=" .. a.Location.X .. " y=" .. y .. " hp=" .. a.Health .. " max=" .. a.MaxHealth .. " output=" .. a.Power)
    if a.Owner ~= p or a.Health ~= expected or a.MaxHealth ~= 240000 or a.Power ~= 450 then return false end
    hp = hp + a.Health
  end
  return hp == count * 240000 - 60000
end
WorldLoaded = function()
  p = Player.GetPlayer("Multi0")
  q = Player.GetPlayer("Multi1")
  pobj = p.AddPrimaryObjective("Check the Fusion Reactor research path")
  qobj = q.AddPrimaryObjective("Check the Nod power plant comparison")
  began = clock()
  enter("setup", 600)
end
Tick = function()
  if ended then return end
  local now = clock()
  local age = now-at
  if now > limit or now-began > 8500 then snapshot("timeout"); finish(false,"timeout"); return end
  if phase == "setup" and age >= 8 then
    log("seats", "p=" .. p.Faction .. " q=" .. q.Faction .. " botS=" .. tostring(p.IsBot) .. " botT=" .. tostring(q.IsBot) ..
      " multiS=" .. tostring(has(p,"multipleproductionqueues")) .. " multiT=" .. tostring(has(q,"multipleproductionqueues")))
    if not check(p.Faction == "scrin" and q.Faction == "ts_nod" and not p.IsBot and not q.IsBot,"seats") then return end
    if not check(has(p,"multipleproductionqueues") and has(q,"multipleproductionqueues") and not has(p,"hybridproductionqueues") and not has(q,"classicproductionqueues"),"queue-type") then return end
    if not check(p.Cash == 12345 and q.Cash == 12345 and p.Resources == 0 and q.Resources == 0,"initial-money") then return end
    if not check(total(p,base)+total(p,fusion)+total(q,basicN)+total(q,advancedN)+total(p,escort)==0 and not has(p,research),"initial-units") then return end
    s0 = amount(p)
    t0 = amount(q)
    for _,row in ipairs({{base,"Building",600},{fusion,"Building",800},{basicN,"Building",600},{advancedN,"Building",1200},{research,"Upgrades",2000},{escort,"ScrinVehicle",500},{"scrin_nerve_center","Building",1500},{"ts_nod_radar","Building",1000}}) do
      log("face","id=" .. row[1] .. " cost=" .. Actor.Cost(row[1]) .. " nominalTicks=" .. Actor.BuildTime(row[1],row[2]) .. " queue=" .. row[2])
      if not check(Actor.Cost(row[1]) == row[3],"price-drift") then return end
    end
    yard = make(p,"scrin_drone_platform",14,8)
    otherYard = make(q,"ts_nod_constructionyard",44,8)
    for i=1,count do
      local a = make(p,base,7,7+5*(i-1))
      local b = make(q,basicN,54,7+5*(i-1))
      if i == 1 then first=a; peer=b end
    end
    enter("source",500)
  elseif phase == "source" and age >= 100 then
    if total(p,base) ~= count or total(q,basicN) ~= count then return end
    if p.PowerProvided ~= 100+225*count or q.PowerProvided ~= 100+180*count then return end
    snapshot("full")
    if not check(has(p,base) and not has(p,"scrin_nerve_center") and not has(q,"ts_nod_radar") and first.Health == 180000 and peer.Health == 120000,"basic-access") then return end
    if not order(yard, fusion, "locked-fusion", false) or not order(otherYard, advancedN, "locked-advanced", false) then return end
    first.Health = 135499
    peer.Health = 90333
    make(p,"scrin_extractor",14,15)
    make(q,"ts_nod_tiberiumrefinery",44,15)
    enter("refineries",500)
  elseif phase == "refineries" and age >= 100 then
    if not has(p,"scrin_extractor") or not has(q,"ts_nod_tiberiumrefinery") then return end
    snapshot("injured")
    log("damage", "hpS=" .. first.Health .. " hpT=" .. peer.Health .. " powerS=" .. first.Power .. " powerT=" .. peer.Power)
    if not check(first.Health == 135499 and peer.Health == 90333 and first.Power == 225 and peer.Power == 135,"injury") then return end
    if not check(p.PowerProvided == 100+225*count and q.PowerProvided == 100+180*count-45 and amount(p) == s0 and amount(q) == t0,"injury-budget") then return end
    if not check(p.HasPrerequisites({"scrin_drone_platform","scrin_reactor","scrin_extractor"}) and q.HasPrerequisites({"ts_nod_constructionyard","ts_nod_tiberiumrefinery"}),"radar-access") then return end
    center = make(p,"scrin_nerve_center",20,8)
    gate = make(p,"scrin_warp_gate",20,15)
    radar = make(q,"ts_nod_radar",39,8)
    enter("research",500)
  elseif phase == "research" and age >= 100 then
    if not has(p,"scrin_nerve_center") or not has(q,"ts_nod_radar") or not has(p,"scrin_warp_gate") then return end
    snapshot("before")
    if not check(not has(p,research) and amount(p) == s0 and amount(q) == t0 and p.PowerDrained == 110 and q.PowerDrained == 90,"before-money-or-drain") then return end
    if not check(p.PowerState == "Normal" and q.PowerState == "Normal","initial-power") then return end
    if not order(center,research,"buy-upgrade",true) then return end
    enter("transform",3900)
  elseif phase == "transform" then
    if has(p,research) and post == nil then
      post = now
      log("tech", "elapsed=" .. age .. " debit=" .. (s0-amount(p)) .. " old=" .. total(p,base) .. " new=" .. total(p,fusion))
    end
    if not post or now-post < 12 or total(p,fusion) ~= count or total(p,base) ~= 0 then return end
    snapshot("converted")
    if not check(total(p,research) == 1 and amount(p)==s0-2000 and amount(q)==t0 and has(p,base) and not center.IsProducing(research),"unpaid-or-prerequisite") then return end
    if not check(fusionMatch() and p.PowerProvided == 100+450*count and p.PowerDrained == 110,"transfer-or-output") then return end
    if not order(yard,base,"old-plant-denied",false) or not order(center,research,"repeat-denied",false) then return end
    if not order(gate,escort,"escort-after-transform",true) then return end
    enter("vehicle",1600)
  elseif phase == "vehicle" and total(p,escort)==1 and not gate.IsProducing(escort) then
    snapshot("escorted")
    if not check(amount(p)==s0-2500 and amount(q)==t0,"escort-budget") then return end
    log("escort", "elapsed=" .. age .. " debit=500")
    center.Kill()
    enter("center-loss",350)
  elseif phase == "center-loss" and age >= 45 then
    if has(p,"scrin_nerve_center") then return end
    snapshot("lost-center")
    if not check(has(p,research) and has(p,base) and total(p,fusion)==count and p.PowerProvided==100+450*count and p.PowerDrained==70,"tech-loss") then return end
    for _,a in ipairs(owned(p,fusion)) do if a.Location.Y == 7 then a.Kill() end end
    enter("one-loss",350)
  elseif phase == "one-loss" and age >= 35 then
    if total(p,fusion)~=count-1 then return end
    snapshot("lost-one")
    if not check(p.PowerProvided==100+450*(count-1) and has(p,base),"single-loss") then return end
    for _,a in ipairs(owned(p,fusion)) do a.Kill() end
    enter("no-plants",350)
  elseif phase == "no-plants" and age >= 35 then
    if total(p,fusion)~=0 or has(p,base) then return end
    snapshot("lost-all")
    if not check(p.PowerProvided==100 and p.PowerDrained==70 and has(p,research) and has(p,"scrin_drone_platform") and amount(p)==s0-2500 and amount(q)==t0,"all-loss") then return end
    if not order(gate,escort,"no-reactor-denied",false) then return end
    if not order(yard,fusion,"buy-replacement",true) or not order(otherYard,advancedN,"buy-advanced",true) then return end
    enter("debits",1600)
  elseif phase == "debits" then
    local paidA = s0-2500-amount(p)
    local paidB = t0-amount(q)
    if paidA == 800 and not paidS then paidS=now; log("debit", "id=" .. fusion .. " amount=800 elapsed=" .. age) end
    if paidB == 1200 and not paidT then paidT=now; log("debit", "id=" .. advancedN .. " amount=1200 elapsed=" .. age) end
    if not paidS or not paidT or now-paidS<25 or now-paidT<25 then return end
    snapshot("paid-queues")
    if not check(paidA==800 and paidB==1200 and yard.IsProducing(fusion) and otherYard.IsProducing(advancedN) and total(p,fusion)==0 and total(q,advancedN)==0 and total(p,escort)==1,"debits") then return end
    -- No PlaceBuilding order in Lua. Meter a separately declared control fixture for replacement output.
    make(p,fusion,26,8)
    make(q,advancedN,38,21)
    enter("restored",500)
  elseif phase == "restored" and age >= 100 then
    if total(p,fusion)~=1 or total(q,advancedN)~=1 then return end
    snapshot("fixture-output")
    if not check(p.PowerProvided==550 and q.PowerProvided==100+180*count-45+360 and has(p,base) and amount(p)==s0-3300 and amount(q)==t0-1200,"restoration") then return end
    log("limits","placement=fixture-only upgrade=paid escort=paid newStructures=debits-only loss=scripted")
    finish(true,"complete")
  end
end
