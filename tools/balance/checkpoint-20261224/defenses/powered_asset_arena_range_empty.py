"""Powered, faction-locked protected-asset tests for fixed defenses."""
import sys,pathlib,json,re,os,hashlib
here=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'harness'))
import arena_batch as h
h.arena.DEV=pathlib.Path(os.environ.get('CAMEO_DEFENSE_DEV_ROOT', str(here/'runtime-lean-empty'))).resolve()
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
base_fixture=h.fixture
def fixture_asset(r):
    return base_fixture(r)+[r['asset']]
h.fixture=fixture_asset
variant=os.environ.get('CAMEO_DEFENSE_VARIANT','baseline')
if variant not in ('baseline','guard300'):raise ValueError('Unknown variant')
expected=None
original_map=h.arena.make_map
def make_map(folder,factions,cases):
    original_map(folder,factions,cases)
    p=folder/'map.yaml';s=p.read_text(encoding='utf8')
    key='\t\tPlayable: True\n'
    assert s.count(key)==1,'playable reference changed'
    p.write_text(s.replace(key,key+'\t\tLockFaction: True\n'),encoding='utf8')
    if variant=='guard300':
        rule='\ntd_gdi_guardtower:\n\tValued:\n\t\tCost: 300\n\tPower:\n\t\tAmount: -15\n'
        with (folder/'rules.yaml').open('a',encoding='utf8') as f:f.write(rule)
h.arena.make_map=make_map
def powered(cases,rooms=1):
    if rooms!=1:raise ValueError('Powered extension supports one room')
    assert expected,'No expected factions'
    template=(here/'arena_asset_range.lua').read_text(encoding='utf8')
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
    text=text.replace(old,'''        if c[7]=="fixed" and p.PowerState~="Normal" then print("BATCH_FAIL left power "..ix); p.MarkFailedObjective(objective); return end
        if c[8]=="fixed" and q.PowerState~="Normal" then print("BATCH_FAIL right power "..ix); p.MarkFailedObjective(objective); return end
        print("POWER_OK "..ix)
'''+old)
    old='    objective=p.AddPrimaryObjective("Measure protected-asset defense.")'
    assert text.count(old)==1
    text=text.replace(old,old+'''
    if string.lower(p.Faction)~="%s" or string.lower(q.Faction)~="%s" then print("FACTION_FAIL "..p.Faction..","..q.Faction); p.MarkFailedObjective(objective); return end
    print("FACTION_OK "..string.lower(p.Faction)..","..string.lower(q.Faction))
'''%tuple(expected))
    return text
h.render=powered

def add_asset_receipts(out, expected_fixtures, support):
    log_path=pathlib.Path(support)/'Logs'/'lua.log'
    log=log_path.read_text(encoding='utf-8-sig')
    init=re.findall(r'^ASSET_INIT (\d+),([^,]+),(-?\d+),(-?\d+),(\d+),(\d+),(\d+)$',log,re.M)
    end=re.findall(r'^ASSET_END (\d+),(\d+),(\d+),(\d+),(-?\d+),(\d+),(-?\d+),(\d+),(\d+),(\d+)$',log,re.M)
    hits=re.findall(r'^ASSET_HIT (\d+),(-?\d+),([^,]+),(\d+)$',log,re.M)
    paths=re.findall(r'^ASSET_PATH (\d+),(-?\d+),(\d+),(\d+)$',log,re.M)
    defense=re.findall(r'^DEFENSE_HIT (\d+),(-?\d+),([^,]+),([^,]+),(\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+)$',log,re.M)
    assert len(init)==len(expected_fixtures)==len(end)==len(paths),'protected-asset event count mismatch'
    assert [int(x[0]) for x in init]==list(range(1,len(init)+1)),'protected-asset init order mismatch'
    assert [int(x[0]) for x in end]==list(range(1,len(end)+1)),'protected-asset end order mismatch'
    by_hit={int(x[0]):x for x in hits}
    by_defense={int(x[0]):x for x in defense}
    by_path={int(x[0]):x for x in paths}
    receipts=json.loads((out/'actor_receipts.json').read_text(encoding='utf8'))
    for i,(start,finish,pathrow,fixture_row,receipt) in enumerate(zip(init,end,paths,expected_fixtures,receipts),1):
        a=tuple(map(int,start[2:]))
        e=tuple(map(int,finish[1:]))
        if i in by_hit:
            hit=by_hit[i]
            asset_hit=dict(ticks=int(hit[1]),source=hit[2],damage=int(hit[3]))
        else:
            asset_hit=None
        if i in by_defense:
            hit=by_defense[i]
            sx,sy,tx,ty=map(int,hit[5:9])
            import math
            defense_hit=dict(ticks=int(hit[1]),source=hit[2],target=hit[3],damage=int(hit[4]),
                source_cell=[sx,sy],target_cell=[tx,ty],distance_cells=round(math.hypot(sx-tx,sy-ty),2))
        else:
            defense_hit=None
        receipt['protected_asset']=dict(actor=fixture_row[8],position=[int(start[2]),int(start[3])],
            hp_start=int(start[4]),nearest_tower_cells=int(start[5]),minimum_tower_spacing=int(start[6]),hp_end=e[1],ticks=e[0],
            first_asset_damage_ticks=e[3] if e[3]>=0 else None,total_asset_damage=e[4],
            first_defense_hit=defense_hit,asset_hit=asset_hit,
            first_defense_damage_ticks=e[5] if e[5]>=0 else None,total_defense_damage=e[6],
            closest_enemy_cells=int(pathrow[1]),attackers_within_one_cell=int(pathrow[2]),live_attackers_at_end=int(pathrow[3]),
            minimum_tower_spacing_end=e[8])
    (out/'asset_receipts.json').write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf8')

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
            fixtures=json.loads((out/'fixtures.json').read_text(encoding='utf8'))
            receipt=json.loads((out/'receipt.json').read_text(encoding='utf8'))
            log=(pathlib.Path(receipt['support'])/'Logs/lua.log').read_text(encoding='utf-8-sig')
            seen=[int(v) for v in re.findall(r'^POWER_OK (\d+)',log,re.M)]
            assert seen==list(range(1,len(fixtures)+1)),'power proof mismatch'
            assert re.findall(r'^FACTION_OK ([^\r\n]+)',log,re.M)==[','.join(expected)],'faction proof mismatch'
            add_asset_receipts(out,fixtures,receipt["support"])
            print('Power, faction and protected-asset proof verified for',len(seen),'rounds')
        status='verified'
    except BaseException as e:
        reason=repr(e);raise
    finally:
        if run and not existed and out.exists():
            rec=dict(start_utc=start.isoformat(),end_utc=datetime.now(timezone.utc).isoformat(),
                     wall_seconds=round(time.monotonic()-timer,3),status=status,reason=reason,driver=3,
                     power_gate='POWER_OK each round and continuously Normal',faction_gate='FACTION_OK',
                     factions=expected,variant=variant,protected_asset='td_gdi_barracks behind the tower formation (4 cells from rear row)')
            (out/'driver-receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')






