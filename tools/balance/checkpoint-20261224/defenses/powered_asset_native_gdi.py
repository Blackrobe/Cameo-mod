"""Protected-asset and aircraft checks with native Tiberian Dawn GDI power plants."""
import sys,pathlib,json,re,hashlib,importlib.util,time,os
from datetime import datetime,timezone
here=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('powered_asset_base',here/'powered_asset_arena_range_empty.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
h=base.h
base_fixture=h.fixture
expected=None

# Keep the base harness's protected-asset fixture and append audited power draw.
def fixture_native(r):
    return base_fixture(r)+[int(r.get('power_per_actor',0)),int(r.get('asset_power',0)),
                            int(r.get('asset_defense_count',r['count']))]
h.fixture=fixture_native

def render_native(cases,rooms=1):
    text=base.powered(cases,rooms)
    exposed=os.environ.get('CAMEO_DEFENSE_CONTROL') == 'exposed'
    direct_attack=os.environ.get('CAMEO_DEFENSE_ATTACK_ASSET') == '1'
    if exposed:
        old='local behind=c[2]>7 and 8 or 4'
        assert text.count(old)==1,'protected-asset spacing expression changed'
        text=text.replace(old,'local behind=c[12]>7 and 8 or 4')
        old='print("BATCH_INIT "..ix..","..a..","..ha..","..b..","..hb..","..left[1].CenterPosition.Z..","..right[1].CenterPosition.Z)'
        assert text.count(old)==1,'empty defender trace insertion point changed'
        text=text.replace(old,'print("BATCH_INIT "..ix..","..a..","..ha..","..b..","..hb..","..(left[1] and left[1].CenterPosition.Z or 0)..","..right[1].CenterPosition.Z)')
        old='if a==0 or b==0 or t>=1250 then'
        assert text.count(old)==1,'empty defender completion condition changed'
        text=text.replace(old,'if (a==0 and cases[ix][2]>0) or b==0 or t>=1250 then')
    if direct_attack:
        old='if c[8]~="fixed" then for _,u in ipairs(right) do if not u.IsDead then u.AttackMove(CPos.New(asset.Location.X,asset.Location.Y)) end end end'
        assert text.count(old)==1,'asset attack-move order changed'
        text=text.replace(old,'if c[8]~="fixed" then for _,u in ipairs(right) do if not u.IsDead then u.Attack(asset,true,true) end end end')
    old_head='local ix, active, left, right, p, q, objective, started'
    assert text.count(old_head)==1,'shared Lua state declaration changed'
    text=text.replace(old_head,old_head+'\nlocal powerPlants,powerExpected')
    old='''    for k=1,5 do
        if c[7]=="fixed" then Actor.Create("scrin_reactor",true,{Owner=p,Location=CPos.New(4+4*k,8)}) end
        if c[8]=="fixed" then Actor.Create("scrin_reactor",true,{Owner=q,Location=CPos.New(4+4*k,88)}) end
    end
'''
    new='''    local requiredPower=c[2]*c[10]+c[11]
    local plantCount=math.ceil(requiredPower/125)
    local plants,plantLocations={},{}
    for k=1,plantCount do
        local cell=CPos.New(4+(k-1)*4,8)
        plants[k]=Actor.Create("NUKE",true,{Owner=p,Location=cell})
        plantLocations[k]=cell.X..":"..cell.Y
    end
    powerPlants,powerExpected=plants,requiredPower
'''
    assert text.count(old)==1,'reactor insertion point changed'
    text=text.replace(old,new)
    old='''        if c[7]=="fixed" and p.PowerState~="Normal" then print("BATCH_FAIL left power "..ix); p.MarkFailedObjective(objective); return end
        if c[8]=="fixed" and q.PowerState~="Normal" then print("BATCH_FAIL right power "..ix); p.MarkFailedObjective(objective); return end
        print("POWER_OK "..ix)
'''
    new='''        local provided,drained=p.PowerProvided,p.PowerDrained
        local plantsHealthy=true
        for _,u in ipairs(plants) do
            if not u or not u.IsInWorld or u.IsDead or u.Health~=u.MaxHealth then plantsHealthy=false end
        end
        print("GDI_POWER "..ix..","..#plants..","..provided..","..drained..","..p.PowerState..","..table.concat(plantLocations,"|"))
        if not plantsHealthy or provided~=#plants*125 or drained~=requiredPower or p.PowerState~="Normal" then
            print("BATCH_FAIL native GDI power "..ix)
            p.MarkFailedObjective(objective)
            return
        end
        print("POWER_OK "..ix)
'''
    assert text.count(old)==1,'power validation insertion point changed'
    text=text.replace(old,new)
    old='''    if p.PowerState~="Normal" then print("BATCH_FAIL power "..ix); p.MarkFailedObjective(objective); active=false; return end
'''
    new='''    if p.PowerState~="Normal" then
        print("BATCH_FAIL power drift "..ix)
        p.MarkFailedObjective(objective)
        active=false
        return
    end
'''
    assert text.count(old)==1,'continuous power gate changed'
    text=text.replace(old,new)
    old_end='        print("BATCH_END "..ix..","..t..","..a..","..ha..","..b..","..hb..","..firstA..","..firstB..","..lostA..","..lostB)'
    assert text.count(old_end)==1,'round-end power insertion point changed'
    new_end='        print("GDI_POWER_END "..ix..","..p.PowerProvided..","..p.PowerDrained..","..p.PowerState)\n'+old_end
    return text.replace(old_end,new_end)
h.render=render_native

def add_native_power_receipts(out,fixtures):
    log_path=pathlib.Path(json.loads((out/'receipt.json').read_text(encoding='utf8'))['support'])/'Logs'/'lua.log'
    log=log_path.read_text(encoding='utf-8-sig')
    matches=re.findall(r'^GDI_POWER (\d+),(\d+),(\d+),(\d+),([^,]+),([^\r\n]+)$',log,re.M)
    assert len(matches)==len(fixtures),'native GDI power event count mismatch'
    end_matches=re.findall(r'^GDI_POWER_END (\d+),(\d+),(\d+),([^\r\n]+)$',log,re.M)
    assert len(end_matches)==len(fixtures),'native GDI end-power event count mismatch'
    receipts_path=out/'asset_receipts.json'
    receipts=json.loads(receipts_path.read_text(encoding='utf8'))
    assert len(receipts)==len(fixtures),'actor/power receipt mismatch'
    for i,(event,end_event,meta,receipt) in enumerate(zip(matches,end_matches,fixtures,receipts),1):
        index,plants,provided,drained=map(int,event[:4])
        state,locations=event[4],event[5]
        assert index==i and state=='Normal','native GDI power state mismatch'
        end_index,end_provided,end_drained=map(int,end_event[:3])
        end_state=end_event[3]
        assert end_index==i and end_state=='Normal' and end_provided>=end_drained,'native GDI power did not remain adequate'
        assert provided==plants*125 and drained==int(meta['power_per_actor'])*int(meta['count'])+int(meta.get('asset_power',0)),'native GDI power totals mismatch'
        plant_cost=plants*500
        defense_cost=int(meta['cost'])*int(meta['count'])
        special_cost=meta.get('enemy_cost_status') == 'special-support-no-purchase-price'
        opponent_cost=None if special_cost else int(meta['enemy_cost'])*int(meta['enemy_count'])
        receipt['native_gdi_power']=dict(
            actor='NUKE',count=plants,provided=provided,drained=drained,margin=provided-drained,state=state,
            end_provided=end_provided,end_drained=end_drained,end_margin=end_provided-end_drained,end_state=end_state,
            plant_cost=plant_cost,plant_dimensions=[2,3],plant_footprint_cells=plants*6,
            plant_locations=[[int(part.split(':')[0]),int(part.split(':')[1])] for part in locations.split('|')],
            defense_cost=defense_cost,defense_plus_power_cost=defense_cost+plant_cost,
            opponent_cost=opponent_cost,
            cost_delta_vs_opponent=None if special_cost else defense_cost+plant_cost-opponent_cost,
            opponent_cost_status=meta.get('enemy_cost_status','normal-purchase-cost'),
            power_per_defense=int(meta['power_per_actor']),protected_asset_power=int(meta.get('asset_power',0)))
    receipts_path.write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf8')
    (out/'native-gdi-power-receipts.json').write_text(json.dumps([r['native_gdi_power'] for r in receipts],indent=2)+'\n',encoding='utf8')

def parse_events_with_empty_defender(log,records):
    lines=[line for line in log.splitlines() if line.startswith('BATCH_')]
    pos,last=0,-1
    def take(kind):
        nonlocal pos
        if pos>=len(lines) or not lines[pos].startswith(kind+' '):
            raise ValueError(f'Missing {kind} at {pos}')
        line=lines[pos];pos+=1
        return line[len(kind)+1:].split(',')
    output=[]
    for i in range(len(records)+1):
        index,start,end,x,y=map(int,take('BATCH_CLEAN'))
        if index!=i+1 or end-start!=5 or start<=last or x!=0 or y!=0:
            raise ValueError('Invalid exposed-control cleanup proof')
        last=end
        if i==len(records):break
        r=records[i]
        index,n,hp,m,ehp,z,ez=map(int,take('BATCH_INIT'))
        if (index,n,hp,m,ehp)!=(i+1,r['count'],r['hp']*r['count'],r['enemy_count'],r['enemy_hp']*r['enemy_count']):
            raise ValueError(f'Unexpected exposed-control start at round {i+1}')
        if (z>0)!=(r['kind']=='air') or (ez>0)!=(r['enemy_kind']=='air'):
            raise ValueError('Unexpected exposed-control spawn altitude')
        index,t,a,h,b,eh,hit,ehit,loss,eloss=map(int,take('BATCH_END'))
        if index!=i+1 or not 0<=t<=1250 or (a and b and t!=1250):
            raise ValueError('Invalid exposed-control result time')
        for alive,health,count,maximum,first,killed in ((a,h,n,hp,hit,loss),(b,eh,m,ehp,ehit,eloss)):
            if not (0<=alive<=count and (alive>0)==(health>0) and 0<=health<=maximum
                    and -1<=first<=t and -1<=killed<=t and (alive==count)==(killed==-1)
                    and (first!=-1 or health==maximum)):
                raise ValueError('Invalid exposed-control health or loss receipt')
        outcome='exposed-control' if n==0 else 'timeout' if a and b else 'won' if a else 'lost' if b else 'mutual'
        output.append(dict(round=i+1,ticks=t,survived=a,enemy_survived=b,hp=h,enemy_hp=eh,
            first_hurt=hit,enemy_first_hurt=ehit,first_loss=loss,enemy_first_loss=eloss,
            hp_pct=round(100*h/hp,3) if hp else None,
            enemy_hp_pct=round(100*eh/ehp,3) if ehp else None,outcome=outcome))
    if pos!=len(lines):raise ValueError('Extra exposed-control arena events')
    return output

if __name__=='__main__':
    run=len(sys.argv)>1 and sys.argv[1]=='run'
    out=pathlib.Path(sys.argv[sys.argv.index('--out')+1]) if run else None
    existed=out.exists() if run else False
    timer=time.monotonic();start=datetime.now(timezone.utc);status='failed';reason=''
    try:
        if run:
            plan,_=h.read_plan(pathlib.Path(sys.argv[sys.argv.index('--plan')+1]))
            expected=plan['batches'][int(sys.argv[sys.argv.index('--batch')+1])]['factions']
            base.expected=expected
            if os.environ.get('CAMEO_DEFENSE_CONTROL') == 'exposed':
                h.parse_events=parse_events_with_empty_defender
            if '--rooms' in sys.argv and sys.argv[sys.argv.index('--rooms')+1]!='1':
                raise ValueError('Native GDI powered asset wrapper supports one room')
        h.main()
        if run:
            fixtures=json.loads((out/'fixtures.json').read_text(encoding='utf8'))
            receipt=json.loads((out/'receipt.json').read_text(encoding='utf8'))
            log=(pathlib.Path(receipt['support'])/'Logs'/'lua.log').read_text(encoding='utf-8-sig')
            assert [int(v) for v in re.findall(r'^POWER_OK (\d+)',log,re.M)]==list(range(1,len(fixtures)+1)),'power gate mismatch'
            assert re.findall(r'^FACTION_OK ([^\r\n]+)',log,re.M)==[','.join(expected)],'faction gate mismatch'
            base.add_asset_receipts(out,fixtures,receipt['support'])
            plan,_=h.read_plan(pathlib.Path(sys.argv[sys.argv.index('--plan')+1]))
            records=plan['batches'][int(sys.argv[sys.argv.index('--batch')+1])]['records']
            add_native_power_receipts(out,records)
            print('Native GDI NUKE power, faction and protected-asset proof verified for',len(fixtures),'rounds')
        status='verified'
    except BaseException as e:
        reason=repr(e)
        raise
    finally:
        if run and not existed and out.exists():
            rec=dict(start_utc=start.isoformat(),end_utc=datetime.now(timezone.utc).isoformat(),
                     wall_seconds=round(time.monotonic()-timer,3),status=status,reason=reason,driver=3,
                     power_gate='Native NUKE actors; exact PowerProvided/PowerDrained and continuous Normal state',
                     faction_gate='Locked map factions and FACTION_OK',factions=expected,
                     variant=('exposed-control-direct-attack' if os.environ.get('CAMEO_DEFENSE_CONTROL') == 'exposed' and os.environ.get('CAMEO_DEFENSE_ATTACK_ASSET') == '1'
                              else 'exposed-control' if os.environ.get('CAMEO_DEFENSE_CONTROL') == 'exposed'
                              else 'baseline-direct-attack' if os.environ.get('CAMEO_DEFENSE_ATTACK_ASSET') == '1' else variant),
                     protected_asset=(('td_gdi_barracks without static defenses; explicit forced Attack orders' if os.environ.get('CAMEO_DEFENSE_ATTACK_ASSET') == '1'
                                       else 'td_gdi_barracks without static defenses; attack-move control')
                                      if os.environ.get('CAMEO_DEFENSE_CONTROL') == 'exposed'
                                      else ('td_gdi_barracks behind Guard Towers; explicit forced Attack orders' if os.environ.get('CAMEO_DEFENSE_ATTACK_ASSET') == '1'
                                            else 'td_gdi_barracks; native GDI NUKE support; 2x3 plant footprint')))
            (out/'driver-receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')
