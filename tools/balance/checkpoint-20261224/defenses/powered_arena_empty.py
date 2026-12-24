"""Locked faction, powered fixed structure extension. Use driver slot 3 only."""
import sys,pathlib,json,re,os,hashlib
here=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'harness'))
import arena_batch as h
h.arena.DEV=here/'runtime-lean-empty'
def fingerprints_without_map_previews(dev):
    yaml=hashlib.sha256()
    mod=h.arena.ROOT/'mods'/'cameo'
    for path in sorted(mod.rglob('*.yaml')):
        relative=path.relative_to(mod)
        if relative.parts and relative.parts[0]=='maps':
            continue
        data=path.read_bytes()
        target=dev/'mods'/'cameo'/relative
        if not target.is_file() or target.read_bytes()!=data:
            raise ValueError(f'Stale DEV copy of {relative}')
        yaml.update(relative.as_posix().encode()+b'\0'+data)
    binaries=hashlib.sha256()
    for path in sorted(dev.glob('OpenRA*.dll')):
        binaries.update(path.name.encode()+b'\0'+path.read_bytes())
    return yaml.hexdigest()[:16],binaries.hexdigest()
h.arena.fingerprints=fingerprints_without_map_previews
variant=os.environ.get('CAMEO_DEFENSE_VARIANT','baseline')
if variant not in ('baseline','guard400','guardfire150'):raise ValueError('Unknown variant')
expected=None
original_map=h.arena.make_map
def make_map(folder,factions,cases):
    original_map(folder,factions,cases)
    p=folder/'map.yaml';s=p.read_text(encoding='utf8')
    key='\t\tPlayable: True\n'
    assert s.count(key)==1,'playable reference changed'
    p.write_text(s.replace(key,key+'\t\tLockFaction: True\n'),encoding='utf8')
    if variant!='baseline':
        rule={'guard400':'\ntd_gdi_guardtower:\n\tValued:\n\t\tCost: 400\n\tPower:\n\t\tAmount: -20\n',
              'guardfire150':'\ntd_gdi_guardtower:\n\tFirepowerMultiplier@GUARDTUNING:\n\t\tModifier: 150\n\t\tRequiresCondition: !td_gdi_upgrade_armorpiercingbullets\n'}[variant]
        with (folder/'rules.yaml').open('a',encoding='utf8') as f:f.write(rule)
h.arena.make_map=make_map
def powered(cases,rooms=1):
    if rooms!=1:raise ValueError('Powered extension supports one room')
    assert expected,'No expected factions'
    template=(here/'arena_safe.lua').read_text(encoding='utf8')
    assert template.count('FIXTURES')==1
    text=template.replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))
    old='    left=team(c[1],c[2],x1,p,c[7],c[5]>=12 and west or east)'
    assert text.count(old)==1
    text=text.replace(old,'''    for k=1,5 do
        if c[7]=="fixed" then Actor.Create("scrin_reactor",true,{Owner=p,Location=CPos.New(4+4*k,8)}) end
        if c[8]=="fixed" then Actor.Create("scrin_reactor",true,{Owner=q,Location=CPos.New(4+4*k,88)}) end
    end
'''+old)
    old='        local a,ha=state(left)'
    assert text.count(old)==1
    text=text.replace(old,'''        if c[7]=="fixed" and p.PowerState~="Normal" then error("left power") end
        if c[8]=="fixed" and q.PowerState~="Normal" then error("right power") end
        print("POWER_OK "..ix)
'''+old)
    old='    objective=p.AddPrimaryObjective("Measure controlled exchanges.")'
    assert text.count(old)==1
    text=text.replace(old,'''    if string.lower(p.Faction)~="%s" or string.lower(q.Faction)~="%s" then error("faction mismatch "..p.Faction..","..q.Faction) end
    print("FACTION_OK "..string.lower(p.Faction)..","..string.lower(q.Faction))
'''%tuple(expected)+old)
    return text
h.render=powered
if __name__=='__main__':
    from datetime import datetime,timezone
    import time
    run=len(sys.argv)>1 and sys.argv[1]=='run'
    if run:
        plan,_=h.read_plan(pathlib.Path(sys.argv[sys.argv.index('--plan')+1]))
        expected=plan['batches'][int(sys.argv[sys.argv.index('--batch')+1])]['factions']
    out=pathlib.Path(sys.argv[sys.argv.index('--out')+1]) if run else None
    existed=out.exists() if run else False
    start=datetime.now(timezone.utc);timer=time.monotonic();status='failed';reason=''
    try:
        if run and '--rooms' in sys.argv and sys.argv[sys.argv.index('--rooms')+1]!='1':
            raise ValueError('Powered extension supports one room')
        h.main()
        if run:
            receipt=json.loads((out/'receipt.json').read_text(encoding='utf8'))
            log=(pathlib.Path(receipt['support'])/'Logs/lua.log').read_text(encoding='utf-8-sig')
            fixtures=json.loads((out/'fixtures.json').read_text(encoding='utf8'))
            seen=[int(v) for v in re.findall(r'^POWER_OK (\d+)',log,re.M)]
            assert seen==list(range(1,len(fixtures)+1)),'power proof mismatch'
            assert re.findall(r'^FACTION_OK ([^\r\n]+)',log,re.M)==[','.join(expected)],'faction proof mismatch'
            print('Power and faction verified for',len(seen),'rounds')
        status='verified'
    except BaseException as e:
        reason=repr(e);raise
    finally:
        if run and not existed and out.exists():
            rec=dict(start_utc=start.isoformat(),end_utc=datetime.now(timezone.utc).isoformat(),
                     wall_seconds=round(time.monotonic()-timer,3),status=status,reason=reason,driver=3,
                     power_gate='POWER_OK each round',faction_gate='FACTION_OK',factions=expected,variant=variant)
            (out/'driver-receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')




