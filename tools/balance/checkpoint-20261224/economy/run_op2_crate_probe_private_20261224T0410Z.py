from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,sys,time
source=Path(r'C:/BUILDUSER\repo\Cameo-mod-worktrees\balance-20261224-economy')
sys.path.insert(0,str(source/'tools'/'ai'))
import run_ai_match_batch as duel
root=Path(r'C:/BALANCE_LAB')
runtime=root/'economy/runtime-op2-private-20261224T0318Z'
output=root/'economy/op2-crate-probes-private-20261224T0410Z'
output.mkdir(parents=True,exist_ok=False)
duel.REPO_ROOT=source
duel.DEFAULT_MAP=source/'mods/cameo/maps/_ra_a-nuclear-winter.oramap'
duel.TEMPLATE_MAP=source/'mods/cameo/maps/ai_duel_gate_20260928'
duel.UNIT_GROUP_SEARCH=(source/'mods/cameo/rules',source/'mods/cameo/ContentPacks')
FIXTURE='''test_op2_recovery:\n\tInherits: CRATE\n\t-GiveCashCrateAction:\n\t-GrantExternalConditionCrateAction@cloak:\n\t-GrantExternalConditionCrateAction@invuln:\n\t-GrantExternalConditionCrateAction@crate-armor:\n\t-GrantExternalConditionCrateAction@crate-firepower:\n\t-GrantExternalConditionCrateAction@crate-speed:\n\t-DuplicateUnitCrateAction:\n\t-HealActorsCrateAction:\n\t-LevelUpCrateAction:\n'''
LUA=r'''local p,q,objective,qObjective,started,phase,phaseAt,finished,scout,crate,builder,factory,crateCell,siteCell,positiveBefore,crateCollectedAt
local factionType="__FACTION__"
local scoutType="__SCOUT__"
local builderType="__BUILDER__"
local factoryType="__FACTORY__"
local supportTypes={__SUPPORTS__}
local function liveActors(actorType)
  local live={}
  for _,a in ipairs(p.GetActorsByType(actorType)) do
    if a.IsInWorld and not a.IsDead then table.insert(live,a) end
  end
  return live
end
local function liveCount(actorType) return #liveActors(actorType) end
local function insideBounds(x,y) return x>=2 and x<=99 and y>=2 and y<=69 end
local function cellClear(cell,ignore)
  if not insideBounds(cell.X,cell.Y) then return false end
  local terrain=Map.TerrainType(cell)
  if string.sub(terrain,1,5)~="Clear" then return false end
  for _,a in ipairs(Map.ActorsInCircle(Map.CenterOfCell(cell),WDist.FromCells(1))) do
    if a.IsInWorld and a~=ignore then return false end
  end
  return true
end
local function areaClear(center,ignore)
  for dy=-1,1 do
    for dx=-1,1 do
      local cell=CPos.New(center.X+dx,center.Y+dy)
      if not cellClear(cell,ignore) then return false end
    end
  end
  return true
end
local function findOpenArea(origin,ignore,minDist,maxDist)
  for radius=2,maxDist do
    local minX=math.max(2,origin.X-radius);local maxX=math.min(99,origin.X+radius)
    local minY=math.max(2,origin.Y-radius);local maxY=math.min(69,origin.Y+radius)
    for y=minY,maxY do
      for x=minX,maxX do
        local dx,dy=x-origin.X,y-origin.Y
        local dist=math.abs(dx)+math.abs(dy)
        if dist>=minDist and dist<=maxDist and areaClear(CPos.New(x,y),ignore) then
          return CPos.New(x,y)
        end
      end
    end
  end
  return nil
end
local function finish(ok,reason)
  if finished then return end
  finished=true
  local builders=liveCount(builderType);local factories=liveCount(factoryType)
  print("[OP2-PROBE] result success="..tostring(ok).." reason="..reason.." tick="..DateTime.GameTime.." builders="..builders.." factories="..factories)
  q.MarkFailedObjective(qObjective)
  p.MarkFailedObjective(objective)
end
local function createCrate(kind)
  crateCell=findOpenArea(scout.Location,scout,2,14)
  if not crateCell then finish(false,kind.."-no-3x3-clear-ground");return end
  local owner=Player.GetPlayer("Neutral")
  crateCollectedAt=nil
  crate=Actor.Create(kind,true,{Owner=owner,Location=crateCell})
  if not crate then finish(false,kind.."-crate-create-failed");return end
  phaseAt=DateTime.GameTime
  phase=kind=="test_op2_recovery" and "spawn-positive" or "spawn-control"
  print("[OP2-PROBE] crate-create-issued kind="..kind.." owner="..owner.InternalName.." cell="..crateCell.X..","..crateCell.Y.." tick="..phaseAt)
end
local function tryDeploy()
  local builders=liveActors(builderType)
  if #builders~=1 then finish(false,"positive-builder-count-"..#builders);return end
  builder=builders[1]
  local dx=math.abs(builder.Location.X-scout.Location.X);local dy=math.abs(builder.Location.Y-scout.Location.Y)
  print("[OP2-PROBE] positive-reward type="..builder.Type.." owned="..tostring(builder.Owner==p).." collector_distance="..math.max(dx,dy).." location="..builder.Location.X..","..builder.Location.Y)
  if builder.Owner~=p or math.max(dx,dy)>1 then finish(false,"wrong-owner-or-distant-reward");return end
  siteCell=findOpenArea(builder.Location,builder,4,24)
  if not siteCell then finish(false,"no-clear-3x3-factory-site");return end
  builder.Move(siteCell)
  phase="move-to-factory-site";phaseAt=DateTime.GameTime
  print("[OP2-PROBE] native-move-issued type="..builder.Type.." target="..siteCell.X..","..siteCell.Y.." tick="..phaseAt)
end
WorldLoaded=function()
  p=Player.GetPlayer("Multi0");q=Player.GetPlayer("Multi1")
  objective=p.AddPrimaryObjective("Outpost 2 crate recovery test")
  qObjective=q.AddPrimaryObjective("Outpost 2 crate recovery test opponent")
  started=DateTime.GameTime
  print("[OP2-PROBE] loaded expected="..factionType.." faction="..p.Faction.." pbot="..tostring(p.IsBot).." qbot="..tostring(q.IsBot).." cash="..p.Cash)
end
Tick=function()
  if finished then return end
  local elapsed=DateTime.GameTime-started
  if not scout and elapsed>=10 then
    if p.Faction~=factionType or p.IsBot then finish(false,"wrong-player-or-bot");return end
    local scouts=liveActors(scoutType)
    if #scouts~=1 then finish(false,"starting-scout-count-"..#scouts);return end
    local convecs=liveActors(builderType)
    if #convecs~=1 then finish(false,"starting-convec-count-"..#convecs);return end
    scout=scouts[1]
    for _,a in ipairs(convecs) do a.Destroy() end
    for _,actorType in ipairs(supportTypes) do
      for _,a in ipairs(liveActors(actorType)) do a.Destroy() end
    end
    phase="remove-starting-builders";phaseAt=DateTime.GameTime
    print("[OP2-PROBE] starting-scout type="..scout.Type.." owner="..scout.Owner.InternalName.." cell="..scout.Location.X..","..scout.Location.Y.." starting_scouts="..#scouts.." starting_convecs="..#convecs.." removed_starting_convecs="..#convecs.." tick="..phaseAt)
  end
  if phase=="remove-starting-builders" and DateTime.GameTime>=phaseAt+5 then
    if liveCount(builderType)~=0 or liveCount(factoryType)~=0 then finish(false,"base-remains-after-reset");return end
    positiveBefore=liveCount(builderType)
    print("[OP2-PROBE] no-base-check builder_count="..positiveBefore.." factory_count="..liveCount(factoryType))
    createCrate("test_op2_recovery")
  elseif phase=="spawn-positive" or phase=="spawn-control" then
    if DateTime.GameTime>phaseAt then
      if not crate or not crate.IsInWorld then finish(false,"crate-not-in-world-after-tick");return end
      if not scout.IsInWorld or scout.IsDead then finish(false,"scout-gone-before-crate-move");return end
      local nextPhase=phase=="spawn-positive" and "collect-positive" or "collect-control"
      scout.Move(crateCell)
      phase=nextPhase;phaseAt=DateTime.GameTime
      print("[OP2-PROBE] native-scout-move-issued target="..crateCell.X..","..crateCell.Y.." tick="..phaseAt)
    end
  elseif phase=="collect-positive" then
    local builders=liveActors(builderType)
    if #builders>0 then tryDeploy()
    elseif not crate.IsInWorld then
      if not crateCollectedAt then crateCollectedAt=DateTime.GameTime;print("[OP2-PROBE] forced-crate-collected tick="..crateCollectedAt)
      elseif DateTime.GameTime-crateCollectedAt>30 then finish(false,"crate-collected-without-convec");return end
    elseif DateTime.GameTime-phaseAt>500 then finish(false,"positive-crate-not-collected");return end
  elseif phase=="move-to-factory-site" then
    if builder.IsIdle and builder.Location.X==siteCell.X and builder.Location.Y==siteCell.Y then
      builder.Deploy();phase="deploying-factory";phaseAt=DateTime.GameTime
      print("[OP2-PROBE] native-deploy-issued type="..builder.Type.." cell="..builder.Location.X..","..builder.Location.Y.." tick="..phaseAt)
    elseif DateTime.GameTime-phaseAt>700 then finish(false,"convec-did-not-reach-clear-site");return end
  elseif phase=="deploying-factory" then
    local factories=liveActors(factoryType)
    if #factories==1 then
      factory=factories[1]
      print("[OP2-PROBE] factory-deployed type="..factory.Type.." owned="..tostring(factory.Owner==p).." builders="..liveCount(builderType).." tick="..DateTime.GameTime)
      if factory.Owner~=p or liveCount(builderType)~=0 then finish(false,"factory-owner-or-transform-count");return end
      createCrate("crate")
    elseif DateTime.GameTime-phaseAt>100 then finish(false,"native-deploy-did-not-create-factory");return end
  elseif phase=="collect-control" then
    if not crate.IsInWorld then phase="verify-control";phaseAt=DateTime.GameTime;print("[OP2-PROBE] ordinary-crate-collected tick="..phaseAt)
    elseif DateTime.GameTime-phaseAt>500 then finish(false,"ordinary-crate-not-collected");return end
  elseif phase=="verify-control" and DateTime.GameTime>=phaseAt+20 then
    local builders=liveCount(builderType);local factories=liveCount(factoryType)
    if builders~=0 or factories~=1 then finish(false,"existing-base-reward-count");return end
    finish(true,"positive-deploy-and-existing-base-control")
  end
  if elapsed>5000 and not finished then finish(false,"timeout") end
end
'''
def sha(path):return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
def patch_player(text,ref,faction,playable,lock=False):
    marker=f'\tPlayerReference@{ref}:';start=text.index(marker);end=text.find('\n\tPlayerReference@',start+len(marker));end=end if end>=0 else len(text)
    block=text[start:end]
    block,n=re.subn(r'(?m)^\t\tBot:.*\n','',block)
    if (ref!='Referee' and n!=1) or (ref=='Referee' and n!=0):raise ValueError(f'{ref}: unexpected Bot count {n}')
    block,n1=re.subn(r'(?m)^\t\tPlayable: .+$',f'\t\tPlayable: {str(playable)}',block)
    block,n2=re.subn(r'(?m)^\t\tFaction: .+$',f'\t\tFaction: {faction}',block)
    if n1!=1 or n2!=1:raise ValueError(f'{ref}: playable/faction shape changed')
    if ref=='Referee':
        block,n3=re.subn(r'(?m)^\t\tRequired: .+$','\t\tRequired: False',block)
        if n3!=1:raise ValueError('Referee Required field missing')
    if lock:
        block,n3=re.subn(r'(?m)^(\t\tFaction: .+)$',r'\1\n\t\tLockFaction: True\n\t\tStartingUnitsClass: empty',block)
        if n3!=1:raise ValueError('Could not lock faction and starting units')
    return text[:start]+block+text[end:]
def run_case(faction,other,scout,builder,factory,supports):
    tag=f'op2-crate-{faction}-private-20261224T0410Z';folder=output/tag;folder.mkdir()
    variant=folder/'variants'/tag
    matchup={'side_a':{'faction':faction,'bot':'hard'},'side_b':{'faction':other,'bot':'hard'},'variant':tag}
    duel.write_variant_from_oramap(duel.DEFAULT_MAP,variant,matchup,1)
    mp=variant/'map.yaml';map_text=mp.read_text(encoding='utf-8')
    map_text=patch_player(map_text,'Multi0',faction,True,True)
    map_text=patch_player(map_text,'Multi1',other,False,True)
    map_text=patch_player(map_text,'Referee','td_gdi',False)
    if re.search(r'(?m)^\t\tBot:',map_text):raise ValueError('Bot entry remains in crate probe map')
    mp.write_text(map_text,encoding='utf-8')
    lua=LUA.replace('__FACTION__',faction).replace('__SCOUT__',scout).replace('__BUILDER__',builder).replace('__FACTORY__',factory)
    lua=lua.replace('__SUPPORTS__',','.join('"'+x+'"'for x in supports))
    lr=variant/duel.HARNESS_RULES_NAME;rule_text=lr.read_text(encoding='utf-8')
    if not rule_text.startswith('World:'):raise ValueError('Unexpected generated test rules')
    rule_text=rule_text.replace('World:','World:\n\tLuaScript:\n\t\tScripts: op2_probe.lua',1)
    if rule_text.count('Factions: td_gdi')!=1:raise ValueError('Expected single duel_empty faction scope')
    rule_text=rule_text.replace('Factions: td_gdi','Factions: td_gdi, eden, plymouth',1)
    rule_text+='\n'+FIXTURE
    if rule_text.count('ShortGameCheckboxEnabled: True')!=1:raise ValueError('Expected short-game option in test fixture')
    rule_text=rule_text.replace('ShortGameCheckboxEnabled: True','ShortGameCheckboxEnabled: False',1)
    lr.write_text(rule_text,encoding='utf-8')
    (variant/'op2_probe.lua').write_text(lua,encoding='utf-8')
    leaf=duel.prepare_match_support(folder,folder/'variants',tag,1,0,1,'dev')
    args=['Game.Mod=cameo-dev','Sound.Device=none','Game.Platform=Null',f'Engine.EngineDir={runtime}',f'Engine.ModSearchPaths={runtime/"mods"}',f'Engine.SupportDir={leaf}',f'Launch.Map={tag}',f'Launch.Benchmark={duel.BENCHMARK_PREFIX}']
    started=datetime.now(timezone.utc).isoformat();wall=time.monotonic()
    code,console,status=duel.run_match(runtime/'OpenRA.exe',runtime,args,300,leaf/'Logs'/'debug.log',120)
    elapsed=round(time.monotonic()-wall,2);(folder/'console.log').write_text(console,encoding='utf-8')
    logs=leaf/'Logs';exceptions=sorted(x.name for x in logs.glob('exception-*.log'))
    markers=[]
    for log in logs.glob('*'):
        if log.is_file():
            try:markers.extend(line for line in log.read_text(encoding='utf-8',errors='replace').splitlines()if '[OP2-PROBE]' in line)
            except OSError:pass
    markers.extend(line for line in console.splitlines()if '[OP2-PROBE]' in line)
    success=any('result success=true' in line for line in markers)
    result={'faction':faction,'opponent_slot':other,'classification':'scripted human-rules crate probe; no Bot entries; ShortGameCheckboxEnabled=False map-loss-control fixture; actual light-start faction Scout; starting Convec and support units removed; test-only forced crate; native Scout movement and Convec Deploy; ordinary CRATE existing-base control','runtime':str(runtime),'runtime_common_sha256':sha(runtime/'OpenRA.Mods.Common.dll'),'runtime_misc_sha256':sha(runtime/'mods/cameo/rules/misc.yaml'),'expected_misc_sha256':'aab4883e3276d4943233771f46473b67a29355218c388be70ceb7891cbc5c2ed','map_sha256':sha(mp),'rules_sha256':sha(lr),'lua_sha256':sha(variant/'op2_probe.lua'),'fixture_rules_sha256':sha(lr),'exit_code':code,'status':status,'elapsed_seconds':elapsed,'exceptions':exceptions,'success_marker':success,'markers':markers,'logs':str(logs),'started_utc':started}
    (folder/'proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2),flush=True)
    if code!=0 or status!='ok' or exceptions or not success:raise RuntimeError(f'OP2 crate probe failed: {folder}')
    return result
results=[]
results.append(run_case('eden','plymouth','eden_scout','eden_convec_structure_factory','eden_factory_structure',['eden_lynx_laser','eden_lynx_railgun']))
results.append(run_case('plymouth','eden','plymouth_scout','plymouth_convec_structure_factory','plymouth_structure_factory',['plymouth_lynx_microwave','plymouth_lynx_rpg']))
(output/'summary.json').write_text(json.dumps({'runs':results},indent=2)+'\n',encoding='utf-8');print('SUMMARY',json.dumps([{'faction':x['faction'],'success':x['success_marker'],'exceptions':x['exceptions']}for x in results]),flush=True)