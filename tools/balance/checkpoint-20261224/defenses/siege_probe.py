import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
os.environ['CAMEO_ARENA_DEV'] = str(HERE / 'runtime-lean-paired')
sys.path.insert(0, str(HERE.parent / 'harness'))
import arena_batch as h

def ground_fixture(r):
    # The Lua runner uses a generic ground-placement token for both infantry and vehicles.
    # The plan itself keeps the actor's actual ledger kind.
    subject_kind = 'veh' if r['kind'] in ('inf', 'veh') else h.lua_kind(r['kind'])
    return [r['actor_id'], r['count'], r['opponent'], r['enemy_count'], r['gap'], r['orientation'],
            subject_kind, h.lua_kind(r['enemy_kind'])]
h.fixture = ground_fixture

TEMPLATE = r'''-- Controlled direct attacks against one fixed structure. No bot or external orders.
local cases = FIXTURES
local ix, active, p, q, objective, started = 0, false
local left, target
local firstA, firstB, lostA, lostB
local targetMax, previousTargetHP, directOrders
local function state(us)
    local n,health,hurt=0,0,false
    for _,u in ipairs(us) do
        if not u or u.IsDead or not u.IsInWorld then hurt=true
        else
            n=n+1; health=health+u.Health
            if u.Health<u.MaxHealth then hurt=true end
        end
    end
    return n,health,hurt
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
local function attackers(name,n,x,owner,face)
    local us={}
    local side=x<48 and -1 or 1
    for i=1,n do
        local col=x+side*math.floor((i-1)/7)
        local row=48+((i-1)%7-math.floor(math.min(n,7)/2))
        local u=Actor.Create(name,true,{Owner=owner,Location=CPos.New(col,row),Facing=face})
        if u.HasProperty("Stance") then u.Stance="HoldFire" end
        us[i]=u
    end
    return us
end
local function begin()
    ix=ix+1
    if ix>#cases then p.MarkFailedObjective(objective); return end
    local c=cases[ix]
    local x1,x2=48-c[5]*c[6]/2,48+c[5]*c[6]/2
    local targetX=x2
    local face=c[6]==1 and Angle.East or Angle.West
    left=attackers(c[1],c[2],x1,p,face)
    target=Actor.Create(c[3],true,{Owner=q,Location=CPos.New(targetX,48)})
    Trigger.AfterDelay(1,function()
        local a,ah=state(left)
        if a~=c[2] then print("BATCH_FAIL attacker spawn "..ix); p.MarkFailedObjective(objective); return end
        for _,u in ipairs(left) do
            if not u.IsInWorld or u.IsDead or u.Health~=u.MaxHealth then
                print("BATCH_FAIL attacker full health "..ix); p.MarkFailedObjective(objective); return
            end
        end
        if not target or not target.IsInWorld or target.IsDead then
            print("BATCH_FAIL target spawn "..ix); p.MarkFailedObjective(objective); return
        end
        targetMax=target.MaxHealth
        if target.Health~=targetMax then
            print("BATCH_FAIL target full health "..ix); p.MarkFailedObjective(objective); return
        end
        print("BATCH_INIT "..ix..","..a..","..ah..",1,"..target.Health..",0,0")
        for _,u in ipairs(left) do
            if u.IsInWorld and not u.IsDead then
                if u.HasProperty("Stance") then u.Stance="Defend" end
                u.Attack(target,true,true)
            end
        end
        firstA,firstB,lostA,lostB=-1,-1,-1,-1
        directOrders=#left
        previousTargetHP=target.Health
        started=DateTime.GameTime
        print("SIEGE_ORDER "..ix..","..c[1]..","..c[3]..","..directOrders..","..target.Type..","..target.Health..","..target.Location.X..","..target.Location.Y)
        active=true
    end)
end
local function empty(delay)
    local prev,checks,stamp=-1,0,-1
    local function check()
        local n=clear(); checks=checks+1
        if n==0 and prev==0 then
            print("BATCH_CLEAN "..(ix+1)..","..stamp..","..DateTime.GameTime..",0,0")
            begin()
        elseif checks>60 then
            print("BATCH_FAIL cleanup "..ix); p.MarkFailedObjective(objective)
        else
            prev=n; stamp=DateTime.GameTime; Trigger.AfterDelay(5,check)
        end
    end
    Trigger.AfterDelay(delay,check)
end
WorldLoaded=function()
    p=Player.GetPlayer("Player"); q=Player.GetPlayer("Opponent")
    objective=p.AddPrimaryObjective("Measure direct structure siege.")
    print("SIEGE_FACTION "..string.lower(p.Faction)..","..string.lower(q.Faction))
    ix=0; active=false; empty(10)
end
Tick=function()
    if not active then return end
    local c=cases[ix]
    local a,ah,hurtA=state(left)
    local targetDead=not target.IsInWorld or target.IsDead
    local targetHP=targetDead and 0 or target.Health
    if not targetDead and targetHP>previousTargetHP then
        print("BATCH_FAIL target healed "..ix); p.MarkFailedObjective(objective); active=false; return
    end
    if targetHP<previousTargetHP and firstB<0 then
        firstB=DateTime.GameTime-started
        print("SIEGE_FIRST_DAMAGE "..ix..","..firstB..","..previousTargetHP..","..targetHP)
    end
    previousTargetHP=targetHP
    local t=DateTime.GameTime-started
    if hurtA and firstA<0 then firstA=t end
    if a<c[2] and lostA<0 then lostA=t end
    if targetDead and lostB<0 then lostB=t end
    if a==0 or targetDead or t>=1250 then
        print("SIEGE_RESULT "..ix..","..c[3]..","..targetMax..","..targetHP..","..firstB..","..(targetDead and t or -1)..","..directOrders..","..a..","..ah..","..t)
        print("BATCH_END "..ix..","..t..","..a..","..ah..","..(targetDead and 0 or 1)..","..targetHP..","..firstA..","..firstB..","..lostA..","..lostB)
        active=false; clear(); empty(245)
    end
end
'''

orig_map = h.arena.make_map
def lock_map(folder, factions, cases):
    orig_map(folder, factions, cases)
    path=folder/'map.yaml'
    text=path.read_text(encoding='utf-8')
    marker='\t\tPlayable: True\n'
    if text.count(marker)!=1:
        raise ValueError('Expected exactly one playable Player reference')
    text=text.replace(marker,marker+'\t\tLockFaction: True\n')
    path.write_text(text,encoding='utf-8')
h.arena.make_map=lock_map

def render(cases,rooms=1):
    if rooms!=1: raise ValueError('Direct siege requires one serialized room')
    if TEMPLATE.count('FIXTURES')!=1: raise ValueError('Invalid fixture token')
    return TEMPLATE.replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))
h.render=render

orig_validate=h.validate
def validate(args):
    orig_validate(args)
    plan,_=h.read_plan(args.plan)
    batch=plan['batches'][args.batch]
    receipt=h.load(args.out/'receipt.json')
    log=(pathlib.Path(receipt['support'])/'Logs'/'lua.log').read_text(encoding='utf-8-sig')
    expected=','.join(batch['factions'])
    if re.findall(r'^SIEGE_FACTION ([^\r\n]+)$',log,re.M)!=[expected]:
        raise ValueError('Actual factions differ from requested locked factions')
    orders=re.findall(r'^SIEGE_ORDER (\d+),([^,]+),([^,]+),(\d+),([^,]+),(\d+),(-?\d+),(-?\d+)$',log,re.M)
    damage=re.findall(r'^SIEGE_FIRST_DAMAGE (\d+),(-?\d+),(\d+),(\d+)$',log,re.M)
    results=re.findall(r'^SIEGE_RESULT (\d+),([^,]+),(\d+),(\d+),(-?\d+),(-?\d+),(\d+),(\d+),(\d+),(\d+)$',log,re.M)
    records=batch['records']
    if len(orders)!=len(records) or len(results)!=len(records):
        raise ValueError('Missing direct-order or siege result event')
    if [int(x[0]) for x in orders]!=list(range(1,len(records)+1)):
        raise ValueError('Direct orders were not issued in case order')
    if [int(x[0]) for x in results]!=list(range(1,len(records)+1)):
        raise ValueError('Siege results were not emitted in case order')
    dmg_by={int(x[0]):x for x in damage}
    for i,(record,order,result) in enumerate(zip(records,orders,results),1):
        if order[1]!=record['actor_id'] or order[2]!=record['opponent'] or int(order[3])!=record['count'] or order[4]!=record['opponent']:
            raise ValueError(f'Wrong target/order at case {i}')
        if result[1]!=record['opponent'] or int(result[2])!=record['enemy_hp'] or int(result[6])!=record['count']:
            raise ValueError(f'Incorrect siege starting receipt at case {i}')
        if int(result[4])>=0 and i not in dmg_by:
            raise ValueError(f'First damage event missing for case {i}')
        if int(result[5])>=0 and int(result[3])!=0:
            raise ValueError(f'Destroyed target retained HP at case {i}')
    h.dump(args.out/'siege-receipts.json', [dict(record,order_tick=0,target_first_damage_ticks=(int(dmg_by[i][1]) if i in dmg_by else None),
        target_hp_after_first_damage=(int(dmg_by[i][3]) if i in dmg_by else None),target_hp_end=int(results[i-1][3]),
        target_destroyed_tick=(int(results[i-1][5]) if int(results[i-1][5])>=0 else None),
        target_start_hp=int(results[i-1][2]),attacker_count=int(results[i-1][6]),attacker_survivors=int(results[i-1][7]),
        attacker_hp_end=int(results[i-1][8]),elapsed_ticks=int(results[i-1][9]),seed=args.seed,
        factions=batch['factions'],rules_hash=h.load(args.out/'setup.json')['rules_hash'],dll_hash=h.load(args.out/'setup.json')['dll_hash'])
        for i,record in enumerate(records,1)])
    h.dump(args.out/'driver-receipt.json',dict(status='verified',driver=3,seed=args.seed,
        start_utc=h.load(args.out/'setup.json')['started_utc'],end_utc=receipt['ended_utc'],
        wall_seconds=receipt['active_seconds'],factions=batch['factions'],direct_attack=True,
        target_health_monotonic=True,rounds=len(records),plan_sha256=h.load(args.out/'setup.json')['plan_sha256']))
h.validate=validate

def build_plan(path,target,target_faction,target_cost,target_hp,count,spend):
    if path.exists(): raise ValueError(f'Plan already exists: {path}')
    path.mkdir(parents=True)
    records=[]
    for gap in (4,12):
        for orientation in (1,-1):
            records.append(dict(actor_id='scrin_disintegrator',opponent=target,role='intended',count=count,
                enemy_count=1,cost=150,enemy_cost=target_cost,kind='inf',enemy_kind='bld',hp=18750,
                enemy_hp=target_hp,subject_cap=16,opponent_cap=1,spend_gap_pct=round(abs(spend-target_cost)*100/min(spend,target_cost),3),
                gap=gap,orientation=orientation,category='direct-forced-structure-attack',
                prediction='One full-health fixed structure; forced Attack orders; no repairs; timing and approach are diagnostic.'))
    document=dict(version=1,budget=max(spend,target_cost),batches=[dict(index=0,factions=['scrin',target_faction],terrain='land',room_safe=False,records=records)],skipped=[])
    document['sha256']=h.digest(document)
    h.dump(path/'plan.json',document)

def run_cli(argv):
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('plan')
    q.add_argument('--out',type=pathlib.Path,required=True);q.add_argument('--target',required=True)
    q.add_argument('--faction',required=True);q.add_argument('--target-cost',type=int,required=True)
    q.add_argument('--target-hp',type=int,required=True);q.add_argument('--count',type=int,required=True)
    q.add_argument('--spend',type=int,required=True)
    q=sub.add_parser('run')
    q.add_argument('--plan',type=pathlib.Path,required=True);q.add_argument('--seed',type=int,required=True)
    q.add_argument('--out',type=pathlib.Path,required=True)
    args=p.parse_args(argv)
    if args.cmd=='plan':
        build_plan(args.out.resolve(),args.target,args.faction,args.target_cost,args.target_hp,args.count,args.spend)
        return
    ns=argparse.Namespace(plan=args.plan.resolve(),batch=0,seed=args.seed,out=args.out.resolve(),rooms=1)
    start=datetime.datetime.now(datetime.timezone.utc)
    timer=time.monotonic();status='failed';reason=''
    try:
        h.run(ns)
        status='verified'
    except BaseException as exc:
        reason=repr(exc)
        raise
    finally:
        if args.out.exists():
            receipt_path=args.out/'driver-receipt.json'
            if not receipt_path.exists():
                h.dump(receipt_path,dict(status=status,reason=reason,driver=3,seed=args.seed,
                    start_utc=start.isoformat(),end_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    wall_seconds=round(time.monotonic()-timer,3)))

if __name__=='__main__':
    run_cli(sys.argv[1:])
