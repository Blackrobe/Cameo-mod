-- Three independent mirrored purchases. Each pair differs only by research choice.
local roster = {
  {f="cabal",factory="cyborgfactory",unit="rocketcyborg",price=650,hp=45000,tech="darkarmament",bill=2500,watts=340,draw=20},
  {f="ts_gdi",factory="barracks",unit="lightinfantry",price=120,hp=16000,tech="seretraining",bill=5000,watts=250,draw=20},
  {f="ts_nod",factory="warfactory",unit="attackbuggy",price=450,hp=30000,tech="mobilityspecialization",bill=3500,watts=280,draw=40}
}
local all, ended = {},false
local function now() return DateTime.GameTime end
local function has(p,key) return p.HasPrerequisites({key}) end
local function live(a) return a and a.IsInWorld and not a.IsDead end
local function log(x,e,v)
  print("[PROGRESS01] owner="..x.owner.." tick="..now().." faction="..x.spec.f.." treatment="..tostring(x.treat).." event="..e.." "..v)
end
local function done(ok,why)
  if ended then return end
  ended=true
  print("[PROGRESS01BATCH] success="..tostring(ok).." reason="..why)
  for _,x in ipairs(all) do x.p.MarkFailedObjective(x.goal) end
end
local function ck(x,b,reason)
  if not b then log(x,"fail","phase="..x.phase.." reason="..reason) done(false,reason) end
  return b
end
local function enter(x,name) x.phase=name x.at=now() end
local function place(x,kind,dx,dy)
  local id=x.spec.f.."_"..kind
  log(x,"fixture","type="..id.." cost="..Actor.Cost(id).." x="..(x.x+dx).." y="..(x.y+dy).." supplied=true")
  return Actor.Create(id,true,{Owner=x.p,Location=CPos.New(x.x+dx,x.y+dy)})
end
local function supply(x,extra)
  local p=x.p
  return ck(x,p.PowerProvided==x.spec.watts and p.PowerDrained==x.spec.draw+extra and p.PowerState=="Normal","power")
end
local function account(x,expected)
  return ck(x,x.p.Cash==12345-expected and x.p.Resources==0,"money")
end
local function research(x,want,tag)
  local p=x.p
  if not ck(x,not p.IsProducing(x.up),"upgrade-queue-not-idle") then return false end
  local returned=p.Build({x.up})
  local busy=p.IsProducing(x.up)
  log(x,tag,"id="..x.up.." returned="..tostring(returned).." busy="..tostring(busy).." expected="..tostring(want))
  return ck(x,busy==want and (not want or returned),"upgrade-order")
end
local function buy(x,which)
  if not ck(x,live(x.prod) and not x.prod.IsProducing(x.unit),"local-producer") then return end
  local ret=x.prod.Build({x.unit})
  if not ck(x,ret and x.prod.IsProducing(x.unit),"unit-order") then return end
  log(x,"order","phase="..which.." type="..x.unit.." price="..x.spec.price.." tech="..tostring(has(x.p,x.up)))
  enter(x,which)
end
local function watch(x)
  for _,a in ipairs(x.p.GetActorsByType(x.unit)) do
    if not ck(x,live(a) and a.Owner==x.p and a.Health==x.spec.hp and a.MaxHealth==x.spec.hp,"owner-hp") then return false end
    if not ck(x,math.abs(a.Location.X-x.x)<14 and math.abs(a.Location.Y-x.y)<13,"lane") then return false end
    if a.Stance~="HoldFire" then a.Stance="HoldFire" end
    if not ck(x,a.Stance=="HoldFire","hold") then return false end
  end
  return true
end
local function advance(x)
  local p,s=x.p,x.spec
  local dt=now()-x.at
  if now()>8200 then done(false,"timeout-"..x.owner.."-"..x.phase) return end
  if x.phase=="setup" then
    if now()<8 then return end
    if not ck(x,p.InternalName==x.owner and p.Faction==s.f and not p.IsBot and has(p,"multipleproductionqueues") and not has(p,"classicproductionqueues") and not has(p,"hybridproductionqueues"),"seat") then return end
    if not account(x,0) or not ck(x,not has(p,x.up) and not has(p,x.radar) and #p.GetActorsByType(x.unit)==0 and p.PowerProvided==0 and p.PowerDrained==0,"initial") then return end
    if not ck(x,Actor.Cost(x.unit)==s.price and Actor.Cost(x.up)==s.bill,"prices") then return end
    log(x,"start","cash="..p.Cash.." tech="..x.up.." bill="..s.bill.." nominal="..Actor.BuildTime(x.up,"Upgrades").." ai=false")
    x.yard=place(x,"constructionyard",-7,-6)
    x.plant=place(x,"powerplant",1,-6)
    x.prod=place(x,s.factory,-4,1)
    enter(x,"before")
    return
  end
  if not watch(x) then return end
  if x.phase=="before" and dt>=75 then
    if not supply(x,0) or not account(x,0) or not ck(x,not has(p,x.radar) and not has(p,x.up),"early") then return end
    if not research(x,false,"missing-radar") then return end
    buy(x,"first")
  elseif x.phase=="first" and #p.GetActorsByType(x.unit)==1 and not x.prod.IsProducing(x.unit) then
    if not account(x,s.price) or not supply(x,0) then return end
    log(x,"first","elapsed="..dt.." debit="..s.price.." cash="..p.Cash.." power="..p.PowerProvided.." drain="..p.PowerDrained)
    x.hub=place(x,"radar",5,2)
    enter(x,"radar")
  elseif x.phase=="radar" and dt>=75 then
    if not supply(x,50) or not account(x,s.price) or not ck(x,live(x.hub) and has(p,x.radar) and not has(p,x.up),"unlock") then return end
    log(x,"gate","drain="..p.PowerDrained.." cash="..p.Cash.." radar=true")
    if x.treat and not research(x,true,"purchase") then return end
    enter(x,"research")
  elseif x.phase=="research" then
    if not x.treat then
      if not account(x,s.price) or not ck(x,not has(p,x.up) and not p.IsProducing(x.up),"control-leak") then return end
    elseif has(p,x.up) and not p.IsProducing(x.up) then
      if not account(x,s.price+s.bill) or not supply(x,50) then return end
      log(x,"paid","id="..x.up.." elapsed="..dt.." debit="..s.bill.." cash="..p.Cash)
      if not research(x,false,"repeat") then return end
      enter(x,"ready")
    end
  elseif x.phase=="second" and #p.GetActorsByType(x.unit)==2 and not x.prod.IsProducing(x.unit) then
    if not account(x,x.expected) or not supply(x,50) or not ck(x,has(p,x.up)==x.treat,"gate-leak") then return end
    log(x,"second","elapsed="..dt.." debit="..s.price.." total="..x.expected.." tech="..tostring(has(p,x.up)).." count=2")
    x.hub.Destroy()
    enter(x,"remove")
  elseif x.phase=="remove" and dt>=60 then
    if not account(x,x.expected) or not supply(x,0) or not ck(x,not live(x.hub) and not has(p,x.radar) and has(p,x.up)==x.treat,"retention") then return end
    log(x,"end","cash="..p.Cash.." count=2 radar=false tech="..tostring(has(p,x.up)).." power="..p.PowerProvided.." drain="..p.PowerDrained)
    enter(x,"done")
  elseif x.phase=="done" then
    if not account(x,x.expected) or not ck(x,#p.GetActorsByType(x.unit)==2 and has(p,x.up)==x.treat,"end-drift") then return end
  end
end
WorldLoaded=function()
  for i,s in ipairs(roster) do
    for a=0,1 do
      local owner="Multi"..((i-1)*2+a)
      local p=Player.GetPlayer(owner)
      all[#all+1]={owner=owner,p=p,spec=s,treat=a==0,x=20+56*a,y=16+32*(i-1),phase="setup",at=now(),
        unit=s.f.."_"..s.unit,up=s.f.."_upgrade_"..s.tech,radar=s.f.."_radar",expected=2*s.price+(a==0 and s.bill or 0),goal=p.AddPrimaryObjective("Measure local production")}
    end
  end
end
Tick=function()
  if ended then return end
  local complete=true
  for _,x in ipairs(all) do
    advance(x)
    if ended then return end
    if x.phase~="done" then complete=false end
  end
  for i=1,6,2 do
    local a,b=all[i],all[i+1]
    if a.phase=="ready" and b.phase=="research" then
      if not ck(a,a.p.Cash+a.spec.bill==b.p.Cash and #a.p.GetActorsByType(a.unit)==1 and #b.p.GetActorsByType(b.unit)==1,"pair-ledger") then return end
      buy(a,"second")
      if ended then return end
      buy(b,"second")
      if ended then return end
    end
  end
  if complete then done(true,"three-mirrors") end
end
