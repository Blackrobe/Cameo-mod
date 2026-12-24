"""Run the matched eight-case Disintegrator versus plant-screen siege."""
import argparse, json, re, sys
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
DEV=HERE/'runtime-lean-paired'
PLAN=HERE/'siege-screen-plan-r2'
EXPECTED_RULES='d9bca9e2fa09800d'
EXPECTED_DLL='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'
sys.path.insert(0,str(ROOT/'harness'))
import arena_batch as h
import mixed_batch as m
import mixed_locked_runner as locked
import army_trial as arm

def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def fixture(r):
    return m.original_fixture(r)+['ArenaA_scrin','ArenaB_ts_nod','scrin','ts_nod',r['case'],r['screen_count']]
def render(cases,rooms=1):
    h.require(rooms==1,'Siege must use serial cases')
    template=(HERE/'siege_screen.lua').read_text(encoding='utf-8-sig')
    h.require(template.count('FIXTURES')==1,'Invalid siege template')
    return template.replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))
def configure():
    locked.configure(); h.arena.DEV=DEV; h.arena.make_map=locked.locked_make_map
    h.fixture=fixture; h.render=render; h.validate=validate
    h.checked_fingerprint=lambda: arm.runtime_fingerprint(h); h._fingerprint=h._stat=None
    rules,dll=h.checked_fingerprint()
    h.require(rules==EXPECTED_RULES and dll==EXPECTED_DLL,'Wrong private runtime fingerprint')
    h.require(DEV.is_dir(),'Private runtime missing')
    return rules,dll

def make_plan():
    stock=load(ROOT/'foreman'/'rules-reader'/'stock.json')
    active_rules={str(key).lower() for key in stock['rules']}
    required={'scrin_disintegrator','ts_nod_powerplant','ts_nod_lightinfantry'}
    h.require(required<=active_rules, f'Unknown active actor IDs: {sorted(required-active_rules)}')
    h.require('td_nod_powerplant' not in active_rules,'Unexpected non-TS Nod target ID')
    h.require(not PLAN.exists(),'Refusing to overwrite siege plan')
    records=[]
    for arm_name,screen_n,screen_cost in [('open',0,0),('screen',5,600)]:
        for gap in (4,12):
            for orientation in (1,-1):
                records.append(dict(actor_id='scrin_disintegrator',opponent='ts_nod_powerplant',role='intended',
                    kind='inf',enemy_kind='bld',count=8,enemy_count=1,cost=150,enemy_cost=600,
                    hp=18750,enemy_hp=120000,subject_cap=16,opponent_cap=1,gap=gap,orientation=orientation,
                    spend_gap_pct=round(abs(1200-(600+screen_cost))*100/min(1200,600+screen_cost),3) if screen_n else 100.0,
                    category='direct-forced-powerplant-siege',case=arm_name,screen_count=screen_n,
                    screen_actor='ts_nod_lightinfantry',screen_cost=120,screen_spend=screen_cost,
                    target_spend=600,total_target_spend=600+screen_cost,repair=False,replacement=False,
                    prediction='Eight Scrin Disintegrators directly Attack one full-health TS Nod powerplant; optional five Light Infantry guard two cells ahead.'))
    batch=dict(index=0,factions=['scrin','ts_nod'],terrain='mixed',room_safe=False,mixed=True,records=records)
    plan=dict(version=1,budget=1200,batches=[batch],skipped=[])
    PLAN.mkdir(); plan['sha256']=h.digest(plan); h.dump(PLAN/'plan.json',plan)
    p,checksum=h.read_plan(PLAN)
    h.require(len(p['batches'][0]['records'])==8,'Expected eight siege records')
    (HERE/'siege-screen-rendered-preflight.lua').write_text(render([fixture(r) for r in records],1),encoding='utf-8')
    h.dump(HERE/'siege-screen-preflight.json',dict(status='verified',plan_sha256=checksum,
        rules_hash=EXPECTED_RULES,dll_hash=EXPECTED_DLL,runtime=str(DEV),rounds=8,
        actors=8,attacker_spend=1200,screen_actor='ts_nod_lightinfantry',screen_count=5,
        screen_spend=600,plant='ts_nod_powerplant',plant_cost=600,plant_hp=120000,
        cases=['open gap4 +/-','open gap12 +/-','screen gap4 +/-','screen gap12 +/-']))
    print('Siege screen plan verified:',checksum)

def validate(args):
    base_validate(args)
    plan,checksum=h.read_plan(args.plan); records=plan['batches'][args.batch]['records']
    receipt=h.load(args.out/'receipt.json'); setup=h.load(args.out/'setup.json')
    log=(Path(receipt['support'])/'Logs'/'lua.log').read_text(encoding='utf-8-sig')
    owners=re.findall(r'^OWNER_OK ([^\r\n]+)$',log,re.M)
    h.require(owners==[f'{i},scrin,ts_nod' for i in range(1,len(records)+1)],'Named owner factions not verified')
    orders=re.findall(r'^SIEGE_ORDER (\d+),([^,]+),([^,]+),(\d+),([^,]+),(\d+),(-?\d+),(-?\d+),(\d+)$',log,re.M)
    results=re.findall(r'^SIEGE_RESULT (\d+),([^,]+),(\d+),(\d+),(-?\d+),(-?\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)$',log,re.M)
    damage=re.findall(r'^SIEGE_FIRST_TARGET (\d+),(\d+),(\d+),(\d+)$',log,re.M)
    h.require(len(orders)==len(results)==len(records)==8,'Missing siege order/result receipts')
    dmg={int(x[0]):x for x in damage}
    hp_lines=[x for x in log.splitlines() if x.startswith('SIEGE_ATTACKER_HP ')]
    screen_lines=[x for x in log.splitlines() if x.startswith('SIEGE_SCREEN_HP ')]
    pre_lines=[x for x in log.splitlines() if x.startswith('SIEGE_PRE ')]
    stance_lines=[x for x in log.splitlines() if x.startswith('SIEGE_STANCE_OK ')]
    pos_pre=[x for x in log.splitlines() if x.startswith('SIEGE_POS_PRE ')]
    pos_end=[x for x in log.splitlines() if x.startswith('SIEGE_POS_END ')]
    h.require(len(hp_lines)==len(screen_lines)==len(pre_lines)==len(stance_lines)==len(pos_pre)==len(pos_end)==8,
              'Missing per-unit or stance receipts')
    cases=[]
    for i,(r,o,z) in enumerate(zip(records,orders,results),1):
        h.require(int(o[0])==i and o[1]==r['actor_id'] and o[2]==r['opponent'] and int(o[3])==8 and
                  o[4]==r['opponent'] and int(o[5])==120000 and int(o[8])==r['screen_count'],
                  f'Wrong direct target/order at {i}')
        h.require(int(z[0])==i and z[1]==r['case'] and int(z[2])==120000 and int(z[6])==8,
                  f'Wrong siege result at {i}')
        if int(z[4])>=0: h.require(i in dmg,'Target hit time missing')
        ai=[int(x) for x in hp_lines[i-1].split(',',1)[1].split(',')]
        si=[int(x) for x in screen_lines[i-1].split(',',1)[1].split(',') if x]
        h.require(len(ai)==8 and sum(ai)==int(z[8]),f'Attacker per-unit HP mismatch at {i}')
        h.require(len(si)==r['screen_count'] and sum(si)==int(z[10]),f'Screen per-unit HP mismatch at {i}')
        cases.append(dict(round=i,case=r['case'],actor_id=r['actor_id'],target=r['opponent'],gap=r['gap'],
            orientation=r['orientation'],attacker_count=8,attacker_spend=1200,screen_count=r['screen_count'],
            screen_spend=r['screen_spend'],plant_spend=600,target_hp_start=int(z[2]),target_hp_end=int(z[3]),
            first_target_damage_tick=(int(z[4]) if int(z[4])>=0 else None),
            target_destroyed_tick=(int(z[5]) if int(z[5])>=0 else None),direct_orders=int(z[6]),
            attackers_alive=int(z[7]),attacker_hp_end=ai,screen_alive=int(z[9]),screen_hp_end=si,
            elapsed_ticks=int(z[11]),order=o,pre=pre_lines[i-1],stance=stance_lines[i-1],
            start_positions=pos_pre[i-1],end_positions=pos_end[i-1],seed=args.seed))
    h.dump(args.out/'siege-screen-evidence.json',dict(status='mechanics-verified',started_utc=setup['started_utc'],
        ended_utc=receipt['ended_utc'],wall_seconds=receipt['active_seconds'],seed=args.seed,
        rules_hash=setup['rules_hash'],dll_hash=setup['dll_hash'],plan_sha256=checksum,
        factions=plan['batches'][args.batch]['factions'],repair=False,replacement=False,rounds=cases))
    print('Siege screen mechanically verified: 8 rounds')

base_validate=h.validate

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('plan')
    q=sub.add_parser('run'); q.add_argument('--seed',type=int,default=93121); q.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); configure()
    if a.cmd=='plan': make_plan(); return
    h.require(PLAN.is_dir() and not a.out.exists(),'Plan missing or output exists')
    h.run(SimpleNamespace(plan=PLAN,batch=0,seed=a.seed,out=a.out.resolve(),rooms=1))
if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,IndexError) as exc: sys.exit(str(exc))
