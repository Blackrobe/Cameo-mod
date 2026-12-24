from pathlib import Path
base=Path(r'C:/BALANCE_LAB\economy')
src=base/'run_palace_airstrike_probe_20261224T0508Z.py'
dst=base/'run_palace_airstrike_probe_20261224T0512Z.py'
s=src.read_text(encoding='utf-8').replace('20261224T0508Z','20261224T0512Z')
old='''map_text=patch_player(map_text,'Multi1','harkonnen',False)
map_path.write_text(map_text,encoding='utf-8')'''
new='''map_text=patch_player(map_text,'Multi1','harkonnen',False)
ref_marker='\\tPlayerReference@Referee:'
ref_start=map_text.index(ref_marker)
ref_end=map_text.find('\\n\\tPlayerReference@',ref_start+len(ref_marker))
ref_end=len(map_text) if ref_end<0 else ref_end
ref_block=map_text[ref_start:ref_end]
ref_block,n_playable=re.subn(r'(?m)^\\t\\tPlayable: .+$','\\t\\tPlayable: False',ref_block)
ref_block,n_required=re.subn(r'(?m)^\\t\\tRequired: .+$','\\t\\tRequired: False',ref_block)
if n_playable!=1 or n_required!=1: raise ValueError('Referee must be disabled as local playable slot')
map_text=map_text[:ref_start]+ref_block+map_text[ref_end:]
if not re.search(r'(?m)^\\t\\tPlayable: True$',map_text[map_text.index('\\tPlayerReference@Multi0:'):]): raise ValueError('Multi0 must be first playable participant')
map_path.write_text(map_text,encoding='utf-8')'''
if old not in s: raise SystemExit('map patch insertion point missing')
s=s.replace(old,new,1)
old2='''  p = Player.GetPlayer("Multi0"); q = Player.GetPlayer("Multi1")
  objective = p.AddPrimaryObjective("Atreides Palace airstrike fixture")
  qObjective = q.AddPrimaryObjective("Atreides Palace airstrike fixture opponent")'''
new2='''  p = Player.GetPlayer("Multi0"); q = Player.GetPlayer("Multi1")
  if p == nil or q == nil then log("result success=false reason=player-reference-resolution") return end
  if p.InternalName ~= "Multi0" or q.InternalName ~= "Multi1" or p.Faction ~= "atreides" or q.Faction ~= "harkonnen" or p.IsBot or q.IsBot then
    log("result success=false reason=owner-identity-check sideA=" .. p.InternalName .. "/" .. p.Faction .. "/bot=" .. tostring(p.IsBot) .. " sideB=" .. q.InternalName .. "/" .. q.Faction .. "/bot=" .. tostring(q.IsBot))
    return
  end
  objective = p.AddPrimaryObjective("Atreides Palace airstrike fixture")
  qObjective = q.AddPrimaryObjective("Atreides Palace airstrike fixture opponent")'''
if old2 not in s: raise SystemExit('WorldLoaded guard insertion point missing')
s=s.replace(old2,new2,1)
dst.write_text(s,encoding='utf-8')
print(dst)
