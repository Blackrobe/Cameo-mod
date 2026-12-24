"""Pack serial cases with fixed faction map owners. Each case verifies both factions in Lua."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import arena_batch as h

original_fixture=h.fixture
original_map=h.arena.make_map
original_validate=h.validate


def mixed_plan(source, out):
    plan,checksum=h.read_plan(source)
    require=h.require
    require(not out.exists(),'Output must be new')
    pairs=[]
    for batch in plan['batches']:
        require(len(batch['records'])%4==0,'Incomplete pair')
        for i in range(0,len(batch['records']),4):
            records=batch['records'][i:i+4]
            require([r['orientation'] for r in records]==[1,-1,1,-1],'Unexpected pair order')
            pairs.append((batch['factions'],records))
    batches=[]; current=[]; factions=set()
    def flush():
        nonlocal current,factions
        if current:
            batches.append(dict(index=len(batches),factions=['scrin','scrin'],terrain='mixed',
                                room_safe=False,mixed=True,records=current))
        current=[]; factions=set()
    for fs,records in pairs:
        if len(factions|set(fs))>24 or len(current)+4>144: flush()
        factions.update(fs)
        current.extend(dict(r,owner_factions=fs) for r in records)
    flush()
    out.mkdir(parents=True)
    doc=dict(version=1,budget=plan['budget'],batches=batches,skipped=plan['skipped'],source_sha256=checksum)
    doc['sha256']=h.digest(doc)
    h.dump(out/'plan.json',doc)
    print(f'{len(batches)} packed games, {sum(len(b["records"]) for b in batches)} rounds')


def fixture(r):
    a,b=r['owner_factions']
    return original_fixture(r)+['ArenaA_'+a,'ArenaB_'+b,a,b]


def render(cases,rooms=1):
    h.require(rooms==1,'Mixed maps use serial rooms')
    template=(h.HERE/'arena_mixed.lua').read_text(encoding='utf-8')
    h.require(template.count('FIXTURES')==1,'Invalid mixed template')
    return template.replace('FIXTURES',json.dumps(cases).replace('[','{').replace(']','}'))


def make_map(folder,factions,cases):
    original_map(folder,factions,cases)
    aa=sorted({c[8] for c in cases}); bb=sorted({c[9] for c in cases})
    h.require(len(aa)+len(bb)<=48,'Too many map players')
    players=''
    for owners,enemies,side in ((aa,bb,10),(bb,aa,11)):
        for name in owners:
            faction=next(c[side] for c in cases if c[8 if side==10 else 9]==name)
            h.ident(faction)
            players+=f'\tPlayerReference@{name}:\n\t\tName: {name}\n\t\tFaction: {faction}\n'
            players+='\t\tEnemies: '+', '.join(enemies)+'\n'
    path=folder/'map.yaml'; text=path.read_text(encoding='utf-8')
    h.require(text.count('\nActors:')==1,'Map wrapper changed')
    path.write_text(text.replace('\nActors:', '\n'+players+'\nActors:'),encoding='utf-8')


def validate(args):
    out=args.out.resolve() if hasattr(args,'out') else args.run.resolve()
    setup=h.load(out/'setup.json'); receipt=h.load(out/'receipt.json')
    plan,_=h.read_plan(args.plan); records=plan['batches'][setup['batch']]['records']
    log=(Path(receipt['support'])/'Logs'/'lua.log').read_text(encoding='utf-8-sig')
    owner=[s for s in log.splitlines() if s.startswith('OWNER_OK ')]
    expected=[f'OWNER_OK {i},{r["owner_factions"][0]},{r["owner_factions"][1]}' for i,r in enumerate(records,1)]
    h.require(owner==expected,'Missing or mismatched faction ownership proof')
    original_validate(args)


def series(args):
    plan,checksum=h.read_plan(args.plan); out=args.out.resolve()
    h.require(not out.exists() and not out.is_relative_to(h.ROOT),'Output must be new')
    stop=args.stop if args.stop is not None else len(plan['batches'])
    h.require(0<=args.first<stop<=len(plan['batches']),'Invalid interval')
    out.mkdir(parents=True); summary=dict(plan_sha256=checksum,completed=[],failed=[])
    for batch in range(args.first,stop):
        if (out/'STOP').exists(): break
        leaf=out/f'batch-{batch:04d}-seed-{args.seed}'
        start=time.monotonic()
        try:
            h.run(SimpleNamespace(plan=args.plan,batch=batch,seed=args.seed,out=leaf,rooms=1))
            summary['completed'].append(dict(batch=batch,seconds=round(time.monotonic()-start,2)))
        except (ValueError,OSError,KeyError,IndexError) as exc:
            summary['failed'].append(dict(batch=batch,error=str(exc)))
            h.dump(out/'series.json',summary)
            print(f'Stopped after failure in batch {batch}: {exc}',flush=True)
            return
        h.dump(out/'series.json',summary)


def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('plan'); q.add_argument('--source',type=Path,required=True); q.add_argument('--out',type=Path,required=True)
    q=sub.add_parser('run'); q.add_argument('--plan',type=Path,required=True); q.add_argument('--batch',type=int,required=True)
    q.add_argument('--seed',type=int,required=True); q.add_argument('--out',type=Path,required=True)
    q=sub.add_parser('validate'); q.add_argument('--plan',type=Path,required=True); q.add_argument('--run',type=Path,required=True)
    q=sub.add_parser('series'); q.add_argument('--plan',type=Path,required=True); q.add_argument('--out',type=Path,required=True)
    q.add_argument('--seed',type=int,required=True); q.add_argument('--first',type=int,default=0); q.add_argument('--stop',type=int)
    args=p.parse_args()
    if args.command=='plan': mixed_plan(args.source,args.out); return
    h.fixture=fixture; h.render=render; h.arena.make_map=make_map; h.validate=validate
    if args.command=='run': args.rooms=1; h.run(args)
    elif args.command=='validate': validate(args)
    else: series(args)


if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,IndexError) as exc: sys.exit(str(exc))
