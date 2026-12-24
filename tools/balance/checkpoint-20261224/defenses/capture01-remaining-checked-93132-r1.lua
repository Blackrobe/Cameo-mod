local specs={{a="ts_nod",b="tkm",barracks="tkm_barracks",bill=400,eng="ts_nod_engineer",guards=5,home="ts_nod_constructionyard",hp=10000,offsets={-2,-1,0,1,2},p_fixture=3600,plant="tkm_powerplant",power="ts_nod_powerplant",price=600,producer="ts_nod_handof",producer_price=500,q_fixture=6400,reuse=0,rifle="tkm_rifleman",screen_price=600,script="capture-ts_nod.lua",sha256="41c2e84150a3b496d9178736ea4eed7b435fd8d331b217f53ffabe980c209900",value=5000,yard="tkm_constructionyard",test_id="ts_nod",owner="Multi0",guard="Multi1",yoff=0},{a="asianalliance",b="tkm",barracks="tkm_barracks",bill=400,eng="asianalliance_engineer",guards=4,home="asianalliance_constructionyard",hp=5000,offsets={-2,-1,1,2},p_fixture=6750,plant="tkm_powerplant",power="asianalliance_petrolplant",price=500,producer="asianalliance_barracks",producer_price=1000,q_fixture=6400,reuse=0,rifle="tkm_rifleman",screen_price=480,script="capture-asianalliance.lua",sha256="9498a8cc34484f0d26da300118a77eb4d57f7bffa417875c8604da888fe06110",value=5000,yard="tkm_constructionyard",test_id="asianalliance",owner="Multi2",guard="Multi3",yoff=30},{a="tkm",b="ts_gdi",barracks="ts_gdi_barracks",bill=500,eng="tkm_engineer",guards=4,home="tkm_constructionyard",hp=5000,offsets={-2,-1,1,2},p_fixture=6400,plant="ts_gdi_powerplant",power="tkm_powerplant",price=500,producer="tkm_barracks",producer_price=1000,q_fixture=3500,reuse=0,rifle="ts_gdi_lightinfantry",screen_price=480,script="capture-tkm.lua",sha256="d1770ea7264ebffad479d2418b26f8ecc69b448f81031a5d4fd7765ef4de93f8",value=2500,yard="ts_gdi_constructionyard",test_id="tkm",owner="Multi4",guard="Multi5",yoff=60}}
local function make_case(spec)
-- One real purchase on each approach. Guard withdrawal is a controlled stimulus.
local p,q,oa,ob,yard,producer,barracks,subj,guards,phase,at,limit,ended,began
local targets,tries,arrived,entered,origin,budget
local captured,death,contact,sourceCash,attackerPower,defenderPower,amountAfter
local passed,failure
local function time() return DateTime.GameTime end
local function funds(pl) return pl.Cash + pl.Resources end
local function has(pl,id) return pl.HasPrerequisites({id}) end
local function list(pl,id) return pl.GetActorsByType(id) end
local function n(pl,id) return #list(pl,id) end
local function live(a) return a and a.IsInWorld and not a.IsDead end
local function owned(pl)
  local total=0
  for _,a in ipairs(Map.ActorsInWorld) do
    if live(a) and a.Type~='player' and a.Owner==pl then total=total+1 end
  end
  return total
end
local function log(e,m)
  print("[CAPTURE01] case=" .. spec.test_id .. " tick=" .. time() .. " actor=" .. spec.eng .. " event=" .. e .. " " .. m)
end
local function enter(key,cap)
  phase=key
  at=time()
  limit=at+cap
end
local function finish(ok,why)
  if ended then return end
  ended=true
  passed=ok
  failure=why
  log("end","success="..tostring(ok).." reason="..why.." phase="..phase.." paidA="..(sourceCash-funds(p)))
end
local function need(v,reason)
  if not v then finish(false,reason) end
  return v
end
local function fixture(pl,id,x,y)
  log("fixture","id="..id.." cost="..Actor.Cost(id).." owner="..pl.InternalName.." x="..x.." y="..y.." paid=false")
  return Actor.Create(id,true,{Owner=pl,Location=CPos.New(x,y)})
end
local function witness(event)
  log(event,"yardOwner="..yard.Owner.InternalName.." yardHp="..yard.Health.." debit="..(sourceCash-funds(p))..
    " sourceHas="..tostring(has(p,spec.yard)).." defenderHas="..tostring(has(q,spec.yard))..
    " engineers="..n(p,spec.eng).." guards="..n(q,spec.rifle).." supplyA="..p.PowerProvided.." supplyB="..q.PowerProvided)
end
local function buyEngineer(index)
  tries=index
  if not need(n(p,spec.eng)==0 and live(producer) and not producer.IsProducing(spec.eng),"before-engineer") then return end
  budget=funds(p)
  local sent=producer.Build({spec.eng})
  log("queue","attempt="..index.." sent="..tostring(sent).." busy="..tostring(producer.IsProducing(spec.eng)).." cash="..budget.." queue="..spec.producer)
  if not need(sent and producer.IsProducing(spec.eng),"queue-refused") then return end
  enter("recruit",2000)
end
local function place(a,x,y)
  a.Stop()
  a.Move(CPos.New(x,y))
end
local function atXY(a,x,y)
  return live(a) and a.Location.X==x and a.Location.Y==y
end
local function startCapture()
  if not need(live(subj) and subj.Health==subj.MaxHealth and subj.MaxHealth==spec.hp,"start-hp") then return end
  if not need(yard.Owner==q and yard.Health==yard.MaxHealth and not has(p,spec.yard) and has(q,spec.yard),"yard-before") then return end
  if not need(subj.CanCapture(yard),"cannot-capture") then return end
  contact=nil
  death=nil
  origin=time()
  local attempt=tries
  Trigger.OnDamaged(subj,function(unit,attacker,damage)
    if not contact and live(attacker) then
      contact=time()
      log("hit","attempt="..attempt.." from="..attacker.Type.." owner="..attacker.Owner.InternalName.." damage="..damage.." elapsed="..(contact-origin))
    end
  end)
  Trigger.OnKilled(subj,function(unit,killer)
    death=time()
    local kind="unknown"
    if killer then kind=killer.Type end
    log("killed","attempt="..attempt.." from="..kind.." elapsed="..(death-origin))
  end)
  log("approach","attempt="..tries.." x="..subj.Location.X.." y="..subj.Location.Y.." hp="..subj.Health.." guards="..n(q,spec.rifle).." legal=true")
  subj.Stop()
  subj.Capture(yard)
  enter("cross",1650)
end
local world_loaded=function()
  p=Player.GetPlayer(spec.owner)
  q=Player.GetPlayer(spec.guard)
  if not p or not q then
    print("[CAPTURE01] case="..spec.test_id.." event=identity ok=false reason=player-resolution")
    ended=true; passed=false; failure="player-resolution"; return
  end
  log("seat","idA="..p.InternalName.." idB="..q.InternalName.." a="..p.Faction.." b="..q.Faction.." botA="..tostring(p.IsBot).." botB="..tostring(q.IsBot))
  if p.InternalName~=spec.owner or q.InternalName~=spec.guard or p.Faction~=spec.a or q.Faction~=spec.b or p.IsBot or q.IsBot then
    log("identity","ok=false reason=seat-mismatch")
    ended=true; passed=false; failure="seat-mismatch"; return
  end
  local ownedA,ownedB=owned(p),owned(q)
  log("empty","sideA="..ownedA.." sideB="..ownedB)
  if ownedA~=0 or ownedB~=0 then
    log("end","success=false reason=starting-owned-actors")
    ended=true; passed=false; failure="starting-owned-actors"; return
  end
  oa=p.AddPrimaryObjective("Test construction yard entry")
  ob=q.AddPrimaryObjective("Defend the construction yard")
  sourceCash=12345
  began=time()
  enter("setup",500)
end
local case_tick=function()
  if ended then return end
  local now=time()
  local age=now-at
  if now>limit or now-began>11000 then finish(false,"timeout");return end
  if phase=="setup" and age>=8 then
    log("seat","a="..p.Faction.." b="..q.Faction.." botA="..tostring(p.IsBot).." botB="..tostring(q.IsBot)..
      " price="..Actor.Cost(spec.eng).." defenderPrice="..Actor.Cost(spec.rifle).." yard="..spec.yard.." yardValue="..Actor.Cost(spec.yard))
    if not need(p.Faction==spec.a and q.Faction==spec.b and not p.IsBot and not q.IsBot,"seats") then return end
    if not need(p.HasPrerequisites({"multipleproductionqueues","!global-reusable-engineers"}) and q.HasPrerequisites({"multipleproductionqueues","!global-reusable-engineers"}),"lobby") then return end
    if not need(p.Cash==12345 and q.Cash==12345 and p.Resources==0 and q.Resources==0 and Actor.Cost(spec.yard)==spec.value and Actor.Cost(spec.eng)==spec.price and Actor.Cost(spec.rifle)==120,"money") then return end
    if not need(n(p,spec.eng)+n(q,spec.rifle)+n(q,spec.yard)==0 and not has(p,spec.yard),"contamination") then return end
    fixture(p,spec.home,13,6+spec.yoff)
    fixture(p,spec.power,7,6+spec.yoff)
    producer=fixture(p,spec.producer,9,18+spec.yoff)
    yard=fixture(q,spec.yard,38,18+spec.yoff)
    fixture(q,spec.plant,47,6+spec.yoff)
    barracks=fixture(q,spec.barracks,43,28+spec.yoff)
    enter("ready",500)
  elseif phase=="ready" and age>=125 then
    if not has(p,spec.home) or not has(p,spec.power) or not has(p,spec.producer) or not has(q,spec.barracks) or not has(q,spec.yard) then return end
    if not need(yard.Owner==q and yard.Health==yard.MaxHealth and not has(p,spec.yard) and Actor.Cost(spec.plant)==spec.bill and funds(p)==12345 and funds(q)==12345 and p.PowerState=="Normal" and q.PowerState=="Normal","preroll") then return end
    attackerPower=p.PowerProvided
    defenderPower=q.PowerProvided
    Trigger.OnCapture(yard,function(self,captor,oldOwner,newOwner)
      if captured then finish(false,"second-transfer");return end
      captured=time()
      log("captured","attempt="..tries.." who="..captor.Type.." from="..oldOwner.InternalName.." to="..newOwner.InternalName.." elapsed="..(captured-origin))
      need(tries==2 and oldOwner==q and newOwner==p and captor==subj and self==yard,"unexpected-transfer")
    end)
    witness("before")
    local batch={}
    for i=1,spec.guards do batch[i]=spec.rifle end
    local ok=barracks.Build(batch)
    if not need(ok and barracks.IsProducing(spec.rifle),"screen-queue") then return end
    enter("guard-training",2600)
  elseif phase=="guard-training" and n(q,spec.rifle)==spec.guards and not barracks.IsProducing(spec.rifle) then
    if not need(funds(q)==12345-120*spec.guards and funds(p)==12345,"guard-debit") then return end
    log("screen","id="..spec.rifle.." count="..spec.guards.." paid="..(12345-funds(q)).." elapsed="..age)
    guards=list(q,spec.rifle)
    targets={}
    for i,a in ipairs(guards) do
      local y=19+spec.offsets[i]+spec.yoff
      targets[i]=y
      if not need(a.HasProperty("Stance") and a.Health==a.MaxHealth,"guard-start") then return end
      a.Stance="HoldFire"
      place(a,33,y)
    end
    enter("guard-march",1250)
  elseif phase=="guard-march" and age>=20 then
    for i,a in ipairs(guards) do if not atXY(a,33,targets[i]) then return end end
    for i,a in ipairs(guards) do
      a.Stop()
      a.Stance="Defend"
      log("guard","i="..i.." x="..a.Location.X.." y="..a.Location.Y.." hp="..a.Health.." stance="..a.Stance)
      if not need(a.Stance=="Defend","guard-stance") then return end
    end
    buyEngineer(1)
  elseif phase=="recruit" and n(p,spec.eng)==1 and not producer.IsProducing(spec.eng) then
    subj=list(p,spec.eng)[1]
    if not need(budget-funds(p)==spec.price and subj.Health==spec.hp and subj.Owner==p,"purchase") then return end
    log("paid","attempt="..tries.." debit="..(budget-funds(p)).." elapsed="..age.." hp="..subj.Health)
    place(subj,18,19+spec.yoff)
    enter("staging",1000)
  elseif phase=="staging" and age>5 and atXY(subj,18,19+spec.yoff) then
    if tries==1 then
      for i,a in ipairs(guards) do if not need(atXY(a,33,targets[i]) and a.Health==a.MaxHealth and a.Stance=="Defend","guard-drift") then return end end
    elseif not need(n(q,spec.rifle)==0,"guard-returned") then return end
    startCapture()
  elseif phase=="cross" then
    if tries==1 and not live(subj) then
      if not need(death and not captured and yard.Owner==q and n(q,spec.rifle)==spec.guards,"not-a-kill") then return end
      witness("denied")
      for _,a in ipairs(guards) do
        if live(a) then a.Stop();a.Destroy() end
      end
      enter("clear",480)
    elseif tries==2 then
      if live(subj) and subj.Location.X>=37 and not arrived then
        arrived=now
        log("near","elapsed="..age.." x="..subj.Location.X.." y="..subj.Location.Y)
      end
      if death then finish(false,"open-kill");return end
      if captured and now-captured>=18 then
        witness("opened")
        if not need(yard.Owner==p and has(p,spec.yard) and not has(q,spec.yard) and n(p,spec.yard)==1 and n(q,spec.yard)==0 and yard.Health==yard.MaxHealth,"ownership") then return end
        if not need(p.PowerProvided==attackerPower+100 and q.PowerProvided==defenderPower-100,"power-swing") then return end
        if not need(n(p,spec.eng)==spec.reuse and (spec.reuse==0 or (live(subj) and subj.Health==spec.hp and captured-origin>=375)),"consumption") then return end
        amountAfter=funds(p)
        local accepted=yard.Build({spec.plant})
        log("follow","id="..spec.plant.." returnValue="..tostring(accepted).." busy="..tostring(yard.IsProducing(spec.plant)).." cash="..amountAfter)
        if not need(accepted and yard.IsProducing(spec.plant),"foreign-queue") then return end
        enter("follow",1200)
      end
    end
  elseif phase=="clear" and age>=150 then
    if n(q,spec.rifle)~=0 or n(p,spec.eng)~=0 then return end
    for _,a in ipairs(Map.ActorsInWorld) do
      if live(a) and (a.Owner==p or a.Owner==q) and a.HasProperty("Health") and a.Type~=spec.home and a.Type~=spec.yard and a.Type~=spec.plant and a.Type~=spec.power and a.Type~=spec.producer and a.Type~=spec.barracks then
        log("residual","id="..a.Type)
        finish(false,"field-not-clear");return
      end
    end
    if not need(n(q,spec.yard)==1 and yard.Health==yard.MaxHealth and n(p,spec.producer)==1 and funds(p)==sourceCash-spec.price,"reset") then return end
    witness("withdrawn")
    buyEngineer(2)
  elseif phase=="follow" and amountAfter-funds(p)==spec.bill then
    if not entered then entered=now end
    if now-entered>=20 then
      if not need(yard.IsProducing(spec.plant) and yard.Owner==p and not has(q,spec.yard),"lost-queue") then return end
      log("foreign-debit","id="..spec.plant.." debit="..spec.bill.." elapsed="..(entered-at).." placement=unproven")
      witness("after")
      finish(true,"complete")
    end
  end
end

return {
  world=world_loaded,
  tick=case_tick,
  done=function() return ended end,
  success=function() return passed end,
  finalize=function()
    if p and oa then p.MarkFailedObjective(oa) end
    if q and ob then q.MarkFailedObjective(ob) end
  end
}
end
local cases={}
for _,spec in ipairs(specs) do cases[#cases+1]=make_case(spec) end
local completed=false
WorldLoaded=function()
  for _,c in ipairs(cases) do c.world() end
end
Tick=function()
  if completed then return end
  local all=true
  for _,c in ipairs(cases) do
    if not c.done() then c.tick() end
    if not c.done() then all=false end
  end
  if all then
    completed=true
    local success=true
    for _,c in ipairs(cases) do if c.success()~=true then success=false end end
    print("[CAPTURE01BATCH] success="..tostring(success).." completed="..#cases)
    for _,c in ipairs(cases) do c.finalize() end
  end
end
